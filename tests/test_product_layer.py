from __future__ import annotations

from fastapi.testclient import TestClient

from backend.agents.business_ops import BusinessOpsAgent
from backend.analysis import metrics_catalog, reports, telemetry
from backend.api.main import app
from backend.database.connection import init_db
from evaluation.product_cases import run_product_suite


def setup_module(module) -> None:
    init_db()


# ---- 指标口径知识库 ----

def test_metrics_catalog_complete_and_searchable() -> None:
    metrics = metrics_catalog.list_metrics()
    assert len(metrics) >= 12
    by_key = {m["key"]: m for m in metrics}
    for key in ("gmv", "ctr", "arpu", "ab_p_value", "task_completion_rate"):
        assert key in by_key
        for field in ("definition", "formula", "source", "owner", "caveats"):
            assert by_key[key][field]

    assert any(m["key"] == "gmv" for m in metrics_catalog.list_metrics("成交总额"))
    assert metrics_catalog.get_metric("gmv")["name"] == "GMV"
    assert metrics_catalog.get_metric("not-exist") is None


def test_metric_context_is_injected_for_gmv_question() -> None:
    ctx = metrics_catalog.build_metric_context("最近 GMV 为什么下降？")
    assert "【指标口径】" in ctx
    assert "GMV" in ctx
    assert "SUM(daily_metrics.gmv)" in ctx


# ---- 总览 / 漏斗 / 留存 / 多维 ----

def test_overview_has_kpis_and_trend() -> None:
    o = BusinessOpsAgent().overview()
    assert o["type"] == "overview"
    assert len(o["kpis"]) == 4
    assert len(o["trend"]) == 7
    for k in o["kpis"]:
        assert k["trend"]
        assert k["format"] in ("currency", "number", "percent")
    assert o["data_quality"]["source"] == "合成演示数据"


def test_funnel_monotonic_and_dimensions() -> None:
    f = BusinessOpsAgent().funnel()
    values = [s["value"] for s in f["stages"]]
    assert values == sorted(values, reverse=True)
    assert f["bottleneck"]["key"] in {s["key"] for s in f["stages"]}
    assert len(f["by_dimension"]) == 4
    for row in f["by_dimension"]:
        assert 0 <= row["ctr"] <= 1
        assert 0 <= row["order_cvr"] <= 1


def test_retention_activity_distribution_covers_users() -> None:
    r = BusinessOpsAgent().retention()
    assert r["total_users"] == 120
    assert r["cohorts"]
    assert abs(sum(x["users"] for x in r["activity_distribution"]) - r["total_users"]) <= 0
    assert abs(sum(x["share"] for x in r["activity_distribution"]) - 1.0) < 1e-6


def test_dimension_analysis_share_sums_to_one() -> None:
    d = BusinessOpsAgent().dimension_analysis("gmv", "city")
    assert abs(sum(r["share"] for r in d["rows"]) - 1.0) < 1e-6
    assert abs(sum(r["change"] for r in d["rows"]) - d["total_change"]) < 1e-6


# ---- 实验评估 ----

def test_experiment_has_guardrails_ci_srm_and_decision() -> None:
    r = BusinessOpsAgent().analyze_experiment()
    assert r["statistical_test"]["significant"] is True
    assert r["confidence_interval"]["excludes_zero"] is True
    assert r["srm"]["pass"] is True
    assert len(r["guardrails"]) == 2
    orders = next(g for g in r["guardrails"] if g["key"] == "orders_per_user")
    assert abs(orders["relative"]) < 1e-9
    assert r["decision"]["status"] in {"ship", "canary", "hold", "stop", "blocked"}
    assert "决策建议" in r["answer"]


# ---- 智能报告 ----

