from __future__ import annotations

import re
from typing import Any

from backend.agents.base import AgentResponse
from backend.agents.pipeline import PipelineTrace
from backend.optimization import cache_manager
from backend.skills.local_life_skills import SKILL_REGISTRY, match_skill
from backend.tools.sql_executor import run_query
from backend.validators.evidence_validator import EvidenceStore, EvidenceValidator
from backend.validators.metric_bindings import primary_metric_for_question
from backend.validators.result_validator import validate_rows
from backend.validators.sql_validator import validate_sql

# 信息不足时用于提示的示例问法（不新增能力，只帮助用户把问题问完整）
_EXAMPLE_QUESTIONS = [
    "最近 7 天各城市 GMV 排名？",
    "最近天津哪个品类的 GMV 最高？",
    "哪个城市 GMV 最高？",
]
_METRIC_HINTS = ("gmv", "订单", "转化", "点击", "曝光", "客单", "留存", "复购", "实验", "指标")
_CITIES = ("天津", "北京", "上海", "广州")


def _missing_info(question: str) -> list[str]:
    """轻量的信息完整性检查：只判断问法里有没有时间 / 维度，不做意图识别扩展。"""
    missing: list[str] = []
    has_time = bool(
        re.search(r"(最近|过去|本周|上周|今天|昨天|本月|上月|\d+\s*(天|周|月))", question)
    )
    if not has_time:
        missing.append("时间范围")
    if (
        not any(city in question for city in _CITIES)
        and "城市" not in question
        and "品类" not in question
    ):
        missing.append("城市/品类")
    if not any(word in question for word in ("城市", "品类", "维度", "趋势", "对比", "排名")):
        missing.append("分析维度")
    return missing


