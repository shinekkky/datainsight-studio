from __future__ import annotations

import time
from typing import Any, Callable

from backend.agents.business_ops import BusinessOpsAgent
from backend.analysis import metrics_catalog, telemetry
from backend.analysis.reports import REQUIRED_SECTIONS, generate_report
from backend.database.connection import init_db

"""产品分析一致性评测（Product Analysis Suite）。

NL2SQL 评测衡量「SQL 查得对不对」；这一套衡量「分析结论是否自洽、报告是否完整」。
它不是与人工标注逐条比对的准确率，而是对可验证性质做校验：

- 贡献度之和 = 总变化（异动归因的可信度锚点）
- 漏斗阶段单调、转化率在 [0,1]
- 分层占比之和 = 1
- 实验：显著性、置信区间、SRM、护栏结论相互一致
- 报告：必填章节齐全、每条建议都有证据
- 指标知识库：核心指标口径字段完整
- 产品指标：埋点聚合返回契约完整

这些检查全部可在无 key、无外部依赖的情况下运行，适合放进 CI。
"""

CheckFn = Callable[[], list[str]]


def _check(fn: CheckFn) -> tuple[bool, list[str]]:
    try:
        failures = fn()
        return (not failures, failures)
    except Exception as e:  # noqa: BLE001 - 评测需要把异常记为失败而不是中断
        return (False, [f"异常：{e}"])


def _anomaly_consistency() -> list[str]:
    r = BusinessOpsAgent().diagnose_anomaly("gmv")
    total = r["change"]["absolute"]
    failures = []
    for key in ("city_contributions", "category_contributions", "cross_contributions"):
        diff = sum(c["change"] for c in r[key]) - total
        if abs(diff) > 1e-6:
            failures.append(f"{key} 贡献额之和与总变化相差 {diff}")
    return failures


def _anomaly_driver() -> list[str]:
    r = BusinessOpsAgent().diagnose_anomaly("gmv")
    failures = []
    if not r["top_drivers"]:
        failures.append("缺少主要驱动维度")
    if not r["evidence"]:
        failures.append("缺少可读证据")
    if r["top_drivers"] and r["change"]["absolute"] != 0:
        top_sign = 1 if r["top_drivers"][0]["change"] >= 0 else -1
        total_sign = 1 if r["change"]["absolute"] >= 0 else -1
        if top_sign != total_sign:
            failures.append("最大驱动项方向与总变化方向不一致，需人工复核")
    return failures


def _funnel_monotonic() -> list[str]:
    r = BusinessOpsAgent().funnel()
    stages = r["stages"]
    failures = []
    values = [s["value"] for s in stages]
    if values != sorted(values, reverse=True):
        failures.append(f"漏斗阶段不单调：{values}")
    for s in stages:
        for key in ("rate_from_prev", "rate_from_top"):
            if not 0 <= s[key] <= 1:
                failures.append(f"{s['label']} 的 {key} 越界：{s[key]}")
    if r["bottleneck"]["key"] not in {s["key"] for s in stages}:
        failures.append("瓶颈环节不在漏斗阶段内")
    return failures


def _segment_consistency() -> list[str]:
    r = BusinessOpsAgent().segment_users()
    failures = []
    if sum(s["user_count"] for s in r["segments"]) != r["total_users"]:
        failures.append("分档用户数之和 != 总用户数")
    if abs(sum(s["gmv_share"] for s in r["segments"]) - 1.0) > 1e-6:
        failures.append("分档 GMV 占比之和 != 1")
    shops = BusinessOpsAgent().segment_shops()
    share = shops["pareto"]["top_20pct_shop_share"]
    if not 0 < share <= 1:
        failures.append(f"商家集中度越界：{share}")
    return failures


def _experiment_ground_truth() -> list[str]:
    """演示数据的已知真值：treatment 客单价 ×1.08，人均 GMV 应显著提升。"""
    r = BusinessOpsAgent().analyze_experiment()
    failures = []
    if r["treatment"]["avg_gmv"] <= r["control"]["avg_gmv"]:
        failures.append("实验组人均 GMV 未高于对照组")
    if not r["statistical_test"]["significant"]:
        failures.append(f"应检测到显著差异，实际 p={r['statistical_test']['p_value']}")
    if r["lift"]["relative"] <= 0:
        failures.append("提升幅度应大于 0")
    return failures


def _experiment_validity() -> list[str]:
    r = BusinessOpsAgent().analyze_experiment()
    failures = []
    ci = r["confidence_interval"]
    lift = r["lift"]["absolute"]
    if not (ci["low"] <= lift <= ci["high"]):
        failures.append("提升幅度不在置信区间内")
    if not ci["excludes_zero"]:
        failures.append("置信区间未排除 0")
    if not r["srm"]["pass"]:
        failures.append("SRM 分流检查未通过")
    if len(r["guardrails"]) < 2:
        failures.append("护栏指标不足 2 个")
    orders = next((g for g in r["guardrails"] if g["key"] == "orders_per_user"), None)
    if orders is None:
        failures.append("缺少人均订单数护栏")
    elif abs(orders["relative"]) > 0.05:
        failures.append(f"人均订单数护栏波动过大：{orders['relative']:.2%}")
    if r["decision"]["status"] not in {"ship", "canary", "hold", "stop", "blocked"}:
        failures.append(f"未知决策状态：{r['decision']['status']}")
    return failures


