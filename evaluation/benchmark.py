from __future__ import annotations

import json
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

from backend.agents.sql_agent import SqlAgent
from backend.tools.sql_executor import run_query
from backend.validators.evidence_validator import (
    EvidenceStore,
    EvidenceValidator,
    metric_for_field,
)
from backend.validators.result_validator import validate_rows
from backend.validators.sql_validator import validate_sql
from evaluation.scoring import check_case

"""60 条标准 Benchmark 的加载与评测（模块四）。

三类可运行评测：
1. oracle —— 用每条 case 的期望 SQL 跑「可靠性层」：SQL 校验、结果校验、
   结论证据校验。它衡量的是质量保障机制能否接受正确分析，不是 NL2SQL 能力。
2. v1 —— 让规则 Agent 真实回答 60 个问题，再与期望结果集比对。
   规则只覆盖少数意图，低分是能力边界，不是评测 bug。
3. llm —— 让 LLM Agent 回答（需 key，按条计费；默认只跑少量样本）。

评测维度按用户要求拆成五类；离线无法判断「需求理解」时标为 None，
不把未知伪装成通过。
"""

BENCHMARK_PATH = Path(__file__).resolve().parents[1] / "evals" / "benchmark_60.json"


def load_benchmark(path: str | Path | None = None) -> dict[str, Any]:
    target = Path(path) if path else BENCHMARK_PATH
    return json.loads(target.read_text(encoding="utf-8"))


def _first_numeric(rows: list[dict[str, Any]]) -> float | None:
    for row in rows:
        for value in row.values():
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                return float(value)
    return None


def _metric_bound_value(
    rows: list[dict[str, Any]], metric: str | None
) -> tuple[str | None, float | None]:
    """只对能证明字段语义的结果值声明 metric。

    例如 metric=gmv 时优先取 gmv/total_gmv；若结果只有 relative_change、
    share 等派生字段，则降级为无指标数值校验，而不是把派生值冒充 GMV 原值。
    """
    for row in rows:
        for field, value in row.items():
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                if metric and metric_for_field(field, metric):
                    return metric, float(value)
    return None, _first_numeric(rows)


def _rate(values: list[bool]) -> float:
    return round(sum(1 for v in values if v) / len(values), 4) if values else 0.0


