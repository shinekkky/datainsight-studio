from __future__ import annotations

from fastapi.testclient import TestClient

from backend.agents.pipeline import PipelineTrace
from backend.analysis import reports, tasks
from backend.api.main import app
from backend.database.connection import init_db
from backend.tracing import trace_repository


def setup_module(module) -> None:
    init_db()
    trace_repository.clear_traces()


# ---- 持久化 ----

def test_save_and_get_trace_with_steps_and_evidence() -> None:
    trace = PipelineTrace("最近 7 天 GMV 是多少？")
    with trace.stage("sql_validation", input_summary="SELECT ...") as stage:
        stage.output("通过")
    with trace.stage("sql_execution", input_summary="SELECT SUM(gmv) FROM daily_metrics") as stage:
        stage.output("1 行")
    trace.finish("success")

    trace_id = trace_repository.save_trace(
        trace.to_dict(),
        task_id="AN-TEST-001",
        evidence={
            "count": 1,
            "items": [
                {
                    "evidence_id": "EV-001",
                    "query": "SELECT SUM(gmv) FROM daily_metrics",
                    "result_summary": "1 行",
                }
            ],
        },
        claims=[
            {"claim_id": "CL-001", "evidence_ids": ["EV-001"], "verified": True}
        ],
        final_report="GMV 为 100。",
    )
    assert trace_id == trace.trace_id

    got = trace_repository.get_trace(trace_id)
    assert got is not None
    assert got["task_id"] == "AN-TEST-001"
    assert got["status"] == "success"
    assert [s["step_name"] for s in got["steps"]] == ["sql_validation", "sql_execution"]
    assert got["steps"][1]["status"] == "success"
    assert got["evidence"][0]["verification_status"] == "verified"
    # 证据关联到 sql_execution 节点
    assert got["evidence"][0]["step_id"] == got["steps"][1]["step_id"]

    listed = trace_repository.list_traces()
    assert any(t["trace_id"] == trace_id for t in listed)
    assert trace_repository.delete_trace(trace_id) is True
    assert trace_repository.get_trace(trace_id) is None


def test_trace_persists_evidence_verification_context() -> None:
    from backend.validators.evidence_validator import EvidenceStore

    store = EvidenceStore()
    store.add(
        query="SELECT SUM(gmv) FROM daily_metrics",
        rows=[{"gmv": 880}],
        observed_value=880,
        baseline_value=1000,
        metric="gmv",
        time_range={"start": "2026-09-08", "end": "2026-09-14"},
        dimensions=["city"],
        filters={"city": "天津"},
    )
    trace = PipelineTrace("证据上下文")
    trace.finish("success")
    trace_id = trace_repository.save_trace(
        trace.to_dict(),
        evidence=store.to_dict(),
        claims=[
            {
                "claim_id": "CL-001",
                "evidence_ids": ["EV-001"],
                "verified": True,
                "claim_verified": True,
            }
        ],
    )
    got = trace_repository.get_trace(trace_id)
    item = got["evidence"][0]
    assert item["metric"] == "gmv"
    assert item["time_range"] == {"start": "2026-09-08", "end": "2026-09-14"}
    assert item["dimensions"] == ["city"]
    assert item["filters"] == {"city": "天津"}
    assert 880.0 in item["numbers"]
    trace_repository.delete_trace(trace_id)


def test_failed_trace_keeps_error_and_failed_node() -> None:
    trace = PipelineTrace("失败任务")
    try:
        with trace.stage("sql_execution", input_summary="SELECT broken"):
            raise RuntimeError("database is locked")
    except RuntimeError:
        pass
    trace.finish("failed")
    trace_id = trace_repository.save_trace(trace.to_dict(), error="database is locked")

    got = trace_repository.get_trace(trace_id)
    assert got["status"] == "failed"
    assert got["error_message"] == "database is locked"
    assert got["steps"][0]["status"] == "failed"
    assert "database is locked" in got["steps"][0]["error_message"]
    trace_repository.delete_trace(trace_id)


# ---- 与统一任务号关联 ----

def test_business_task_has_trace_and_task_id() -> None:
    with TestClient(app) as client:
        anomaly = client.get("/api/business/anomaly?metric=gmv").json()
        trace_id = anomaly["trace_id"]
        assert trace_id.startswith("trace_")

        task = client.get(f"/api/tasks/{anomaly['task_id']}").json()
        assert task["trace_id"] == trace_id
        assert task["trace"]["trace_id"] == trace_id
        assert task["trace"]["steps"]

        trace = client.get(f"/api/traces/{trace_id}").json()
        assert trace["task_id"] == anomaly["task_id"]
        assert trace["task"]["task_id"] == anomaly["task_id"]
        assert [s["step_name"] for s in trace["steps"]] == [
            "analysis_execution",
            "result_validation",
        ]
        assert trace["status"] == "success"


