from __future__ import annotations

from collections import Counter

from fastapi.testclient import TestClient

from backend.api.main import app
from backend.database.connection import init_db
from backend.tools.sql_executor import run_query
from evaluation.benchmark import load_benchmark, run_oracle_suite, run_v1_suite
from evaluation.experiment_runner import run_guardrail_ab, run_optimization_experiment


def setup_module(module) -> None:
    init_db()


# ---- Benchmark 结构 ----

def test_benchmark_has_60_cases_in_six_categories() -> None:
    data = load_benchmark()
    assert len(data["cases"]) == 60
    counts = Counter(c["category"] for c in data["cases"])
    assert len(counts) == 6
    assert all(v == 10 for v in counts.values())
    assert len({c["id"] for c in data["cases"]}) == 60
    for case in data["cases"]:
        assert case["question"]
        assert case["expected_sql"].strip().lower().startswith(("select", "with"))
        assert case["category"] in counts


def test_every_expected_sql_executes_and_returns_rows() -> None:
    for case in load_benchmark()["cases"]:
        rows = run_query(case["expected_sql"]).rows
        assert rows, f"{case['id']} 期望 SQL 返回空结果"


# ---- 三类评测 ----

def test_oracle_suite_accepts_all_valid_analyses() -> None:
    suite = run_oracle_suite()
    assert suite["num_cases"] == 60
    assert suite["passed"] == 60, [c for c in suite["cases"] if not c["passed"]]
    assert suite["dimensions"]["sql_correctness"] == 1.0
    assert suite["dimensions"]["factual_accuracy"] == 1.0
    assert suite["dimensions"]["traceability"] == 1.0
    # 离线无法判断需求理解，必须标为未知而不是伪装通过
    assert any(c["checks"]["requirement_understanding"] is None for c in suite["cases"])


def test_v1_suite_reports_capability_boundary_honestly() -> None:
    suite = run_v1_suite()
    assert suite["num_cases"] == 60
    assert 0 <= suite["passed"] <= 5, "规则模式只覆盖少数固定问法，不应虚报高分"
    assert "note" in suite
    statuses = Counter(c["status"] for c in suite["cases"])
    assert statuses["unsupported"] + statuses["needs_clarification"] > 40


def test_optimization_experiment_separates_cache_from_tokens() -> None:
    result = run_optimization_experiment(save=False)
    assert result["num_cases"] == 60
    assert result["baseline_tokens_est"] > 0
    assert result["saved_pct"] > 0.2, "只压缩相关表，应显著降低 prompt 长度"
    assert result["schema_cache"]["hit_rate"] == 1.0
    assert result["query_cache"]["hit_rate"] == 1.0
    # benchmark 里有少量重复 SQL（例如同一归因查询的不同问法），
    # 第一轮就会出现少量命中；未命中数必须单独记录，不能混进第二轮。
    assert result["query_cache"]["first_pass_misses"] > 50
    assert (
        result["query_cache"]["first_pass_hits"]
        + result["query_cache"]["first_pass_misses"]
        == 60
    )
    assert any("估算" in note for note in result["notes"])
    # 缓存命中不能被算成 token 节省：压缩节省只来自 prompt 字符数
    assert result["saved_tokens_est"] == (
        result["baseline_tokens_est"] - result["compressed_tokens_est"]
    )
    # 分阶段消融：V1 必须低于基线；聚合结果较小，V2 未触发裁剪；明细探针验证机制
    assert result["stages"]["v1_prompt_compression"] < result["stages"]["baseline"]
    assert result["stages"]["v2_context_trim"] <= result["stages"]["v1_prompt_compression"]
    assert result["context"]["probe"]["rows"] == 200
    assert result["context"]["probe"]["rows_sent"] <= 20
    assert result["context"]["probe"]["saved_pct"] > 0.5
    assert result["routing"]["rule_routed"] >= 1


def test_guardrail_ab_detects_faults_without_false_positives() -> None:
    result = run_guardrail_ab(save=False)
    assert result["enhanced"]["all_faults_detected"] is True
    for kind in ("semantic", "result", "claim", "security"):
        assert result["enhanced"][kind]["rate"] == 1.0, kind
    assert result["baseline"]["semantic"]["rate"] == 0.0
    assert result["baseline"]["claim"]["rate"] == 0.0
    assert result["false_positive"]["valid_cases"] == 60
    assert result["false_positive"]["rejected"] == 0


# ---- API ----

def test_benchmark_api_metadata_and_oracle_run() -> None:
    with TestClient(app) as client:
        meta = client.get("/api/benchmark").json()
        assert meta["num_cases"] == 60
        assert len(meta["categories"]) == 6
        assert len(meta["cases"]) == 60

        run = client.post("/api/benchmark/run?mode=oracle").json()
        assert run["passed"] == 60
        assert run["run_id"] > 0
        assert run["dimensions"]["sql_correctness"] == 1.0

        bad = client.post("/api/benchmark/run?mode=not-exist")
        assert bad.status_code == 400


def test_experiment_result_endpoint_rejects_unknown_name() -> None:
    with TestClient(app) as client:
        assert client.get("/api/experiments/results/not-exist").status_code == 404


