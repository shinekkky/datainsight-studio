from __future__ import annotations

import json
import math
import os
import re
import time
from typing import Any

import anthropic

from backend.agents.base import AgentResponse
from backend.agents.pipeline import PipelineTrace
from backend.analysis import telemetry
from backend.optimization import cache_manager, context_manager, cost_tracker
from backend.optimization.prompt_compressor import build_optimized_context
from backend.tools.sql_executor import (
    DEFAULT_MAX_ROWS,
    QueryTimeoutError,
    UnsafeQueryError,
    run_query,
)
from backend.validators.evidence_validator import (
    Claim,
    EvidenceStore,
    EvidenceValidator,
    summarize_claims,
)
from backend.validators.metric_bindings import primary_metric_for_question
from backend.validators.result_validator import validate_rows
from backend.validators.sql_validator import validate_sql

"""第二版 LLM SQL Agent（已接入可靠性校验与执行状态机）。

链路：
    用户问题
      → 意图 / 指标口径识别（metric_bindings + metrics_catalog）
      → Schema / 术语 / 口径检索（RAG）
      → LLM 生成 SQL
      → SQL 三层校验（只读 / 范围 / 口径）——不通过则不执行，把原因回喂模型修正
      → 执行（唯一入口 run_query，只读 + 超时 + 行数上限）
      → 结果质量校验（空结果 / NULL / 数值越界）
      → 结论生成
      → 结论证据校验（回答中的数字必须能在本次查询结果中找到）

每个节点写入 PipelineTrace；响应里同时返回 reliability（校验结论）与 claims
（结论 ↔ 证据绑定）。这样「Agent 说得对不对」不再只能靠肉眼判断。
"""

DEFAULT_MODEL = "claude-opus-5"

# 暴露给 LLM 的工具：在 SQLite 上跑只读 SQL
RUN_SQL_TOOL: dict[str, Any] = {
    "name": "run_sql",
    "description": (
        "在 SQLite 数据库上执行只读 SELECT 查询，返回结果行（JSON）。"
        "可能有多张表（内置 daily_metrics 与用户上传的表，表名见 system 上下文），可跨表 JOIN。"
        "只允许 SELECT，禁止任何写操作。"
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "sql": {
                "type": "string",
                "description": "SQLite 查询语句，仅 SELECT。用 ? 作参数占位不可用，直接把值写进 SQL。",
            }
        },
        "required": ["sql"],
        "additionalProperties": False,
    },
}

SYSTEM_PROMPT_TEMPLATE = """你是一个数据查询 SQL Agent。

数据库里可能有内置表（本地生活平台 daily_metrics）和用户上传的任意数据表。你的任务：
把用户的自然语言问题翻译成 SQL，用 run_sql 工具在 SQLite 上执行，然后基于返回结果用中文回答用户。

规则：
1. 只能用 run_sql 工具，且只能执行只读 SELECT。
2. 一次调用一个查询；拿到结果后直接基于真实数据回答，不要编造数字。
3. 回答要简洁、给出具体数值，例如「GMV 最高的是酒店，合计 ¥332,800」。
4. 如果一次查询不够，可以多轮调用工具，也可以跨表 JOIN。
5. 上下文里给出了所有可用表的表名和列结构，SQL 里用上下文给出的表名。
6. 回答中的每一个数字都必须来自 run_sql 的真实返回结果；不要估算、补全或使用记忆中的数字。
7. 如果查询结果不足以支撑结论，明确说明「数据不足」，不要用推测代替数据。
8. 最终回答末尾必须附带一个 ```claims 代码块，列出所有带数字的事实结论；系统会解析该块并从展示文本中移除。
   每条事实结论至少给出 claim_text、evidence_ids、metric、observed_value；
   有对比期时再给 baseline_value、calculation、time_range、dimensions、filters。
   evidence_ids 只能使用工具结果中 [evidence_id=EV-xxx] 给出的当前任务 ID，禁止编造。
9. 行动建议用 assertion_type="recommendation"，只绑定支持它的 evidence_ids；
   建议不要求 metric/observed_value，也不要声称建议效果已经被证明。
10. 没有足够证据的结论不要写入 claims；无法解析或无法验证的结论由系统标记为 needs_review。

示例：
```claims
[{"claim_text":"上海 GMV 为 888260","evidence_ids":["EV-001"],"metric":"gmv","observed_value":888260,"assertion_type":"fact"}]
```

{context}"""


