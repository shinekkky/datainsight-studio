from __future__ import annotations

import math

import pytest

from backend.agents.business_ops import (
    BusinessOpsAgent,
    _experiment_decision,
    _guardrail,
)
from backend.database.connection import init_db
from backend.validators.metric_bindings import catalog_rule_consistency
from backend.validators.result_validator import (
    validate_analysis_result,
    validate_rows,
)
from backend.validators.sql_validator import validate_sql


def setup_module(module) -> None:
    init_db()


# ---- 指标语义：真实读取字段，而不是 SELECT 别名 ----

@pytest.mark.parametrize(
    "metric,sql,expected_status",
    [
        ("gmv", "SELECT SUM(gmv) AS x FROM daily_metrics", "verified"),
        ("gmv", "SELECT SUM(total_amount) AS gmv FROM orders", "verified"),
        ("gmv", "SELECT SUM(revenue) AS gmv FROM ec_orders", "mismatch"),
        ("gmv", "SELECT COUNT(*) AS gmv FROM daily_metrics", "mismatch"),
        ("ctr", "SELECT SUM(clicks) * 1.0 / SUM(impressions) AS ctr FROM daily_metrics", "verified"),
        ("ctr", "SELECT SUM(clicks) AS ctr FROM daily_metrics", "mismatch"),
        ("ctr", "SELECT SUM(impressions) AS ctr FROM daily_metrics", "mismatch"),
        ("aov", "SELECT SUM(gmv) * 1.0 / SUM(orders) AS aov FROM daily_metrics", "verified"),
        ("aov", "SELECT SUM(gmv) AS aov FROM daily_metrics", "mismatch"),
        ("arpu", "SELECT SUM(total_amount) * 1.0 / COUNT(DISTINCT user_id) AS arpu FROM orders WHERE pay_status = 'success'", "verified"),
        ("revenue", "SELECT SUM(gmv) AS revenue FROM daily_metrics", "mismatch"),
        ("revenue", "SELECT SUM(pay_amount) AS revenue FROM payments WHERE pay_status = 'success'", "verified"),
        ("retention", "SELECT user_id FROM users", "mismatch"),
        ("retention", "SELECT user_id, order_date FROM user_orders", "verified"),
        ("repurchase_rate", "SELECT user_id FROM users", "mismatch"),
        ("not_registered", "SELECT SUM(gmv) FROM daily_metrics", "unknown"),
    ],
)
def test_metric_semantic_binding(metric: str, sql: str, expected_status: str) -> None:
    report = validate_sql(sql, metric_key=metric)
    assert report.semantic_status == expected_status
    if expected_status == "mismatch":
        assert report.passed is False
        assert any(i.code == "metric_mismatch" for i in report.errors)
    else:
        assert report.passed is True
    binding = report.metric_binding
    assert binding["status"] == expected_status
    assert "rule" in binding and "reason" in binding


def test_metric_catalog_and_binding_rules_are_consistent() -> None:
    assert catalog_rule_consistency() == []


def test_multi_metric_question_checks_every_metric() -> None:
    # 只查了 GMV，但问题同时问点击率：次要指标的口径错误也要被拦下。
    incomplete = validate_sql(
        "SELECT SUM(gmv) AS gmv FROM daily_metrics",
        question="最近 7 天 GMV 和点击率分别是多少？",
    )
    assert incomplete.passed is False
    assert any("ctr" in i.message for i in incomplete.errors)
    assert {b["metric"] for b in incomplete.metric_bindings} >= {"gmv", "ctr"}

    complete = validate_sql(
        "SELECT SUM(gmv) AS gmv, SUM(clicks) * 1.0 / SUM(impressions) AS ctr "
        "FROM daily_metrics",
        question="最近 7 天 GMV 和点击率分别是多少？",
    )
    assert complete.passed is True


# ---- Result Validation ----

