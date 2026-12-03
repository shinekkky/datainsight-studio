from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.agents.pipeline import PipelineTrace
from backend.analysis import history, reports, tasks, telemetry
from backend.api import main as api_main
from backend.api.main import app
from backend.database import connection as connection_module
from backend.database.connection import get_connection, init_db
from backend.tracing import trace_repository


def setup_module(module) -> None:
    init_db()


# ---- Task 生命周期 ----

def test_task_status_transitions_are_guarded() -> None:
    task_id = tasks.start_task("funnel", "analysis", mode="business")
    assert tasks.get_task(task_id)["status"] == "running"
    assert tasks.finish_task(task_id, "success") is True
    # 重复 finish 不得覆盖终态
    assert tasks.finish_task(task_id, "failed", error="late failure") is False
    done = tasks.get_task(task_id)
    assert done["status"] == "success"
    assert done["error"] is None

    assert tasks.finish_task("AN-NOT-EXIST", "success") is False

    other = tasks.start_task("funnel", "analysis")
    with pytest.raises(ValueError):
        tasks.finish_task(other, "not-a-status")


def test_stale_running_tasks_are_reaped() -> None:
    task_id = tasks.start_task("anomaly", "analysis")
    conn = get_connection()
    try:
        conn.execute(
            "UPDATE analysis_tasks SET created_at = '2020-01-01T00:00:00' WHERE task_id = ?",
            (task_id,),
        )
        conn.commit()
    finally:
        conn.close()
    assert tasks.reap_stale_tasks(30) >= 1
    assert tasks.get_task(task_id)["status"] == "timeout"


# ---- History ----

def test_history_distinguishes_empty_result_from_missing_result() -> None:
    history.clear_history()
    empty_dict = history.record_history({"kind": "x", "result": {}})
    empty_list = history.record_history({"kind": "x", "result": []})
    missing = history.record_history({"kind": "x"})

    assert history.get_history(empty_dict)["result"] == {}
    assert history.get_history(empty_list)["result"] == []
    assert history.get_history(missing)["result"] is None
    history.clear_history()


def test_history_limits_oversized_result() -> None:
    history.clear_history()
    hidden = history.record_history(
        {"kind": "x", "result": {"items": "x" * 200_000, "task_id": "AN-1"}}
    )
    item = history.get_history(hidden)
    assert item["result"]["truncated"] is True
    assert item["result"]["original_chars"] > 100_000
    assert item["result"]["task_id"] == "AN-1"
    assert len(item["result"]["preview"]) <= 2_000
    history.clear_history()


# ---- Telemetry：无样本 ≠ 0% ----

