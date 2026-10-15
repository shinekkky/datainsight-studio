from __future__ import annotations

from backend.analysis import history
from backend.database.connection import init_db
from backend.evaluation import report


def setup_module(module) -> None:
    init_db()


# ---- 分析历史 ----

def test_history_record_list_get_clear() -> None:
    history.clear_history()
    hid = history.record_history(
        {"kind": "sql_query", "mode": "v1", "question": "q", "answer": "a", "sql": "SELECT 1"}
    )
    assert hid > 0

    items = history.list_history()
    assert any(i["id"] == hid for i in items)

    item = history.get_history(hid)
    assert item["question"] == "q"
    assert item["answer"] == "a"
    assert item["mode"] == "v1"

    history.clear_history()
    assert history.list_history() == []


def test_history_result_json_roundtrip() -> None:
    history.clear_history()
    hid = history.record_history({"kind": "anomaly", "result": {"change": {"absolute": 100.0}}})
    item = history.get_history(hid)
    assert item["result"] == {"change": {"absolute": 100.0}}
    history.clear_history()


# ---- 评测工作台 ----

def test_eval_report_record_and_get() -> None:
    run = {
        "mode": "v1",
        "model": None,
        "num_cases": 2,
        "passed": 1,
        "cases": [
            {"case_id": "a", "passed": True, "failures": [], "latency_ms": 1.0},
            {"case_id": "b", "passed": False, "failures": ["结果集比对未通过"], "latency_ms": 2.0},
        ],
        "total_latency_ms": 3.0,
        "input_tokens": 0,
        "output_tokens": 0,
        "cache_read_tokens": 0,
    }
    rid = report.record_run(run)
    got = report.get_run(rid)
    assert got["num_cases"] == 2
    assert got["passed"] == 1
    assert got["accuracy"] == 0.5
    assert len(got["cases"]) == 2
    assert got["cases"][1]["passed"] is False


def test_eval_report_cost_and_compare() -> None:
    report.record_run(
        {
            "mode": "llm",
            "model": "test-model",
            "num_cases": 1,
            "passed": 1,
            "cases": [{"case_id": "x", "passed": True, "failures": [], "latency_ms": 1.0}],
            "input_tokens": 1_000_000,
            "output_tokens": 500_000,
            "cache_read_tokens": 0,
        }
    )
    cmp = report.compare_runs()
    modes = {g["mode"] for g in cmp["comparison"]}
    assert "llm" in modes
    llm_group = next(g for g in cmp["comparison"] if g["mode"] == "llm")
    # 成本 = 1M*3 + 0.5M*15 = 3 + 7.5 = 10.5 美元
    assert llm_group["total_cost_usd"] > 0