def _catalog_complete() -> list[str]:
    required = {
        "gmv", "orders", "impressions", "clicks", "ctr", "order_cvr", "aov",
        "arpu", "repurchase_rate", "ab_lift", "ab_p_value", "ab_srm",
        "task_completion_rate", "feedback_csat",
    }
    keys = {m["key"] for m in metrics_catalog.METRIC_CATALOG}
    failures = [f"缺少指标 {k}" for k in sorted(required - keys)]
    for m in metrics_catalog.METRIC_CATALOG:
        for field in ("definition", "formula", "source", "owner", "caveats"):
            if not m.get(field):
                failures.append(f"{m['key']} 缺少字段 {field}")
    if len(metrics_catalog.METRIC_CATALOG) < 12:
        failures.append("指标数量少于 12 个")
    return failures


def _report_complete() -> list[str]:
    r = generate_report("weekly", "gmv", save=False)
    ids = {s["id"] for s in r["sections"]}
    failures = [f"缺少报告章节 {sid}" for sid in REQUIRED_SECTIONS if sid not in ids]
    if "贡献" not in r["markdown"]:
        failures.append("报告缺少异动贡献证据")
    if "合成演示数据" not in r["markdown"]:
        failures.append("报告缺少数据边界声明")
    if not r["summary"]:
        failures.append("报告摘要为空")
    return failures


def _recommendation_evidence() -> list[str]:
    r = generate_report("weekly", "gmv", save=False)
    section = next((s for s in r["sections"] if s["id"] == "recommendations"), None)
    if not section:
        return ["缺少行动建议章节"]
    items = section["data"]["items"]
    if not items:
        return ["行动建议为空"]
    failures = []
    for i, rec in enumerate(items, start=1):
        for field in ("priority", "action", "evidence"):
            if not rec.get(field):
                failures.append(f"第 {i} 条建议缺少 {field}")
    if not any(x["priority"] == "P0" for x in items):
        failures.append("没有 P0 建议，优先级分层不完整")
    return failures


def _telemetry_contract() -> list[str]:
    r = telemetry.product_metrics(days=30)
    required = {
        "task_completion_rate", "tasks", "avg_task_duration_ms",
        "sql_execution_success_rate", "sql_executions",
        "feature_usage", "report_success_rate", "csat", "helpful_rate", "notes",
    }
    return [f"产品指标缺少字段 {k}" for k in sorted(required - set(r))]


CASES: list[tuple[str, str, CheckFn]] = [
    ("anomaly_contribution_consistency", "异动贡献度之和 = 总变化", _anomaly_consistency),
    ("anomaly_driver_evidence", "主要驱动维度与证据方向一致", _anomaly_driver),
    ("funnel_monotonic", "漏斗阶段单调且转化率合法", _funnel_monotonic),
    ("segment_share_consistency", "分层人数/占比自洽", _segment_consistency),
    ("experiment_ground_truth", "实验检测到演示数据已知效应", _experiment_ground_truth),
    ("experiment_validity", "实验置信区间/SRM/护栏/决策自洽", _experiment_validity),
    ("metric_catalog_complete", "指标口径字段完整", _catalog_complete),
    ("report_sections_complete", "报告必填章节与边界声明完整", _report_complete),
    ("recommendation_evidence", "每条行动建议都有证据与优先级", _recommendation_evidence),
    ("telemetry_contract", "产品指标聚合契约完整", _telemetry_contract),
]


def run_product_suite() -> dict[str, Any]:
    """跑分析一致性评测，返回与 NL2SQL 评测一致的 suite 结构，可落库对比。"""
    init_db()
    cases = []
    total_latency = 0.0
    for case_id, name, fn in CASES:
        start = time.perf_counter()
        passed, failures = _check(fn)
        latency_ms = (time.perf_counter() - start) * 1000
        total_latency += latency_ms
        cases.append(
            {
                "case_id": case_id,
                "name": name,
                "passed": passed,
                "failures": failures,
                "latency_ms": round(latency_ms, 1),
            }
        )
    return {
        "mode": "product",
        "model": None,
        "label": "分析一致性 + 产品指标校验",
        "num_cases": len(CASES),
        "passed": sum(1 for c in cases if c["passed"]),
        "cases": cases,
        "total_latency_ms": round(total_latency, 1),
        "input_tokens": 0,
        "output_tokens": 0,
        "cache_read_tokens": 0,
    }