def _usage(u: Any) -> tuple[int, int, int]:
    return (
        getattr(u, "input_tokens", 0) or 0,
        getattr(u, "output_tokens", 0) or 0,
        getattr(u, "cache_read_input_tokens", 0) or 0,
    )


_CLAIMS_BLOCK_RE = re.compile(r"```claims\s*(.*?)```", re.IGNORECASE | re.DOTALL)
_JSON_BLOCK_RE = re.compile(r"```json\s*(.*?)```", re.IGNORECASE | re.DOTALL)
_MAX_STRUCTURED_CLAIMS = 50


def _is_finite_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(float(value))


def _optional_number(value: Any, field: str, issues: list[str]) -> float | None:
    if value is None:
        return None
    if not _is_finite_number(value):
        issues.append(f"结构化 Claim 字段 {field} 必须是有限数值")
        return None
    return float(value)


def _extract_structured_claims(text: str) -> tuple[str, list[Any] | None, str | None]:
    """提取 ```claims 代码块；没有代码块时返回 (原文, None, None)。

    解析失败不抛出异常：返回去掉代码块后的文本 + 解析错误，由上层降级为
    needs_review。只接受数组，或 {"claims": [...]} 对象。
    """
    raw = text or ""
    block = None
    for match in _CLAIMS_BLOCK_RE.finditer(raw):
        block = match
    if block is not None:
        clean = _CLAIMS_BLOCK_RE.sub("", raw).strip()
        try:
            payload = json.loads(block.group(1).strip())
        except (TypeError, ValueError) as exc:
            return clean, None, f"claims 代码块不是合法 JSON：{exc}"
        if isinstance(payload, dict):
            payload = payload.get("claims")
        if not isinstance(payload, list):
            return clean, None, "claims 代码块必须是数组或 {\"claims\": [...]} 对象"
        return clean, payload, None

    # 兼容模型使用 ```json 包裹 {"claims": [...]} 的情况。
    for match in _JSON_BLOCK_RE.finditer(raw):
        try:
            payload = json.loads(match.group(1).strip())
        except (TypeError, ValueError):
            continue
        if isinstance(payload, dict) and isinstance(payload.get("claims"), list):
            clean = _JSON_BLOCK_RE.sub("", raw, count=1).strip()
            return clean, payload["claims"], None
    return raw, None, None