def test_relative_lift_beyond_one_is_valid() -> None:
    report = validate_rows([{"relative_lift": 2.5}], metric_key="gmv")
    assert report["passed"] is True
    assert report["status"] == "passed"


def test_negative_relative_lift_is_valid() -> None:
    assert validate_rows([{"relative_lift": -0.5}])["passed"] is True


def test_percent_display_fields_use_zero_to_hundred_scale() -> None:
    assert validate_rows([{"ctr_pct": 55.5}])["passed"] is True
    assert validate_rows([{"ctr_pct": 150}])["passed"] is False
    # 普通比率仍是 0-1；百分数字段 1.5 表示 1.5%，合法。
    assert validate_rows([{"ctr": 1.5}])["passed"] is False
    assert validate_rows([{"ctr_pct": 1.5}])["passed"] is True


def test_growth_percentages_may_exceed_hundred() -> None:
    assert validate_rows([{"growth_pct": 150}])["passed"] is True
    assert validate_rows([{"yoy_change_pct": -30}])["passed"] is True
    assert validate_rows([{"relative_lift_pct": 250}])["passed"] is True


def test_p_value_must_be_in_unit_interval() -> None:
    bad = validate_rows([{"p_value": 1.2}])
    assert bad["passed"] is False
    assert any(c["name"] == "ratio_range" and not c["passed"] for c in bad["checks"])
    good = validate_rows([{"p_value": 0.03}])
    assert good["passed"] is True


def test_negative_metric_detected_but_negative_change_is_not() -> None:
    assert validate_rows([{"gmv": -1}], metric_key="gmv")["passed"] is False
    assert validate_rows([{"change": -100}], metric_key="gmv")["passed"] is True


def test_nan_and_infinity_are_rejected() -> None:
    for value in (float("nan"), float("inf"), float("-inf")):
        report = validate_rows([{"gmv": value}], metric_key="gmv")
        assert report["passed"] is False
        assert any(c["name"] == "finite_numbers" for c in report["checks"])


def test_empty_funnel_does_not_pass_monotonicity() -> None:
    report = validate_analysis_result("funnel", {"stages": []})
    assert report["passed"] is False
    check = next(c for c in report["checks"] if c["name"] == "funnel_monotonic")
    assert check["status"] == "insufficient_data"


def test_missing_segment_share_is_insufficient_data() -> None:
    report = validate_analysis_result(
        "segmentation", {"segments": [{"tier": "高价值", "user_count": 10}]}
    )
    assert report["passed"] is False
    check = next(c for c in report["checks"] if c["name"] == "segment_share_sum")
    assert check["status"] == "insufficient_data"


def test_wrong_segment_share_sum_is_failure() -> None:
    report = validate_analysis_result(
        "segmentation",
        {"segments": [{"gmv_share": 0.4}, {"gmv_share": 0.4}]},
    )
    assert report["passed"] is False
    assert any(c["name"] == "segment_share_sum" and c["status"] == "fail" for c in report["checks"])


def test_truncation_enters_reliability() -> None:
    report = validate_rows([{"gmv": 1}], metric_key="gmv", truncated=True)
    assert report["truncated"] is True
    assert report["status"] == "passed_with_warnings"
    check = next(c for c in report["checks"] if c["name"] == "not_truncated")
    assert check["passed"] is False


def test_missing_experiment_statistics_is_insufficient_data() -> None:
    report = validate_analysis_result(
        "ab_experiment", {"statistical_test": {}, "srm": {}, "confidence_interval": {}}
    )
    assert report["status"] == "insufficient_data"
    assert report["insufficient_data_count"] >= 1


# ---- A/B 实验：完整分流样本 ----