# ---- 最终收尾：A/B 统计口径 ----

def test_compare_means_zero_baseline_relative_lift_is_undefined() -> None:
    from backend.experiments.metric_analysis import compare_means

    result = compare_means([0, 0, 0, 0], [1, 2, 3, 4])
    assert result.relative_lift is None
    assert result.to_dict()["relative_lift"] is None


def test_compare_rates_zero_baseline_relative_lift_is_undefined() -> None:
    from backend.experiments.metric_analysis import compare_rates

    result = compare_rates(0, 100, 10, 100)
    assert result.relative_lift is None
    assert result.to_dict()["relative_lift"] is None


def test_variant_summary_excludes_failed_cancelled_and_refunds() -> None:
    from backend.experiments.metric_analysis import variant_metric_summary

    orders = [
        {"variant": "control", "user_id": "u1", "pay_status": "success",
         "order_status": "completed", "total_amount": 100, "refund_amount": 20},
        {"variant": "control", "user_id": "u1", "pay_status": "success",
         "order_status": "cancelled", "total_amount": 50, "refund_amount": 0},
        {"variant": "control", "user_id": "u2", "pay_status": "failed",
         "order_status": "cancelled", "total_amount": 30, "refund_amount": 0},
        {"variant": "control", "user_id": "u2", "pay_status": "success",
         "order_status": "completed", "total_amount": 80, "refund_amount": 0},
    ]
    summary = variant_metric_summary(orders)
    control = summary["control"]
    # 退款后净额 80；取消/支付失败订单不计 GMV。
    assert control["avg_gmv"] == (80.0, 2)
    assert control["avg_orders"] == (1.0, 2)
    # 支付成功且未取消 2 单 / 全部 4 单
    assert control["paid_order_rate"] == (0.5, 4)


def test_variant_summary_srm_uses_configured_ratio() -> None:
    from backend.experiments.srm_check import check_srm

    balanced = check_srm({"control": 60, "treatment": 40}, {"control": 0.6, "treatment": 0.4})
    assert balanced.passed is True
    mismatched = check_srm({"control": 80, "treatment": 20}, {"control": 0.5, "treatment": 0.5})
    assert mismatched.passed is False


def test_duplicate_user_in_multiple_variants_is_rejected(monkeypatch) -> None:
    import backend.agents.business_ops as ops

    rows = [
        {"grp": "control", "user_id": "u1", "gmv": 100, "orders": 1}
        for _ in range(40)
    ]
    rows += [
        {"grp": "treatment", "user_id": f"t{i}", "gmv": 100, "orders": 1}
        for i in range(40)
    ]
    rows.append({"grp": "treatment", "user_id": "u1", "gmv": 100, "orders": 1})
    monkeypatch.setattr(ops, "_experiment_assignment_rows", lambda: (rows, "experiment_assignments"))
    result = ops.BusinessOpsAgent().analyze_experiment()
    assert result["status"] == "unsupported"
    assert "多个" in result["answer"] or "重复" in result["answer"]


def test_experiment_report_includes_non_order_users(monkeypatch) -> None:
    """报告的人均 GMV 分母必须是全部分流用户，而不是只算下单用户。"""
    import sqlite3

    from backend.experiments.experiment_report import build_report

    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(
        """
        CREATE TABLE experiments (
            experiment_id TEXT PRIMARY KEY, name TEXT, hypothesis TEXT, status TEXT,
            start_date TEXT, end_date TEXT, traffic_ratio REAL, primary_metric TEXT,
            guardrail_metrics TEXT, alpha REAL, power REAL, mde REAL,
            variants_json TEXT, owner TEXT, created_at TEXT
        );
        CREATE TABLE experiment_assignments (
            experiment_id TEXT, user_id TEXT, variant TEXT, assigned_at TEXT
        );
        CREATE TABLE orders (
            order_id TEXT, user_id TEXT, order_date TEXT, total_amount REAL,
            pay_status TEXT, order_status TEXT, refund_amount REAL,
            city TEXT, category TEXT
        );
        """
    )
    conn.execute(
        "INSERT INTO experiments VALUES ('e1','t','h','completed','2026-01-01','2026-01-07',"
        "1.0,'人均 GMV','[]',0.05,0.8,0.05,"
        "'[{\"name\":\"control\",\"weight\":0.5},{\"name\":\"treatment\",\"weight\":0.5}]',"
        "'x','2026-01-01')"
    )
    # 每组 10 人，其中 5 人下单；未下单用户必须计入人均分母。
    for group in ("control", "treatment"):
        for i in range(10):
            conn.execute(
                "INSERT INTO experiment_assignments VALUES ('e1',?,?, '2026-01-01')",
                (f"{group}-{i}", group),
            )
            if i < 5:
                conn.execute(
                    "INSERT INTO orders VALUES (?,?, '2026-01-02', 100, 'success', "
                    "'completed', 0, '上海', '酒店')",
                    (f"{group}-o-{i}", f"{group}-{i}"),
                )
    conn.commit()
    report = build_report("e1", conn=conn)
    conn.close()
    assert report["metric_summary"]["control"]["avg_gmv"]["value"] == 50.0
    assert report["metric_summary"]["control"]["avg_gmv"]["n"] == 10
