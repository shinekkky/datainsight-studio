from __future__ import annotations

import pytest

from backend.agents.business_ops import BusinessOpsAgent
from backend.database.connection import init_db


def setup_module(module) -> None:
    init_db()


def test_anomaly_structure_and_contribution_consistency() -> None:
    agent = BusinessOpsAgent()
    r = agent.diagnose_anomaly("gmv", current_days=3, baseline_days=3)

    assert r["type"] == "anomaly_diagnosis"
    assert r["metric_label"] == "GMV"
    assert r["current_period"]["days"] == 3
    assert r["baseline_period"]["days"] == 3

    total_change = r["change"]["absolute"]
    # 贡献度拆解的核心性质：各维度贡献额之和 == 总变化额
    for key in ("city_contributions", "category_contributions", "cross_contributions"):
        dim_sum = sum(c["change"] for c in r[key])
        assert abs(dim_sum - total_change) < 1e-6, f"{key} 贡献度之和应等于总变化"

    assert 0 < len(r["top_drivers"]) <= 6
    assert r["evidence"]
    assert r["answer"]


def test_anomaly_other_metrics() -> None:
    agent = BusinessOpsAgent()
    for metric in ("orders", "clicks", "impressions"):
        r = agent.diagnose_anomaly(metric)
        assert r["metric"] == metric
        assert r["metric_label"]


def test_anomaly_invalid_metric_rejected() -> None:
    with pytest.raises(ValueError):
        BusinessOpsAgent().diagnose_anomaly("hack; DROP TABLE")


def test_cross_contributions_have_city_and_category() -> None:
    r = BusinessOpsAgent().diagnose_anomaly("gmv")
    assert r["cross_contributions"], "应有 16 个城市×品类维度"
    first = r["cross_contributions"][0]
    assert "city" in first and "category" in first


# ---- 用户 / 商家分层 ----

def test_user_segmentation_tiers_cover_all() -> None:
    r = BusinessOpsAgent().segment_users()
    assert r["type"] == "user_segmentation"
    assert r["total_users"] == 120
    assert len(r["segments"]) == 3
    # 三档用户数之和 == 总用户，GMV 占比之和 ≈ 1
    assert sum(s["user_count"] for s in r["segments"]) == r["total_users"]
    assert abs(sum(s["gmv_share"] for s in r["segments"]) - 1.0) < 1e-6
    assert "高价值" in r["answer"]


def test_shop_segmentation_pareto() -> None:
    r = BusinessOpsAgent().segment_shops()
    assert r["type"] == "shop_segmentation"
    assert r["total_shops"] == 24
    assert 0 < r["pareto"]["top_20pct_shop_share"] <= 1
    assert r["top_shops"]


# ---- A/B 实验分析 ----

def test_experiment_uses_full_assignment_sample() -> None:
    r = BusinessOpsAgent().analyze_experiment()
    assert r["type"] == "ab_experiment"
    # 必须基于完整随机分流样本，未下单用户留在分母中。
    assert r["assignment_source"] == "experiment_assignments"
    assert r["sample"]["total_users"] == 600
    assert r["sample"]["no_order_users"] > 0
    assert r["control"]["user_count"] + r["treatment"]["user_count"] == 600
    assert r["treatment"]["avg_gmv"] > r["control"]["avg_gmv"]
    assert r["lift"]["relative"] > 0
    assert 0 <= r["statistical_test"]["p_value"] <= 1
    assert r["srm"]["pass"] is True
    # 显著性必须由 p 值决定，不能预设「应显著」。
    if not r["statistical_test"]["significant"]:
        assert r["decision"]["status"] == "hold"
    assert "决策建议" in r["answer"]