def _claim_from_payload(
    payload: Any, validator: EvidenceValidator
) -> tuple[Claim | None, list[str]]:
    issues: list[str] = []
    if not isinstance(payload, dict):
        return None, ["结构化 Claim 必须是对象"]
    text = payload.get("claim_text") or payload.get("text")
    if not isinstance(text, str) or not text.strip():
        issues.append("结构化 Claim 缺少 claim_text")
        text = str(text or "")[:500]
    text = text[:2000]

    assertion_type = payload.get("assertion_type") or "fact"
    if assertion_type not in {"fact", "recommendation"}:
        issues.append(f"未知 assertion_type：{assertion_type}")
        assertion_type = "fact"

    raw_ids = payload.get("evidence_ids") or []
    if not isinstance(raw_ids, list) or not all(isinstance(eid, str) for eid in raw_ids):
        issues.append("evidence_ids 必须是字符串数组")
        evidence_ids: list[str] = []
    else:
        evidence_ids = list(raw_ids)

    metric = payload.get("metric")
    if metric is not None and (not isinstance(metric, str) or not metric.strip()):
        issues.append("metric 必须是非空字符串")
        metric = None
    if assertion_type == "fact" and not metric:
        issues.append("结构化事实结论缺少 metric")

    observed = _optional_number(payload.get("observed_value"), "observed_value", issues)
    baseline = _optional_number(payload.get("baseline_value"), "baseline_value", issues)
    if assertion_type == "fact" and observed is None:
        issues.append("结构化事实结论缺少 observed_value")

    calculation = payload.get("calculation")
    if calculation is not None and not isinstance(calculation, str):
        issues.append("calculation 必须是字符串")
        calculation = None

    time_range = payload.get("time_range")
    if time_range is not None and not isinstance(time_range, dict):
        issues.append("time_range 必须是对象")
        time_range = None

    dimensions = payload.get("dimensions") or []
    if not isinstance(dimensions, list) or not all(isinstance(d, str) for d in dimensions):
        issues.append("dimensions 必须是字符串数组")
        dimensions = []

    filters = payload.get("filters") or {}
    if not isinstance(filters, dict):
        issues.append("filters 必须是对象")
        filters = {}

    allowed = payload.get("allowed_text_numbers") or []
    if not isinstance(allowed, list) or not all(_is_finite_number(n) for n in allowed):
        issues.append("allowed_text_numbers 必须是数值数组")
        allowed = []

    claim = validator.new_claim(
        text,
        evidence_ids=evidence_ids,
        metric=metric,
        observed_value=observed,
        baseline_value=baseline,
        calculation=calculation,
        time_range=time_range,
        dimensions=dimensions,
        filters=filters,
        assertion_type=assertion_type,
        allowed_text_numbers=[float(n) for n in allowed],
    )
    return claim, issues


def _verify_structured_claims(
    payloads: list[Any], validator: EvidenceValidator
) -> dict[str, Any]:
    """把结构化 Claim 接入现有 EvidenceValidator，不另起一套验证系统。"""
    claims: list[Claim] = []
    claim_issues: list[list[str]] = []
    parse_errors: list[str] = []
    for index, payload in enumerate(payloads[:_MAX_STRUCTURED_CLAIMS], start=1):
        claim, issues = _claim_from_payload(payload, validator)
        if claim is None:
            parse_errors.append(f"第 {index} 条：{'；'.join(issues)}")
            continue
        claims.append(claim)
        claim_issues.append(issues)
    if len(payloads) > _MAX_STRUCTURED_CLAIMS:
        parse_errors.append(f"结构化 Claim 超过 {_MAX_STRUCTURED_CLAIMS} 条，已截断")

    for claim in claims:
        validator.verify_claim(claim)
    for claim, issues in zip(claims, claim_issues):
        if not issues:
            continue
        for issue in issues:
            if issue not in claim.reasons:
                claim.reasons.append(issue)
        if claim.assertion_type == "fact":
            claim.claim_verified = False
            claim.verified = False
            claim.status = "needs_review"
            claim.calculation_verified = False

    report = summarize_claims(claims)
    report["method"] = "structured_claim"
    if parse_errors:
        report["parse_errors"] = parse_errors
        report["passed"] = False
    return report


def _claim_summary_suffix(report: dict[str, Any]) -> str:
    if report.get("parse_errors"):
        return "\n\n可信度：结构化 Claim 解析失败，相关结论均按待复核处理。"
    if not report.get("total"):
        return ""
    return (
        f"\n\n可信度：已验证事实 {report.get('verified', 0)} 条，"
        f"待复核 {report.get('unverified', 0)} 条；"
        f"行动建议 {report.get('recommendation_total', 0)} 条"
        "（仅表示有关联证据，不代表效果已验证）。"
    )