def test_experiment_includes_users_without_orders() -> None:
    result = BusinessOpsAgent().analyze_experiment()
    assert result["assignment_source"] == "experiment_assignments"
    assert result["sample"]["total_users"] == 600
    assert result["sample"]["no_order_users"] > 0
    assert result["control"]["user_count"] + result["treatment"]["user_count"] == 600
    # 均值必须能被 total / user_count 复算（含未下单用户的 0）
    control = result["control"]
    assert control["avg_gmv"] == pytest.approx(
        control["total_gmv"] / control["user_count"], rel=1e-9
    )
    assert result["power"]["mde_relative"] > 0
    assert result["confidence_interval"]["low"] <= result["lift"]["absolute"]
    assert result["lift"]["absolute"] <= result["confidence_interval"]["high"]


def test_experiment_handles_missing_assignment_table(monkeypatch) -> None:
    import backend.agents.business_ops as ops

    monkeypatch.setattr(ops, "_experiment_assignment_rows", lambda: ([], "unavailable"))
    result = BusinessOpsAgent().analyze_experiment()
    assert result["status"] == "insufficient_data"
    assert "分流" in result["answer"]


def test_guardrail_failure_prevents_unconditional_ship() -> None:
    guardrail = _guardrail("orders_per_user", "人均订单数", 1.0, 0.8, 0.1, 0.1, 300, 300)
    assert guardrail["pass"] is False
    decision = _experiment_decision(
        True,
        0.1,
        [guardrail],
        {"pass": True, "p_value": 0.5},
    )
    assert decision["status"] == "canary"
    assert decision["status"] != "ship"


def test_srm_failure_blocks_decision() -> None:
    decision = _experiment_decision(
        True, 0.1, [], {"pass": False, "p_value": 0.0001}
    )
    assert decision["status"] == "blocked"


def test_insufficient_sample_holds_instead_of_shipping() -> None:
    decision = _experiment_decision(False, 0.02, [], {"pass": True, "p_value": 0.5})
    assert decision["status"] == "hold"


def test_business_ops_rejects_invalid_windows() -> None:
    agent = BusinessOpsAgent()
    with pytest.raises(ValueError):
        agent.funnel(days=0)
    with pytest.raises(ValueError):
        agent.retention(days=0)
    with pytest.raises(ValueError):
        agent.dimension_analysis(current_days=0)
    with pytest.raises(ValueError):
        agent.diagnose_anomaly(baseline_days=999)


def test_window_does_not_silently_overlap_when_data_is_short() -> None:
    from backend.agents.business_ops import _window

    with pytest.raises(ValueError):
        _window(["2026-09-14"], "2026-09-14", 3, 5)


# ---- 3.7 反向 CTR：分子分母方向反了不应通过（当前只检查字段存在） ----

def test_reverse_ctr_is_mismatch() -> None:
    """反向 CTR（分母/分子颠倒）应被识别为 mismatch。"""
    report = validate_sql(
        "SELECT SUM(impressions) * 1.0 / SUM(clicks) AS ctr FROM daily_metrics",
        metric_key="ctr",
    )
    assert report.semantic_status == "mismatch"
    assert report.passed is False
    assert any("方向" in i.message for i in report.errors)


def test_ctr_without_division_is_mismatch() -> None:
    """只列出 SUM(clicks) 和 SUM(impressions) 但没有除法，不应 verified。"""
    report = validate_sql(
        "SELECT SUM(clicks) AS clicks, SUM(impressions) AS impressions FROM daily_metrics",
        metric_key="ctr",
    )
    assert report.semantic_status == "mismatch"
    assert any("除法" in i.message for i in report.errors)


# ---- 3.8 预计算列来源不可信 → unknown ----

def test_precomputed_column_without_metadata_is_unknown() -> None:
    """上传表里的 ctr 列不能无条件 verified（缺少来源元数据）。"""
    from backend.database.upload import ingest_csv
    from backend.tools.sql_executor import execute_query

    info = ingest_csv("precomputed_test.csv", b"ctr,gmv\n0.05,1000\n")
    # 直接读 ctr 列 → 不应 verified
    report = validate_sql(
        f'SELECT ctr FROM "{info["table_name"]}"',
        metric_key="ctr",
    )
    assert report.semantic_status == "unknown"