def test_report_generation_persistence_and_markdown() -> None:
    reports.clear_reports()
    r = reports.generate_report("weekly", "gmv")
    assert r["id"] > 0
    ids = {s["id"] for s in r["sections"]}
    for required in reports.REQUIRED_SECTIONS:
        assert required in ids
    assert "贡献" in r["markdown"]
    assert "合成演示数据" in r["markdown"]
    assert "## 8. 行动建议" in r["markdown"]

    listed = reports.list_reports()
    assert any(x["id"] == r["id"] for x in listed)
    got = reports.get_report(r["id"])
    assert got["title"] == r["title"]
    assert got["sections"]
    assert reports.delete_report(r["id"]) is True
    assert reports.get_report(r["id"]) is None


def test_report_types_have_expected_sections() -> None:
    exp = reports.generate_report("experiment", "gmv", save=False)
    exp_ids = {s["id"] for s in exp["sections"]}
    assert "experiment" in exp_ids
    assert "anomaly" not in exp_ids

    adhoc = reports.generate_report("adhoc", "gmv", save=False)
    adhoc_ids = {s["id"] for s in adhoc["sections"]}
    assert "anomaly" in adhoc_ids
    assert "retention" not in adhoc_ids


# ---- 产品埋点 ----

def test_telemetry_event_feedback_and_metrics() -> None:
    telemetry.record_event(
        {"event": "task_started", "module": "ask", "session_id": "test"}
    )
    telemetry.record_event(
        {"event": "task_completed", "module": "ask", "session_id": "test", "duration_ms": 120}
    )
    telemetry.record_event(
        {"event": "report_generated", "module": "reports", "status": "success"}
    )
    telemetry.record_event(
        {"event": "sql_executed", "module": "ask", "status": "success", "duration_ms": 12}
    )
    fid = telemetry.record_feedback(
        {"target_type": "answer", "rating": 5, "helpful": True, "session_id": "test"}
    )
    assert fid > 0

    m = telemetry.product_metrics(days=30)
    assert 0 <= m["task_completion_rate"] <= 1
    assert m["tasks"]["denominator"] >= m["tasks"]["completed"]
    assert 0 <= m["sql_execution_success_rate"] <= 1
    assert m["sql_executions"]["attempts"] >= 1
    assert m["feedback_count"] >= 1
    assert 1 <= m["csat"] <= 5
    assert m["report_attempts"] >= 1


def test_telemetry_rejects_invalid_feedback() -> None:
    import pytest

    with pytest.raises(ValueError):
        telemetry.record_feedback({"target_type": "answer", "rating": 9})


# ---- 分析一致性评测 ----

def test_product_suite_passes_all_checks() -> None:
    suite = run_product_suite()
    assert suite["num_cases"] == 10
    assert suite["passed"] == 10, [c for c in suite["cases"] if not c["passed"]]


# ---- API 契约 ----

def test_new_api_endpoints() -> None:
    with TestClient(app) as client:
        assert client.get("/api/business/overview").status_code == 200
        assert client.get("/api/business/funnel?days=7&dimension=city").status_code == 200
        assert client.get("/api/business/retention").status_code == 200
        assert client.get("/api/business/dimension?metric=gmv&dimension=city").status_code == 200

        metrics = client.get("/api/metrics").json()
        assert metrics["metrics"]
        assert client.get("/api/metrics/gmv").status_code == 200
        assert client.get("/api/metrics/not-exist").status_code == 404

        report = client.post("/api/reports/generate?type=weekly&metric=gmv")
        assert report.status_code == 200
        rid = report.json()["id"]
        assert client.get(f"/api/reports/{rid}").status_code == 200
        assert client.get(f"/api/reports/{rid}/markdown").status_code == 200
        assert client.delete(f"/api/reports/{rid}").status_code == 200

        ev = client.post("/api/product/events", json={"event": "task_completed", "module": "ask"})
        assert ev.status_code == 201
        fb = client.post("/api/product/feedback", json={"target_type": "answer", "rating": 4})
        assert fb.status_code == 201
        assert client.get("/api/product/metrics").status_code == 200

        product_eval = client.post("/api/eval/run?mode=product")
        assert product_eval.status_code == 200
        assert product_eval.json()["mode"] == "product"