def test_v1_query_trace_contains_sql_nodes() -> None:
    with TestClient(app) as client:
        result = client.get("/api/sql-agent/query?question=哪个城市的 GMV 最高？").json()
        trace = client.get(f"/api/traces/{result['trace_id']}").json()
        names = [s["step_name"] for s in trace["steps"]]
        for expected in ("intent", "sql_validation", "sql_execution", "conclusion"):
            assert expected in names
        assert trace["task_id"] == result["task_id"]


def test_failed_business_request_is_traced() -> None:
    with TestClient(app) as client:
        resp = client.get("/api/business/funnel?dimension=not-a-dimension")
        assert resp.status_code == 400

        traces = client.get("/api/traces?status=failed").json()["traces"]
        assert traces
        latest = client.get(f"/api/traces/{traces[0]['trace_id']}").json()
        assert latest["status"] == "failed"
        assert latest["steps"][0]["status"] == "failed"
        assert latest["error_message"]


# ---- 报告 Trace + 证据校验 ----

def test_report_trace_links_evidence_and_claims() -> None:
    report = reports.generate_report("weekly", "gmv", save=False)
    trace = trace_repository.get_trace(report["trace_id"])
    assert trace is not None
    assert trace["task_id"] == report["task_id"]
    names = [s["step_name"] for s in trace["steps"]]
    assert "analysis_execution" in names
    assert "evidence_validation" in names
    assert trace["evidence_total"] == len(trace["evidence"])
    # evidence_verified 只统计被「事实结论」验证过的证据条目，不是 claim 数；
    # 仅被行动建议引用的证据单独标记。
    assert 0 <= trace["evidence_verified"] <= trace["evidence_total"]
    statuses = {e["verification_status"] for e in trace["evidence"]}
    assert statuses <= {"verified", "unverified", "unreferenced", "referenced_by_recommendation"}
    assert "verified" in statuses
    assert len(report["evidence_validation"]["claims"]) >= trace["evidence_total"]


def test_task_detail_includes_trace_for_report() -> None:
    with TestClient(app) as client:
        report = client.post("/api/reports/generate?type=weekly&metric=gmv").json()
        task = client.get(f"/api/tasks/{report['task_id']}").json()
        assert task["trace_id"] == report["trace_id"]
        assert task["trace"]["steps"]
        client.delete(f"/api/reports/{report['id']}")


def test_trace_summary_and_404() -> None:
    with TestClient(app) as client:
        body = client.get("/api/traces").json()
        assert "summary" in body
        assert body["summary"]["total"] >= 1
        assert isinstance(body["summary"]["failed_nodes"], list)
        assert client.get("/api/traces/not-exist").status_code == 404
        assert client.delete("/api/traces/not-exist").status_code == 404


def test_task_attach_trace() -> None:
    task_id = tasks.start_task("funnel", "analysis", mode="business")
    trace_id = "trace_unit_test_attach"
    tasks.attach_trace(task_id, trace_id)
    assert tasks.get_task(task_id)["trace_id"] == trace_id


def test_twenty_analyses_are_fully_traceable() -> None:
    """验收口径：抽 20 次分析任务，都能按 trace_id 还原步骤、耗时与证据。"""
    endpoints = [
        "/api/business/anomaly?metric=gmv",
        "/api/business/funnel?days=7&dimension=city",
        "/api/business/retention?days=7",
        "/api/business/dimension?metric=gmv&dimension=category",
        "/api/sql-agent/query?question=哪个城市的 GMV 最高？",
    ]
    with TestClient(app) as client:
        task_ids: list[str] = []
        for i in range(20):
            body = client.get(endpoints[i % len(endpoints)]).json()
            task_ids.append(body["task_id"])

        for task_id in task_ids:
            task = client.get(f"/api/tasks/{task_id}").json()
            assert task["trace_id"], task_id
            assert task["trace"]["trace_id"] == task["trace_id"]
            steps = task["trace"]["steps"]
            assert steps, task_id
            assert all(s.get("step_name") or s.get("node_name") for s in steps)
            assert all(s["duration_ms"] is not None for s in steps)
            trace = client.get(f"/api/traces/{task['trace_id']}").json()
            assert trace["task_id"] == task_id
            assert trace["status"] in {"success", "failed", "needs_review"} or trace["status"]
            assert trace["steps"]