# ---- 3.5 unknown 向下游传递 ----

def test_unknown_status_does_not_block_execution_but_marks_unverified() -> None:
    """unknown 指标的 SQL 可以执行（passed=True），但 semantic_status=unknown。"""
    report = validate_sql(
        "SELECT SUM(gmv) FROM daily_metrics",
        metric_key="not_registered",
    )
    assert report.passed is True  # 可执行
    assert report.semantic_status == "unknown"  # 但指标未验证
    # issue 是 warning 不是 error
    assert any(i.code == "metric_unverified" and i.severity == "warning" for i in report.issues)


# ---- 4.6 额外 variant 不应被静默丢弃 ----

def test_extra_experiment_variant_is_rejected(monkeypatch) -> None:
    """存在 control/treatment 之外的 variant 时，拒绝用两组口径分析。"""
    import backend.agents.business_ops as ops

    rows = [
        {"grp": "control", "user_id": "u1", "gmv": 100, "orders": 1},
        {"grp": "treatment", "user_id": "u2", "gmv": 100, "orders": 1},
        {"grp": "holdout", "user_id": "u3", "gmv": 100, "orders": 1},
    ]
    monkeypatch.setattr(ops, "_experiment_assignment_rows", lambda: (rows, "experiment_assignments"))
    result = BusinessOpsAgent().analyze_experiment()
    assert result["status"] == "unsupported"
    assert "holdout" in result["answer"]


# ---- 最终收尾：字段绑定 / 公式 / 语义状态分离 ----

def test_binding_exposes_field_formula_and_semantic_status() -> None:
    verified = validate_sql(
        "SELECT SUM(clicks) * 1.0 / SUM(impressions) AS ctr FROM daily_metrics",
        metric_key="ctr",
    ).metric_binding
    assert verified["field_binding_status"] == "verified"
    assert verified["formula_status"] == "verified"
    assert verified["semantic_status"] == "verified"

    # revenue 的字段绑定通过，但没有配置公式规则：公式状态必须独立标记。
    revenue = validate_sql(
        "SELECT SUM(pay_amount) AS revenue FROM payments WHERE pay_status = 'success'",
        metric_key="revenue",
    ).metric_binding
    assert revenue["field_binding_status"] == "verified"
    assert revenue["formula_status"] == "not_applicable"
    assert revenue["semantic_status"] == "verified"


def test_ctr_alias_specific_reverse_formula_is_mismatch() -> None:
    """同一 SQL 中有正确和反向两个除法时，必须看 ctr 别名对应的表达式。"""
    report = validate_sql(
        "SELECT SUM(clicks) * 1.0 / SUM(impressions) AS ok, "
        "SUM(impressions) * 1.0 / SUM(clicks) AS ctr FROM daily_metrics",
        metric_key="ctr",
    )
    assert report.metric_binding["formula_status"] == "mismatch"
    assert report.semantic_status == "mismatch"
    assert report.passed is False
    assert "方向" in report.metric_binding["reason"]


def test_ctr_integer_division_risk_is_not_verified() -> None:
    """SUM(clicks) / SUM(impressions) 在 SQLite 上可能整数除法。"""
    report = validate_sql(
        "SELECT SUM(clicks) / SUM(impressions) AS ctr FROM daily_metrics",
        metric_key="ctr",
    )
    assert report.metric_binding["field_binding_status"] == "verified"
    assert report.metric_binding["formula_status"] == "unknown"
    assert report.semantic_status == "unknown"
    assert report.passed is True  # unknown 不阻断，但不得宣称 verified
    assert any("整数除法" in i.message for i in report.warnings)