class SqlAgent:
    """第一版 SQL Agent：问题 →（skill 注册表派发）→ SQL → SQLite 执行 → 组回答。

    设计目标是让「SQL 从哪来」成为唯一可替换点：第一版由 SKILL_REGISTRY 里
    各 skill 自带的问题模式派发到参数化 SQL 模板，第二版把同一处换成 LLM 即可，
    run_query 与组回答逻辑不动。新增 v1 能力 = 在 skills 里注册一个新 skill。
    """

    def answer(self, question: str) -> dict[str, Any]:
        """对外入口：无论成功、澄清还是失败，都带上状态机 trace。"""
        question = (question or "").strip()
        trace = PipelineTrace(question)
        trace.record_node("request_received", input_summary=question)
        try:
            result = self._answer(question, trace)
        except Exception as exc:  # noqa: BLE001 - 未预期异常也要留下可解释记录
            trace.finish("failed")
            return AgentResponse(
                question=question,
                mode="v1",
                status="failed",
                error=str(exc),
                suggestions=["换一种问法", "缩小时间或维度范围"],
                reliability={"overall": "not_applicable", "error": str(exc)},
                trace=trace.to_dict(),
            ).to_dict()
        status = result.get("status")
        trace.finish("success" if status == "ok" else status)
        result["trace"] = trace.to_dict()
        return result

    def _answer(self, question: str, trace: PipelineTrace) -> dict[str, Any]:
        with trace.stage("intent", input_summary=question) as st:
            skill = match_skill(question)
            st.output(f"命中 skill：{skill['intent']}" if skill else "未命中 skill")

        if skill is None:
            supported = "、".join(s.description for s in SKILL_REGISTRY.values())
            if not question:
                return AgentResponse(
                    question=question,
                    mode="v1",
                    status="needs_clarification",
                    missing=["问题描述"],
                    suggestions=_EXAMPLE_QUESTIONS,
                    answer="请先描述你想分析的业务问题，例如：最近 7 天各城市 GMV 排名？",
                ).to_dict()
            if any(hint in question.lower() for hint in _METRIC_HINTS):
                missing = _missing_info(question)
                if not missing:
                    # 信息已经齐全，但规则模式没有对应 skill：诚实说明能力边界，
                    # 而不是继续要求用户"补充信息"。
                    if any(k in question for k in ("转化", "留存", "复购", "趋势")):
                        answer = (
                            "规则模式目前只覆盖 GMV 排行类问题，暂不支持转化率 / 留存 / 趋势类问答。"
                            "可以到「指标分析」查看下单转化率、转化漏斗与留存，或切换到 LLM 模式 v2。"
                        )
                    else:
                        answer = (
                            "当前规则模式没有匹配到这个问题的查询模板。"
                            "可以换用下方示例问法，或到「指标分析」查看标准化分析结果。"
                        )
                    return AgentResponse(
                        question=question,
                        mode="v1",
                        status="unsupported",
                        suggestions=_EXAMPLE_QUESTIONS,
                        answer=answer,
                    ).to_dict()
                missing_text = "、".join(missing) if missing else "更明确的指标 / 维度"
                return AgentResponse(
                    question=question,
                    mode="v1",
                    status="needs_clarification",
                    missing=missing,
                    suggestions=_EXAMPLE_QUESTIONS,
                    answer=(
                        f"这个问题还缺一些信息：{missing_text}。"
                        "补全后我才能生成可靠的查询，而不是猜一个范围。"
                    ),
                ).to_dict()
            return AgentResponse(
                question=question,
                mode="v1",
                status="unsupported",
                suggestions=_EXAMPLE_QUESTIONS,
                answer=f"抱歉，第一版只支持这些问题：{supported}",
            ).to_dict()

        metric_key = primary_metric_for_question(question)
        trace.record_node("sql_generation", input_summary=skill["intent"], output_summary=skill["sql"])
        validation = validate_sql(skill["sql"], question=question, metric_key=metric_key)
        trace.record_node(
            "sql_validation",
            status="success" if validation.passed else "failed",
            input_summary=skill["sql"],
            output_summary=validation.to_dict(),
        )
        reliability: dict[str, Any] = {
            "sql_validation": {**validation.to_dict(), "sql": skill["sql"]},
            "blocked_sql": 0 if validation.passed else 1,
            "evidence": None,
            "overall": "not_applicable",
        }
        if not validation.passed:
            # 规则模板理论上都应通过；不通过说明模板/口径绑定有 bug，宁可失败不可带病执行
            return AgentResponse(
                question=question,
                mode="v1",
                status="failed",
                intent=skill["intent"],
                sql=skill["sql"],
                params=list(skill["params"]),
                error=validation.error_message(),
                suggestions=["换一种问法", "联系数据团队核对指标口径"],
                answer="这条 SQL 未通过可靠性校验，因此没有执行。",
                reliability=reliability,
            ).to_dict()

        optimization: dict[str, Any] = {
            "strategy": "rule",
            "query_cache": {"hits": 0, "misses": 0},
        }
        try:
            cached = cache_manager.get_query(skill["sql"], skill["params"])
            if cached is not None:
                optimization["query_cache"]["hits"] += 1
                rows = cached.get("rows") or []
                truncated = bool(cached.get("truncated"))
                trace.record_node(
                    "sql_execution",
                    status="success",
                    input_summary=skill["sql"],
                    output_summary=f"查询缓存命中，{len(rows)} 行（未重复执行 SQL）",
                )
            else:
                optimization["query_cache"]["misses"] += 1
                with trace.stage("sql_execution", input_summary=skill["sql"]) as st:
                    result = run_query(skill["sql"], skill["params"])
                    st.output(
                        f"{len(result.rows)} 行，{result.elapsed_ms:.1f}ms，"
                        f"truncated={result.truncated}"
                    )
                rows = result.rows
                truncated = result.truncated
                cache_manager.put_query(
                    skill["sql"],
                    skill["params"],
                    rows=rows,
                    truncated=truncated,
                    elapsed_ms=result.elapsed_ms,
                )
        except Exception as exc:  # noqa: BLE001 - 把执行异常转成可展示的失败状态
            return AgentResponse(
                question=question,
                mode="v1",
                status="failed",
                intent=skill["intent"],
                sql=skill["sql"],
                params=list(skill["params"]),
                error=str(exc),
                suggestions=["换一种问法", "缩小时间或维度范围"],
                answer="这次查询没有执行成功，原因见下方错误说明。",
                reliability=reliability,
            ).to_dict()

        answer_text = self._compose_answer(question, skill, rows)
        status = "ok" if rows else "insufficient_data"
        with trace.stage("conclusion", input_summary=skill["intent"]) as st:
            st.output(answer_text)
        result_validation = validate_rows(
            rows, metric_key=metric_key, truncated=truncated
        )
        reliability["result_validation"] = result_validation
        reliability["truncated"] = truncated
        trace.record_node(
            "result_validation",
            status="success" if result_validation["passed"] else "failed",
            input_summary=f"{len(rows)} 行结果",
            output_summary=(
                f"status={result_validation['status']}，"
                f"errors={result_validation['error_count']}，"
                f"warnings={result_validation['warning_count']}"
            ),
        )

        store = EvidenceStore()
        claims: list[dict[str, Any]] = []
        with trace.stage("evidence_validation", input_summary=f"{len(rows)} 行结果") as st:
            if rows:
                store.add(
                    query=skill["sql"],
                    rows=rows,
                    result_summary=f"返回 {len(rows)} 行",
                    metric=metric_key,
                )
            evidence_report = EvidenceValidator(store).claims_from_text(answer_text, metric=metric_key)
            st.output(
                f"conclusion {evidence_report['total']} 条，"
                f"heuristic matched {evidence_report.get('evidence_matched', 0)} 条，"
                f"claim verified {evidence_report['verified']} 条"
            )
            claims = evidence_report["claims"]
        trace.record_node(
            "claim_validation",
            status="success" if evidence_report.get("verified") == evidence_report.get("total") else "failed",
            input_summary=f"{evidence_report.get('total', 0)} 条结论",
            output_summary=(
                f"claim_verified={evidence_report.get('verified', 0)}，"
                f"needs_review={evidence_report.get('unverified', 0)}"
            ),
        )
        reliability["evidence"] = evidence_report
        reliability["evidence_items"] = store.to_dict()
        # unknown 指标口径必须向下游传递（3.5）：可执行，但不能声称已验证。
        semantic_unknown = reliability.get("sql_validation", {}).get("semantic_status") == "unknown"
        if status != "ok":
            reliability["overall"] = "not_applicable"
        elif (
            truncated
            or evidence_report.get("unverified")
            or not result_validation["passed"]
            or semantic_unknown
        ):
            reliability["overall"] = "needs_review"
        else:
            reliability["overall"] = "trusted"

        return AgentResponse(
            question=question,
            mode="v1",
            status=status,
            suggestions=[] if rows else ["放宽时间范围", "换一个城市或品类"],
            intent=skill["intent"],
            sql=skill["sql"],
            params=list(skill["params"]),
            rows=rows,
            truncated=truncated,
            answer=answer_text,
            reliability=reliability,
            claims=claims,
            optimization=optimization,
        ).to_dict()

    def _compose_answer(
        self, question: str, skill: dict[str, Any], rows: list[dict[str, Any]]
    ) -> str:
        if not rows:
            return "查询到 0 行结果，当前数据无法支持结论。可以放宽时间范围或减少筛选条件。"

        if skill["intent"] == "top_category_by_gmv":
            city = skill["params"][0]
            top = rows[0]
            return (
                f"在最近这段时间，{city} GMV 最高的品类是「{top['category']}」，"
                f"合计 GMV 为 ¥{top['total_gmv']:,.2f}。"
            )

        if skill["intent"] == "total_gmv_by_city":
            top = rows[0]
            return f"GMV 最高的城市是「{top['city']}」，合计 ¥{top['total_gmv']:,.2f}。"

        return str(rows[0])


# 便于 API 层一次性拿到可支持的意图列表
SUPPORTED_INTENTS = list(SKILL_REGISTRY.keys())