def test_product_metrics_returns_null_without_samples(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(connection_module, "DB_PATH", tmp_path / "empty.db")
    metrics = telemetry.product_metrics(days=30)
    assert metrics["has_data"] is False
    assert metrics["task_completion_rate"] is None
    assert metrics["sql_execution_success_rate"] is None
    assert metrics["report_success_rate"] is None
    assert metrics["csat"] is None
    assert metrics["tokens"]["has_data"] is False


def test_product_metrics_separates_stages_and_reads_tokens(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setattr(connection_module, "DB_PATH", tmp_path / "telemetry.db")
    telemetry.record_event({"event": "task_started", "module": "ask"})
    telemetry.record_event({"event": "task_completed", "module": "ask", "duration_ms": 100})
    telemetry.record_event({"event": "sql_generated", "module": "ask"})
    telemetry.record_event(
        {"event": "sql_validation_passed", "module": "ask", "status": "success"}
    )
    telemetry.record_event(
        {"event": "sql_validation_failed", "module": "ask", "status": "failed"}
    )
    telemetry.record_event(
        {"event": "sql_executed", "module": "ask", "status": "failed"}
    )
    telemetry.record_event({"event": "result_validation_failed", "module": "ask"})

    trace = PipelineTrace("token test")
    trace.finish("success")
    trace_repository.save_trace(
        trace.to_dict(),
        task_id="AN-TELEMETRY",
        usage={"input_tokens": 10, "output_tokens": 5},
    )

    metrics = telemetry.product_metrics(days=30)
    assert metrics["tasks"]["started"] == 1
    assert metrics["tasks"]["completed"] == 1
    assert metrics["task_completion_rate"] == 1.0
    assert metrics["request_total"] == 1
    assert metrics["data_completeness"] == 1.0
    assert metrics["sample_size"]["events"] >= 6
    assert metrics["sql_generated"] == 1
    assert metrics["sql_validation"]["passed"] == 1
    assert metrics["sql_validation"]["failed"] == 1
    assert metrics["sql_validation"]["passed_rate"] == 0.5
    assert metrics["sql_executions"]["failed"] == 1
    assert metrics["sql_execution_success_rate"] == 0.0
    assert metrics["result_validation_failed"] == 1
    assert metrics["tokens"]["has_data"] is True
    assert metrics["tokens"]["total_tokens"] == 15


# ---- Trace 持久化失败必须可观测 ----

def test_trace_persist_failure_is_observable(monkeypatch) -> None:
    def _boom(*args, **kwargs):
        raise RuntimeError("disk full")

    monkeypatch.setattr(trace_repository, "save_trace", _boom)
    trace = PipelineTrace("trace failure")
    trace.finish("success")
    result = {"trace": trace.to_dict(), "reliability": {}}
    api_main._persist_trace(result, "AN-TRACE-FAIL", "funnel", "analysis")
    assert result["trace_persisted"] is False
    assert "disk full" in result["trace_persist_error"]


def test_report_trace_failure_is_observable(monkeypatch) -> None:
    def _boom(*args, **kwargs):
        raise RuntimeError("trace store unavailable")

    monkeypatch.setattr(trace_repository, "save_trace", _boom)
    result = reports.generate_report("weekly", "gmv", save=False)
    assert result["trace_persisted"] is False
    assert "trace store unavailable" in result["trace_persist_error"]


# ---- 报告生成状态与空数据 ----

def test_report_rejects_unknown_task_id() -> None:
    with pytest.raises(ValueError):
        reports.generate_report("weekly", "gmv", save=False, task_id="AN-NOT-EXIST")


def test_report_missing_statistics_is_not_rendered_as_zero(monkeypatch) -> None:
    from backend.agents.business_ops import BusinessOpsAgent

    original = BusinessOpsAgent.analyze_experiment

    def _fake(self):
        result = original(self)
        result["statistical_test"]["p_value"] = None
        return result

    monkeypatch.setattr(BusinessOpsAgent, "analyze_experiment", _fake)
    report = reports.generate_report("experiment", "gmv", save=False)
    assert "p=缺失" in report["markdown"]
    assert "p=0.0000" not in report["markdown"]


def test_report_fails_cleanly_when_data_is_empty(monkeypatch) -> None:
    from backend.agents.business_ops import BusinessOpsAgent

    monkeypatch.setattr(
        BusinessOpsAgent,
        "overview",
        lambda self, *args, **kwargs: {"kpis": [], "data_range": {}},
    )
    with pytest.raises(ValueError):
        reports.generate_report("weekly", "gmv", save=False)


# ---- API 自动埋点 ----

def test_api_records_task_and_sql_events() -> None:
    before = telemetry.product_metrics(days=30)
    with TestClient(app) as client:
        client.get("/api/business/funnel")
        client.get("/api/sql-agent/query?question=哪个城市的 GMV 最高？")
    after = telemetry.product_metrics(days=30)
    assert after["tasks"]["started"] >= before["tasks"]["started"] + 2
    assert after["tasks"]["completed"] >= before["tasks"]["completed"] + 2
    assert after["sql_generated"] >= before["sql_generated"] + 1
    assert after["sql_validation"]["checked"] >= before["sql_validation"]["checked"] + 1
    assert after["sql_executions"]["attempts"] >= before["sql_executions"]["attempts"] + 1


def test_api_records_report_and_feedback_events() -> None:
    before = telemetry.product_metrics(days=30)
    with TestClient(app) as client:
        report = client.post("/api/reports/generate?type=weekly&metric=gmv").json()
        client.delete(f"/api/reports/{report['id']}")
        fb = client.post("/api/product/feedback", json={"target_type": "answer", "rating": 5})
        assert fb.status_code == 201
    after = telemetry.product_metrics(days=30)
    assert after["report_attempts"] >= before["report_attempts"] + 1
    assert after["report_success"] >= before["report_success"] + 1
    assert after["feedback_count"] >= before["feedback_count"] + 1

    conn = get_connection()
    try:
        n = conn.execute(
            "SELECT COUNT(*) FROM product_events WHERE event = 'feedback_submitted'"
        ).fetchone()[0]
    finally:
        conn.close()
    assert n >= 1