def test_avg_of_ratio_is_not_accepted_for_ctr() -> None:
    """CTR 定义是聚合分子/分母，不能把行级比率的 AVG 当口径。"""
    report = validate_sql(
        "SELECT AVG(clicks * 1.0 / impressions) AS ctr FROM daily_metrics",
        metric_key="ctr",
    )
    assert report.metric_binding["formula_status"] == "mismatch"
    assert report.semantic_status == "mismatch"
    assert report.passed is False
    assert "AVG" in report.metric_binding["reason"]


def test_revenue_requires_payment_success_filter() -> None:
    """订单表营收必须按支付成功口径过滤，否则不能直接通过。"""
    report = validate_sql(
        "SELECT SUM(total_amount) AS revenue FROM orders", metric_key="revenue"
    )
    assert report.metric_binding["field_binding_status"] == "verified"
    assert report.metric_binding["semantic_status"] != "verified"
    assert report.semantic_status != "verified"
    assert report.passed is False


def test_unknown_metric_exposes_independent_unknown_statuses() -> None:
    report = validate_sql(
        "SELECT SUM(gmv) FROM daily_metrics", metric_key="not_registered"
    )
    binding = report.metric_binding
    assert binding["field_binding_status"] == "unknown"
    assert binding["formula_status"] == "unknown"
    assert binding["semantic_status"] == "unknown"
    assert report.semantic_status == "unknown"


# ---- 最终修复：支付成功过滤必须验证真实 WHERE 条件 ----

def _revenue_binding(sql: str) -> dict:
    report = validate_sql(sql, metric_key="revenue")
    return {"report": report, "binding": report.metric_binding or {}}


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT SUM(total_amount) AS revenue FROM orders WHERE pay_status = 'success'",
        "SELECT SUM(pay_amount) AS revenue FROM payments WHERE pay_status = 'success'",
        "SELECT SUM(o.total_amount) AS revenue FROM orders o "
        "WHERE o.pay_status = 'success' AND o.order_status = 'completed'",
        "SELECT SUM(total_amount) AS revenue FROM orders "
        "WHERE (pay_status = 'success' AND order_status = 'completed')",
    ],
)
def test_payment_success_filter_is_verified(sql: str) -> None:
    result = _revenue_binding(sql)
    assert result["binding"]["field_binding_status"] == "verified"
    assert result["binding"]["semantic_status"] == "verified"
    assert result["report"].semantic_status == "verified"
    assert result["report"].passed is True


def test_failed_payment_filter_is_mismatch() -> None:
    result = _revenue_binding(
        "SELECT SUM(total_amount) AS revenue FROM orders WHERE pay_status = 'failed'"
    )
    assert result["binding"]["semantic_status"] == "mismatch"
    assert result["report"].semantic_status == "mismatch"
    assert result["report"].passed is False


def test_missing_payment_filter_is_mismatch() -> None:
    result = _revenue_binding(
        "SELECT SUM(total_amount) AS revenue FROM orders"
    )
    assert result["binding"]["semantic_status"] == "mismatch"
    assert result["report"].passed is False


def test_pay_status_only_in_select_is_mismatch() -> None:
    result = _revenue_binding(
        "SELECT pay_status, SUM(total_amount) AS revenue FROM orders GROUP BY pay_status"
    )
    assert result["binding"]["semantic_status"] == "mismatch"
    assert result["report"].passed is False


def test_pay_status_only_in_group_by_is_mismatch() -> None:
    result = _revenue_binding(
        "SELECT SUM(total_amount) AS revenue FROM orders GROUP BY pay_status"
    )
    assert result["binding"]["semantic_status"] == "mismatch"
    assert result["report"].passed is False


def test_not_equal_success_filter_is_mismatch() -> None:
    result = _revenue_binding(
        "SELECT SUM(total_amount) AS revenue FROM orders WHERE pay_status != 'success'"
    )
    assert result["binding"]["semantic_status"] == "mismatch"
    assert result["report"].passed is False


