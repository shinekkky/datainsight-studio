from __future__ import annotations

from fastapi.testclient import TestClient

from backend.agents.business_ops import BusinessOpsAgent
from backend.analysis import metrics_catalog, reports, tasks, telemetry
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
        for field in ("metric_type", "period", "version", "updated_at", "scenarios", "change_history"):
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
    assert o["data_quality"]["last_updated"]
    assert o["data_quality"]["status"] in ("normal", "delayed", "error")
    assert o["data_quality"]["coverage"]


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
    # 显著性由数据决定；完整分流样本下结论可能是 hold。
    assert isinstance(r["statistical_test"]["significant"], bool)
    assert r["confidence_interval"]["excludes_zero"] is r["statistical_test"]["significant"]
    assert r["srm"]["pass"] is True
    assert len(r["guardrails"]) == 2
    orders = next(g for g in r["guardrails"] if g["key"] == "orders_per_user")
    assert orders["level"] in {"good", "warning", "critical"}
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


def test_unified_task_links_analysis_history_and_report() -> None:
    """统一任务号必须是真的实体：分析 / 报告 / 历史共用同一个 task_id。"""
    with TestClient(app) as client:
        anomaly = client.get("/api/business/anomaly?metric=gmv").json()
        task_id = anomaly["task_id"]
        assert task_id.startswith("AN-")

        task = client.get(f"/api/tasks/{task_id}").json()
        assert task["kind"] == "anomaly"
        assert task["status"] == "success"
        assert task["history_id"]
        assert task["history"]["task_id"] == task_id

        report = client.post("/api/reports/generate?type=weekly&metric=gmv").json()
        report_id = report["id"]
        report_task_id = report["task_id"]
        assert report_task_id.startswith("AN-")
        assert report_task_id != task_id

        report_task = client.get(f"/api/tasks/{report_task_id}").json()
        assert report_task["kind"] == "report"
        assert report_task["report_id"] == report_id
        assert report_task["report"]["id"] == report_id
        assert report_task["history_id"]
        assert report_task["history"]["result"]["report_id"] == report_id

        by_kind = client.get("/api/tasks?kind=report").json()["tasks"]
        assert any(t["task_id"] == report_task_id for t in by_kind)

        hist = client.get("/api/analysis/history?limit=100").json()["history"]
        assert any(h["task_id"] == report_task_id for h in hist)


def test_task_lifecycle_and_status() -> None:
    task_id = tasks.start_task("funnel", "analysis", mode="business", metric="gmv")
    assert task_id.startswith("AN-")
    running = tasks.get_task(task_id)
    assert running["status"] == "running"
    tasks.finish_task(task_id, "failed", error="test failure", duration_ms=12.3)
    done = tasks.get_task(task_id)
    assert done["status"] == "failed"
    assert done["error"] == "test failure"
    assert done["duration_ms"] == 12.3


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
        consistency = client.get("/api/metrics/governance/consistency").json()
        assert consistency["passed"] is True
        assert consistency["count"] == 0

        report = client.post("/api/reports/generate?type=weekly&metric=gmv")
        assert report.status_code == 200
        body = report.json()
        assert body["meta"]["report_no"].startswith("RPT-")
        assert body["meta"]["task_id"].startswith("AN-")
        assert body["meta"]["data_updated_at"]
        assert body["meta"]["metric_version"] == "V1.0"
        assert "报告编号" in body["markdown"]
        assert "数据更新时间" in body["markdown"]
        rid = body["id"]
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