def _category_summary(cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for case in cases:
        groups[case["category"]].append(case)
    return [
        {
            "category": category,
            "total": len(items),
            "passed": sum(1 for c in items if c["passed"]),
            "accuracy": _rate([c["passed"] for c in items]),
        }
        for category, items in groups.items()
    ]


def run_oracle_suite(limit: int | None = None) -> dict[str, Any]:
    """可靠性层评测：期望 SQL 必须通过 SQL/结果/证据三层校验。"""
    data = load_benchmark()
    cases = data["cases"][: limit or None]
    started = time.perf_counter()
    results: list[dict[str, Any]] = []

    for case in cases:
        checks: dict[str, bool | None] = {}
        failures: list[str] = []

        validation = validate_sql(
            case["expected_sql"],
            question=case["question"],
            metric_key=case.get("metric"),
        )
        checks["sql_correctness"] = validation.passed
        if not validation.passed:
            failures.append(f"SQL 校验失败：{validation.error_message()}")

        rows: list[dict[str, Any]] = []
        try:
            rows = run_query(case["expected_sql"]).rows
        except Exception as exc:  # noqa: BLE001
            failures.append(f"执行失败：{exc}")

        checks["completeness"] = bool(rows)
        if not rows:
            failures.append("结果为空")

        result_validation = validate_rows(rows, metric_key=case.get("metric"))
        if not result_validation["passed"]:
            failures.extend(
                c["message"] for c in result_validation["checks"] if not c["passed"]
            )

        store = EvidenceStore()
        evidence_metric, value = _metric_bound_value(rows, case.get("metric"))
        evidence = store.add(
            query=case["expected_sql"],
            rows=rows,
            result_summary=f"返回 {len(rows)} 行",
            metric=evidence_metric,
        )
        claim = EvidenceValidator(store).new_claim(
            f"{case['id']} 查询结果 {value}" if value is not None else f"{case['id']} 查询结果",
            evidence_ids=[evidence.evidence_id],
            metric=evidence_metric,
            observed_value=value,
        )
        claim = EvidenceValidator(store).verify_claim(claim)
        checks["factual_accuracy"] = claim.verified
        checks["traceability"] = bool(evidence.evidence_id)
        checks["requirement_understanding"] = None  # 离线语义判断不可得
        if not claim.verified:
            failures.append("结论证据校验未通过")

        applicable = [v for v in checks.values() if v is not None]
        results.append(
            {
                "case_id": case["id"],
                "category": case["category"],
                "question": case["question"],
                "passed": all(applicable),
                "checks": checks,
                "failures": failures,
                "row_count": len(rows),
            }
        )

    duration = round((time.perf_counter() - started) * 1000, 1)
    return _summarize(
        results,
        mode="benchmark_oracle",
        label="Benchmark 60 · 可靠性层（期望 SQL）",
        model=None,
        duration_ms=duration,
        extra={
            "note": "不调用模型；衡量 SQL/结果/证据三层校验，不代表 NL2SQL 正确率。",
        },
    )


def run_v1_suite(limit: int | None = None) -> dict[str, Any]:
    """规则 Agent 的 60 条评测：执行准确率 + 证据/可追溯覆盖。"""
    data = load_benchmark()
    cases = data["cases"][: limit or None]
    agent = SqlAgent()
    results: list[dict[str, Any]] = []
    total_latency = 0.0

    for case in cases:
        expected_rows = run_query(case["expected_sql"]).rows
        start = time.perf_counter()
        answer = agent.answer(case["question"])
        latency_ms = (time.perf_counter() - start) * 1000
        total_latency += latency_ms

        failures = check_case(case, answer, expected_rows)
        rows = answer.get("rows") or []
        claims = answer.get("claims") or []
        unverified = [c for c in claims if not c.get("verified")]
        trace = answer.get("trace") or {}

        checks: dict[str, bool | None] = {
            "requirement_understanding": answer.get("status") == "ok",
            "sql_correctness": not any("结果集比对" in f for f in failures),
            "factual_accuracy": None if not claims else not unverified,
            "completeness": bool(rows) and bool(answer.get("answer")),
            "traceability": bool(trace.get("trace_id")) and len(trace.get("stages") or []) >= 3,
        }
        applicable = [v for v in checks.values() if v is not None]
        results.append(
            {
                "case_id": case["id"],
                "category": case["category"],
                "question": case["question"],
                "passed": all(applicable),
                "checks": checks,
                "failures": failures,
                "status": answer.get("status"),
                "claim_count": len(claims),
                "unverified_claims": len(unverified),
                "latency_ms": round(latency_ms, 1),
                "trace_id": trace.get("trace_id"),
            }
        )

    return _summarize(
        results,
        mode="benchmark_v1",
        label="Benchmark 60 · 规则 Agent v1",
        model=None,
        duration_ms=round(total_latency, 1),
        extra={
            "note": "规则模式只覆盖少量意图；未覆盖的问题按执行准确率计为失败。",
            "total_latency_ms": round(total_latency, 1),
        },
    )


def run_llm_suite(limit: int = 5) -> dict[str, Any] | None:
    """LLM Agent 的抽样评测。按条计费，默认只跑 5 条。"""
    import os

    if not os.environ.get("ANTHROPIC_API_KEY"):
        return None
    from backend.agents.llm_sql_agent import LlmSqlAgent

    data = load_benchmark()
    cases = data["cases"][: max(1, limit)]
    agent = LlmSqlAgent()
    results: list[dict[str, Any]] = []
    total_latency = 0.0
    total_in = total_out = total_cache = 0

    for case in cases:
        expected_rows = run_query(case["expected_sql"]).rows
        start = time.perf_counter()
        answer = agent.answer(case["question"])
        latency_ms = (time.perf_counter() - start) * 1000
        total_latency += latency_ms
        usage = answer.get("usage") or {}
        total_in += int(usage.get("input_tokens") or 0)
        total_out += int(usage.get("output_tokens") or 0)
        total_cache += int(usage.get("cache_read_input_tokens") or 0)

        failures = check_case(case, answer, expected_rows)
        rows = answer.get("rows") or []
        claims = answer.get("claims") or []
        unverified = [c for c in claims if not c.get("verified")]
        trace = answer.get("trace") or {}
        checks: dict[str, bool | None] = {
            "requirement_understanding": answer.get("status") == "ok",
            "sql_correctness": not any("结果集比对" in f for f in failures),
            "factual_accuracy": None if not claims else not unverified,
            "completeness": bool(rows) and bool(answer.get("answer")),
            "traceability": bool(trace.get("trace_id")) and len(trace.get("stages") or []) >= 3,
        }
        applicable = [v for v in checks.values() if v is not None]
        results.append(
            {
                "case_id": case["id"],
                "category": case["category"],
                "question": case["question"],
                "passed": all(applicable),
                "checks": checks,
                "failures": failures,
                "status": answer.get("status"),
                "claim_count": len(claims),
                "unverified_claims": len(unverified),
                "latency_ms": round(latency_ms, 1),
                "trace_id": trace.get("trace_id"),
            }
        )

    return _summarize(
        results,
        mode="benchmark_llm",
        label=f"Benchmark 60 · LLM Agent（抽样 {len(cases)} 条）",
        model=agent.model,
        duration_ms=round(total_latency, 1),
        extra={
            "note": "抽样运行，按条计费；结果不可外推为全部 60 条的表现。",
            "input_tokens": total_in,
            "output_tokens": total_out,
            "cache_read_tokens": total_cache,
        },
    )


def _summarize(
    results: list[dict[str, Any]],
    *,
    mode: str,
    label: str,
    model: str | None,
    duration_ms: float,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    extra = extra or {}

    def dim(name: str) -> float:
        values = [
            r["checks"][name] for r in results if r.get("checks", {}).get(name) is not None
        ]
        return _rate([bool(v) for v in values])

    claim_total = sum(int(r.get("claim_count") or 0) for r in results)
    claim_unverified = sum(int(r.get("unverified_claims") or 0) for r in results)
    summary = {
        "mode": mode,
        "label": label,
        "model": model,
        "num_cases": len(results),
        "passed": sum(1 for r in results if r["passed"]),
        "accuracy": _rate([r["passed"] for r in results]),
        "dimensions": {
            "requirement_understanding": dim("requirement_understanding"),
            "sql_correctness": dim("sql_correctness"),
            "factual_accuracy": dim("factual_accuracy"),
            "completeness": dim("completeness"),
            "traceability": dim("traceability"),
        },
        "hallucination_rate": (
            round(claim_unverified / claim_total, 4) if claim_total else None
        ),
        "claim_count": claim_total,
        "unverified_claims": claim_unverified,
        "total_latency_ms": round(duration_ms, 1),
        "avg_latency_ms": round(duration_ms / len(results), 1) if results else 0.0,
        "categories": _category_summary(results),
        "cases": results,
        **extra,
    }
    return summary


def run_suite(suite: str, limit: int | None = None) -> dict[str, Any]:
    if suite == "oracle":
        return run_oracle_suite(limit)
    if suite == "v1":
        return run_v1_suite(limit)
    if suite == "llm":
        result = run_llm_suite(limit or 5)
        if result is None:
            raise RuntimeError("未设置 ANTHROPIC_API_KEY，无法运行 LLM 评测")
        return result
    raise ValueError(f"不支持的 suite：{suite}")