def test_success_or_always_true_is_unknown_not_verified() -> None:
    result = _revenue_binding(
        "SELECT SUM(total_amount) AS revenue FROM orders "
        "WHERE pay_status = 'success' OR 1 = 1"
    )
    assert result["binding"]["semantic_status"] == "unknown"
    assert result["report"].semantic_status != "verified"


@pytest.mark.parametrize(
    "condition",
    [
        "NOT pay_status = 'failed'",
        "pay_status IN ('success')",
        "pay_status = 'success' OR pay_status = 'failed'",
    ],
)
def test_complex_payment_conditions_are_unknown(condition: str) -> None:
    result = _revenue_binding(
        f"SELECT SUM(total_amount) AS revenue FROM orders WHERE {condition}"
    )
    assert result["binding"]["semantic_status"] == "unknown"
    assert result["report"].semantic_status != "verified"


def test_contradictory_payment_conditions_are_mismatch() -> None:
    result = _revenue_binding(
        "SELECT SUM(total_amount) AS revenue FROM orders "
        "WHERE pay_status = 'success' AND pay_status = 'failed'"
    )
    assert result["binding"]["semantic_status"] == "mismatch"
    assert result["report"].passed is False


def test_payment_filters_are_applied_per_contributing_table() -> None:
    """订单金额 + 支付流水金额同时参与营收时，两张表都要有成功过滤。"""
    complete = _revenue_binding(
        "SELECT SUM(o.total_amount) + SUM(p.pay_amount) AS revenue "
        "FROM orders o JOIN payments p ON p.order_id = o.order_id "
        "WHERE o.pay_status = 'success' AND p.pay_status = 'success'"
    )
    assert complete["binding"]["semantic_status"] == "verified"

    incomplete = _revenue_binding(
        "SELECT SUM(o.total_amount) + SUM(p.pay_amount) AS revenue "
        "FROM orders o JOIN payments p ON p.order_id = o.order_id "
        "WHERE o.pay_status = 'success'"
    )
    assert incomplete["binding"]["semantic_status"] == "unknown"
    assert incomplete["report"].semantic_status != "verified"


def test_join_on_payment_field_does_not_count_as_where_filter() -> None:
    result = _revenue_binding(
        "SELECT SUM(o.total_amount) AS revenue FROM orders o "
        "JOIN payments p ON p.order_id = o.order_id AND p.pay_status = 'success'"
    )
    assert result["binding"]["semantic_status"] == "unknown"
    assert result["report"].semantic_status != "verified"


def test_payment_filter_inside_cte_or_subquery_is_unknown() -> None:
    cte = _revenue_binding(
        "WITH paid AS (SELECT * FROM orders WHERE pay_status = 'success') "
        "SELECT SUM(total_amount) AS revenue FROM paid"
    )
    assert cte["binding"]["semantic_status"] == "unknown"
    assert cte["report"].semantic_status != "verified"

    subquery = _revenue_binding(
        "SELECT SUM(total_amount) AS revenue FROM "
        "(SELECT * FROM orders WHERE pay_status = 'success') t"
    )
    assert subquery["binding"]["semantic_status"] == "unknown"
    assert subquery["report"].semantic_status != "verified"


def test_non_payment_metric_is_not_forced_to_have_payment_filter() -> None:
    report = validate_sql(
        "SELECT SUM(gmv) AS gmv FROM daily_metrics", metric_key="gmv"
    )
    assert report.metric_binding["field_binding_status"] == "verified"
    assert report.metric_binding["semantic_status"] == "verified"
    assert report.passed is True


def test_payment_rule_does_not_apply_to_join_only_id_column() -> None:
    """JOIN 只读了 payments.order_id，没有读金额列，不应强制 payments 支付过滤。"""
    result = _revenue_binding(
        "SELECT SUM(o.total_amount) AS revenue FROM orders o "
        "JOIN payments p ON p.order_id = o.order_id "
        "WHERE o.pay_status = 'success'"
    )
    assert result["binding"]["semantic_status"] == "verified"