class LlmSqlAgent:
    """LLM 驱动的 SQL Agent。需要 ANTHROPIC_API_KEY。"""

    def __init__(self, model: str | None = None) -> None:
        self.model = model or os.environ.get("LLM_MODEL") or DEFAULT_MODEL
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            raise RuntimeError(
                "未设置 ANTHROPIC_API_KEY。第二版 LLM Agent 需要它；第一版手写 SQL 仍可用。"
            )
        # 支持第三方 Anthropic 兼容中转：设了 ANTHROPIC_BASE_URL 就走它
        base_url = os.environ.get("ANTHROPIC_BASE_URL")
        client_kwargs: dict[str, Any] = {"api_key": api_key}
        if base_url:
            client_kwargs["base_url"] = base_url
        self.client = anthropic.Anthropic(**client_kwargs)

    def answer(self, question: str, max_steps: int = 6) -> dict[str, Any]:
        """对一个问题跑完整 agent 循环，返回 trace + 最终回答 + 可靠性报告。"""
        question = (question or "").strip()
        trace = PipelineTrace(question)
        trace.record_node("request_received", input_summary=question)
        evidence_store = EvidenceStore()
        evidence_validator = EvidenceValidator(evidence_store)
        reliability: dict[str, Any] = {
            "sql_validations": [],
            "result_validations": [],
            "blocked_sql": 0,
            "evidence": None,
            "overall": "not_applicable",
        }

        # ---- 意图 + 指标口径 ----
        with trace.stage("intent", input_summary=question) as st:
            metric_key = primary_metric_for_question(question)
            st.output(f"命中指标口径：{metric_key}" if metric_key else "未命中指标口径")

        # ---- RAG：schema / 术语 / 口径（Prompt 压缩 + Schema Cache）----
        with trace.stage("schema_retrieval", input_summary=question) as st:
            compression = build_optimized_context(question)
            context = compression.text
            st.output(
                f"上下文 {compression.original_chars} → {compression.compressed_chars} 字符"
                f"（保留表：{', '.join(compression.kept_tables) or '无'}；"
                f"schema cache {'命中' if compression.schema_cache_hit else '未命中'}）"
            )

        # 模板中包含 JSON 示例的花括号，不能用 str.format。
        system_prompt = SYSTEM_PROMPT_TEMPLATE.replace("{context}", context)
        optimization: dict[str, Any] = {
            "strategy": "llm",
            "prompt_compression": compression.to_dict(),
            "context": {
                "dropped_messages": 0,
                "compacted_results": 0,
                "omitted_rows": 0,
            },
            "query_cache": {"hits": 0, "misses": 0},
        }
        total_cost = 0.0
        unknown_cost_calls = 0
        pricing_demo = False
        pricing_currency: str | None = None
        messages: list[dict[str, Any]] = [{"role": "user", "content": question}]
        steps: list[dict[str, Any]] = []
        total_input = total_output = total_cache_read = 0
        last_sql: str | None = None
        last_rows: list[dict[str, Any]] = []
        last_truncated = False
        executed_any = False
        had_rows = False
        response: Any = None

        for step in range(max_steps):
            # 多轮工具调用只保留最近 3 轮，首轮用户问题始终保留
            messages, trim_meta = context_manager.trim_messages(messages, keep_exchanges=3)
            optimization["context"]["dropped_messages"] += trim_meta["dropped_messages"]
            with trace.stage("llm_call", input_summary=f"第 {step + 1} 轮") as st:
                call_started = time.perf_counter()
                try:
                    response = self.client.messages.create(
                        model=self.model,
                        max_tokens=4096,
                        system=system_prompt,
                        tools=[RUN_SQL_TOOL],
                        messages=messages,
                    )
                except Exception as exc:  # noqa: BLE001 - 模型超时/网络错误要留痕
                    st.output(f"模型调用失败：{exc}")
                    trace.finish("failed")
                    return AgentResponse(
                        question=question,
                        mode="llm",
                        status="failed",
                        model=self.model,
                        error=f"模型调用失败：{exc}",
                        suggestions=["稍后重试", "切回规则模式 v1"],
                        reliability=self._finalize_reliability(reliability, "failed"),
                        trace=trace.to_dict(),
                        steps=steps,
                        optimization=optimization,
                    ).to_dict()
                latency_ms = (time.perf_counter() - call_started) * 1000
                inp, out, cache = _usage(response.usage)
                call = cost_tracker.record_call(
                    trace_id=trace.trace_id,
                    model=self.model,
                    usage={
                        "input_tokens": inp,
                        "output_tokens": out,
                        "cache_read_input_tokens": cache,
                    },
                    latency_ms=round(latency_ms, 1),
                )
                if call.get("cost") is None:
                    unknown_cost_calls += 1
                else:
                    total_cost += float(call["cost"])
                pricing_demo = pricing_demo or bool(call.get("demo"))
                pricing_currency = call.get("currency") or pricing_currency
                try:
                    telemetry.record_event(
                        {
                            "event": "model_call_completed",
                            "module": "ask",
                            "status": "success",
                            "duration_ms": round(latency_ms, 1),
                            "meta": {
                                "trace_id": trace.trace_id,
                                "model": self.model,
                                "input_tokens": inp,
                                "output_tokens": out,
                                "cache_read_input_tokens": cache,
                                "cost": call.get("cost"),
                            },
                        }
                    )
                except Exception:  # noqa: BLE001 - 埋点失败不阻断模型调用
                    pass
                st.tokens(inp + out)
                st.output(
                    f"stop_reason={response.stop_reason}，tokens in/out={inp}/{out}，"
                    f"cost={call.get('cost') if call.get('cost') is not None else '未配置价格'}"
                )
            total_input += inp
            total_output += out
            total_cache_read += cache

            text_parts = [b.text for b in response.content if getattr(b, "type", "") == "text"]
            tool_use_blocks = [b for b in response.content if getattr(b, "type", "") == "tool_use"]
            tool_uses = [{"name": b.name, "input": b.input} for b in tool_use_blocks]

            if response.stop_reason != "tool_use":
                trace.record_node(
                    "conclusion",
                    input_summary=f"第 {step + 1} 轮模型输出",
                    output_summary="".join(text_parts),
                )
                steps.append(
                    {"step": step, "assistant_text": "".join(text_parts), "tool_uses": []}
                )
                break

            tool_results = []
            result_blocks = []
            for block in tool_use_blocks:
                sql = (block.input or {}).get("sql", "")
                trace.record_node(
                    "tool_call",
                    input_summary=f"{block.name}({sql[:120]})",
                    output_summary="等待 SQL 校验与执行",
                )
                trace.record_node("sql_generation", input_summary="LLM tool_use", output_summary=sql)

                # ---- 第一层/第二层/第三层：SQL 校验 ----
                validation = validate_sql(sql, question=question, metric_key=metric_key)
                reliability["sql_validations"].append({**validation.to_dict(), "sql": sql})
                if not validation.passed:
                    reliability["blocked_sql"] += 1
                    trace.record_node(
                        "sql_validation",
                        status="failed",
                        input_summary=sql,
                        output_summary=validation.error_message(),
                    )
                    trace.record_node(
                        "error_repair",
                        input_summary="SQL 未通过校验",
                        output_summary="已把失败原因回喂模型，要求修正后重试",
                    )
                    result_str = (
                        "SQL 校验未通过，查询未执行。请修正后重试："
                        f"{validation.error_message()}"
                    )
                    tool_results.append(
                        {"sql": sql, "result": result_str, "row_count": 0, "blocked": True}
                    )
                    result_blocks.append(
                        {"type": "tool_result", "tool_use_id": block.id, "content": result_str}
                    )
                    continue

                trace.record_node(
                    "sql_validation",
                    status="success",
                    input_summary=sql,
                    output_summary=(
                        f"通过；{len(validation.warnings)} 条范围建议"
                        + (
                            "；" + "；".join(w.message for w in validation.warnings)
                            if validation.warnings
                            else ""
                        )
                    ),
                )

                # ---- SQL 执行（唯一入口；Query Cache 命中则跳过执行）----
                row_count = 0
                block_rows: list[dict[str, Any]] | None = None
                cached = cache_manager.get_query(sql, ())
                try:
                    if cached is not None:
                        optimization["query_cache"]["hits"] += 1
                        block_rows = cached.get("rows") or []
                        last_sql = sql
                        last_rows = block_rows
                        last_truncated = bool(cached.get("truncated"))
                        executed_any = True
                        row_count = len(block_rows)
                        had_rows = had_rows or row_count > 0
                        trace.record_node(
                            "sql_execution",
                            status="success",
                            input_summary=sql,
                            output_summary=f"查询缓存命中，{row_count} 行（未重复执行 SQL）",
                        )
                    else:
                        optimization["query_cache"]["misses"] += 1
                        with trace.stage("sql_execution", input_summary=sql) as st:
                            result = run_query(sql)
                            st.output(
                                f"{len(result.rows)} 行，{result.elapsed_ms:.1f}ms，"
                                f"truncated={result.truncated}"
                            )
                        last_sql = sql
                        block_rows = result.rows
                        last_rows = result.rows
                        last_truncated = result.truncated
                        executed_any = True
                        row_count = len(result.rows)
                        had_rows = had_rows or row_count > 0
                        cache_manager.put_query(
                            sql,
                            (),
                            rows=result.rows,
                            truncated=result.truncated,
                            elapsed_ms=result.elapsed_ms,
                        )
                    # 回喂模型的结果做行数 / 字符预算裁剪；完整结果仍在 evidence 中
                    result_str, compact_meta = context_manager.tool_result_text(block_rows)
                    optimization["context"]["compacted_results"] += 1
                    optimization["context"]["omitted_rows"] += compact_meta["omitted_rows"]
                    if last_truncated:
                        result_str += (
                            f"\n（注意：结果超过 {DEFAULT_MAX_ROWS} 行已被截断，"
                            f"以上只是前 {DEFAULT_MAX_ROWS} 行。如需精确答案请改用聚合或 LIMIT。）"
                        )
                except UnsafeQueryError as e:
                    result_str = f"查询被拒绝（非只读）：{e}"
                except QueryTimeoutError as e:
                    result_str = f"查询超时被中断：{e}"
                except Exception as e:  # noqa: BLE001 - 把 SQL 错误回喂给 LLM 自我纠正
                    result_str = f"执行出错：{e}"

                # ---- 结果质量校验 ----
                rv = validate_rows(
                    block_rows or [],
                    metric_key=metric_key,
                    truncated=last_truncated if block_rows is not None else False,
                )
                reliability["result_validations"].append({**rv, "sql": sql})
                trace.record_node(
                    "result_validation",
                    status="success" if rv["passed"] else "failed",
                    input_summary=f"{row_count} 行结果",
                    output_summary=f"passed={rv['passed']}，errors={rv['error_count']}，warnings={rv['warning_count']}",
                )

                if row_count:
                    evidence = evidence_store.add(
                        query=sql,
                        rows=last_rows,
                        result_summary=f"返回 {row_count} 行",
                        metric=metric_key,
                    )
                    # 把当前任务的真实 Evidence ID 回喂模型，最终 Claim 只能引用它。
                    result_str += (
                        f"\n[evidence_id={evidence.evidence_id}; rows={row_count}]"
                    )

                tool_results.append({"sql": sql, "result": result_str, "row_count": row_count})
                result_blocks.append(
                    {"type": "tool_result", "tool_use_id": block.id, "content": result_str}
                )

            steps.append(
                {
                    "step": step,
                    "assistant_text": "".join(text_parts),
                    "tool_uses": tool_uses,
                    "tool_results": tool_results,
                }
            )
            messages.append({"role": "assistant", "content": response.content})
            messages.append({"role": "user", "content": result_blocks})

        final_text = ""
        if response is not None:
            final_text = "".join(
                getattr(b, "text", "") for b in response.content if getattr(b, "type", "") == "text"
            )

        # ---- 证据校验：优先结构化 Claim，缺失/损坏时降级启发式 ----
        clean_text, structured_payloads, parse_error = _extract_structured_claims(final_text)
        with trace.stage(
            "evidence_validation", input_summary=f"{len(evidence_store)} 条查询证据"
        ) as st:
            if structured_payloads:
                evidence_report = _verify_structured_claims(
                    structured_payloads, evidence_validator
                )
            else:
                evidence_report = evidence_validator.claims_from_text(
                    clean_text, metric=metric_key
                )
                if structured_payloads is not None:
                    # 模型给了空 claims 块：说明它没有提交可验证结论，回退启发式。
                    evidence_report["method"] = "structured_claim_empty_fallback"
                    evidence_report["parse_errors"] = [
                        "claims 代码块为空，已回退启发式文本匹配"
                    ]
                    evidence_report["passed"] = False
                elif parse_error:
                    evidence_report["parse_errors"] = [parse_error]
                    evidence_report["passed"] = False
            st.output(
                f"method={evidence_report.get('method', 'unknown')}，"
                f"conclusion {evidence_report['total']} 条，"
                f"verified {evidence_report['verified']} 条，"
                f"unverified {evidence_report['unverified']} 条"
                + (
                    f"，parse_errors={len(evidence_report.get('parse_errors') or [])}"
                    if evidence_report.get("parse_errors")
                    else ""
                )
            )
        trace.record_node(
            "claim_validation",
            status=(
                "success"
                if evidence_report.get("unverified") == 0
                and not evidence_report.get("parse_errors")
                else "failed"
            ),
            input_summary=f"{evidence_report.get('total', 0)} 条结论",
            output_summary=(
                f"method={evidence_report.get('method', 'unknown')}，"
                f"claim_verified={evidence_report.get('verified', 0)}，"
                f"needs_review={evidence_report.get('unverified', 0)}"
                + (
                    f"，parse_errors={len(evidence_report.get('parse_errors') or [])}"
                    if evidence_report.get("parse_errors")
                    else ""
                )
            ),
        )
        reliability["evidence"] = evidence_report
        reliability["evidence_items"] = evidence_store.to_dict()

        if not final_text:
            status = "failed"
            error = "模型在最大步数内没有给出最终回答（可能持续调用工具或输出为空）"
        elif not executed_any:
            status = "needs_clarification"
            error = None
        elif not had_rows:
            status = "insufficient_data"
            error = None
        else:
            status = "ok"
            error = None

        answer_text = (clean_text or "").strip() + _claim_summary_suffix(evidence_report)
        trace.finish("success" if status == "ok" else status)
        return AgentResponse(
            question=question,
            mode="llm",
            status=status,
            suggestions=(
                []
                if status == "ok"
                else ["补全时间范围与维度", "换一种问法", "切回规则模式 v1"]
            ),
            model=self.model,
            steps=steps,
            sql=last_sql,
            rows=last_rows,
            truncated=last_truncated,
            answer=answer_text.strip() or "（agent 未给出文本回答）",
            error=error,
            usage={
                "input_tokens": total_input,
                "output_tokens": total_output,
                "cache_read_input_tokens": total_cache_read,
                "estimated_cost": round(total_cost, 6),
                "cost_currency": pricing_currency,
                "pricing_demo": pricing_demo,
                "unknown_price_calls": unknown_cost_calls,
            },
            reliability=self._finalize_reliability(reliability, status),
            trace=trace.to_dict(),
            claims=evidence_report["claims"],
            optimization=optimization,
        ).to_dict()

    @staticmethod
    def _finalize_reliability(reliability: dict[str, Any], status: str) -> dict[str, Any]:
        """把 SQL / 结果 / 证据三类校验汇总成一个可读结论。"""
        if status != "ok":
            reliability["overall"] = "not_applicable"
            return reliability
        evidence = reliability.get("evidence") or {}
        result_failed = any(
            not item.get("passed", True) for item in reliability.get("result_validations", [])
        )
        truncated = any(
            item.get("truncated") for item in reliability.get("result_validations", [])
        )
        # unknown 指标口径向下游传递（3.5）：可执行，但不能声称已验证。
        semantic_unknown = any(
            item.get("semantic_status") == "unknown"
            for item in reliability.get("sql_validations", [])
        )
        if (
            reliability.get("blocked_sql")
            or result_failed
            or truncated
            or evidence.get("unverified")
            or evidence.get("parse_errors")
            or semantic_unknown
        ):
            reliability["overall"] = "needs_review"
        else:
            reliability["overall"] = "trusted"
        return reliability