def test_arpu_requires_payment_success_filter() -> None:
    report = validate_sql(
        "SELECT SUM(total_amount) * 1.0 / COUNT(DISTINCT user_id) AS arpu FROM orders",
        metric_key="arpu",
    )
    assert report.metric_binding["semantic_status"] == "mismatch"
    assert report.passed is False

    ok = validate_sql(
        "SELECT SUM(total_amount) * 1.0 / COUNT(DISTINCT user_id) AS arpu "
        "FROM orders WHERE pay_status = 'success'",
        metric_key="arpu",
    )
    assert ok.metric_binding["semantic_status"] == "verified"
    assert ok.passed is True


def test_revenue_field_formula_semantic_statuses_stay_independent() -> None:
    report = validate_sql(
        "SELECT SUM(total_amount) AS revenue FROM orders", metric_key="revenue"
    )
    binding = report.metric_binding
    assert binding["field_binding_status"] == "verified"
    assert binding["formula_status"] == "not_applicable"
    assert binding["semantic_status"] == "mismatch"
    assert report.passed is False


def test_payment_ledger_revenue_without_filter_is_mismatch() -> None:
    """payments 本身也可能是失败流水，营收仍需 pay_status='success'。"""
    result = _revenue_binding(
        "SELECT SUM(pay_amount) AS revenue FROM payments"
    )
    assert result["binding"]["field_binding_status"] == "verified"
    assert result["binding"]["semantic_status"] == "mismatch"
    assert result["report"].passed is False


# ---- 自连接别名安全：同一张表的多个实例不能互相背书 ----

def test_self_join_filter_on_different_alias_is_unknown() -> None:
    """金额来自 o1，支付过滤来自 o2：不能因为都映射到 orders 就 verified。"""
    result = _revenue_binding(
        "SELECT SUM(o1.total_amount) AS revenue "
        "FROM orders o1 JOIN orders o2 ON o1.user_id = o2.user_id "
        "WHERE o2.pay_status = 'success'"
    )
    assert result["binding"]["field_binding_status"] == "verified"
    assert result["binding"]["semantic_status"] == "unknown"
    assert result["report"].semantic_status != "verified"


def test_single_table_alias_payment_filter_is_verified() -> None:
    result = _revenue_binding(
        "SELECT SUM(o.total_amount) AS revenue FROM orders o "
        "WHERE o.pay_status = 'success'"
    )
    assert result["binding"]["semantic_status"] == "verified"
    assert result["report"].passed is True


def test_normal_join_between_different_tables_is_verified() -> None:
    """payments 只用于关联、没有贡献 pay_amount，不应强制 payments 过滤。"""
    result = _revenue_binding(
        "SELECT SUM(o.total_amount) AS revenue FROM orders o "
        "JOIN payments p ON p.order_id = o.order_id "
        "WHERE o.pay_status = 'success'"
    )
    assert result["binding"]["semantic_status"] == "verified"
    assert result["report"].passed is True


def test_two_contributing_tables_keep_independent_payment_filters() -> None:
    complete = _revenue_binding(
        "SELECT SUM(o.total_amount) + SUM(p.pay_amount) AS revenue "
        "FROM orders o JOIN payments p ON p.order_id = o.order_id "
        "WHERE o.pay_status = 'success' AND p.pay_status = 'success'"
    )
    assert complete["binding"]["semantic_status"] == "verified"

    incomplete = _revenue_binding(
        "SELECT SUM(o.total_amount) + SUM(p.pay_amount) AS revenue "
        "FROM orders o JOIN payments p ON p.order_id = o.order_id "
        "WHERE o.pay_status = 'success'"
    )
    assert incomplete["binding"]["semantic_status"] == "unknown"
    assert incomplete["report"].semantic_status != "verified"
