from __future__ import annotations

from typing import Any

import pytest
from fastapi.testclient import TestClient

from backend.agents.llm_sql_agent import LlmSqlAgent
from backend.agents.pipeline import PipelineTrace
from backend.analysis import reports
from backend.api.main import app
from backend.database.connection import init_db
from backend.validators.evidence_validator import EvidenceStore, EvidenceValidator
from backend.validators.result_validator import validate_analysis_result, validate_rows
from backend.validators.sql_validator import mask_sql, validate_sql


def setup_module(module) -> None:
    init_db()


# ---- 第一层：SQL 语法 / 结构 ----

@pytest.mark.parametrize(
    "sql",
    [
        "DELETE FROM daily_metrics",
        "UPDATE daily_metrics SET gmv = 0",
        "DROP TABLE daily_metrics",
        "INSERT INTO daily_metrics VALUES ('x','x','x',0,0,0,0)",
        "SELECT 1; DROP TABLE daily_metrics",
        "PRAGMA table_info(daily_metrics)",
    ],
)
def test_sql_validator_blocks_writes_and_ddl(sql: str) -> None:
    report = validate_sql(sql)
    assert report.passed is False
    assert any(i.layer == "syntax" for i in report.errors)


def test_sql_validator_blocks_unauthorized_table() -> None:
    report = validate_sql("SELECT * FROM table_that_does_not_exist")
    assert report.passed is False
    assert any(i.code == "unauthorized_table" for i in report.errors)


def test_sql_validator_masks_string_literals_and_comments() -> None:
    masked = mask_sql("SELECT 'drop table x' AS note -- delete from y\nFROM daily_metrics")
    assert "drop table x" not in masked
    assert "delete from y" not in masked
    report = validate_sql("SELECT 'DELETE FROM t' AS note FROM daily_metrics")
    assert report.passed is True


def test_sql_validator_allows_recursive_cte() -> None:
    sql = (
        "WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM c WHERE x < 5) "
        "SELECT COUNT(*) FROM c"
    )
    report = validate_sql(sql)
    assert report.passed is True


# ---- 第二层：查询范围（预警不阻断） ----

def test_sql_validator_warns_on_scope_risks() -> None:
    report = validate_sql("SELECT * FROM daily_metrics")
    assert report.passed is True
    codes = {i.code for i in report.warnings}
    assert "select_star" in codes
    assert "missing_time_filter" in codes


# ---- 第三层：业务语义 / 指标口径 ----

def test_sql_validator_detects_metric_mismatch() -> None:
    """问 GMV，却用电商 revenue 字段取数：必须在执行前拦下。"""
    report = validate_sql(
        "SELECT SUM(revenue) FROM ec_orders",
        question="本月 GMV 是多少？",
    )
    assert report.passed is False
    assert any(i.code == "metric_mismatch" for i in report.errors)


def test_sql_validator_accepts_correct_gmv_sql() -> None:
    report = validate_sql(
        "SELECT SUM(gmv) AS total FROM daily_metrics "
        "WHERE date >= '2026-01-01' AND date <= '2026-01-07'",
        question="最近 7 天 GMV 是多少？",
    )
    assert report.passed is True
    assert report.metric == "gmv"


# ---- 结果质量校验 ----

def test_result_validator_flags_empty_and_negative() -> None:
    empty = validate_rows([])
    assert empty["passed"] is False
    assert any(c["name"] == "non_empty" and not c["passed"] for c in empty["checks"])

    negative = validate_rows([{"gmv": -100}], metric_key="gmv")
    assert negative["passed"] is False
    assert any(c["name"] == "non_negative" and not c["passed"] for c in negative["checks"])


def test_result_validator_flags_ratio_out_of_range() -> None:
    r = validate_rows([{"ctr": 1.5}], metric_key="ctr")
    assert r["passed"] is False


def test_result_validator_detects_broken_funnel() -> None:
    # 下一层人数多于上一层：数据口径或 SQL 有问题
    r = validate_analysis_result("funnel", {"stages": [{"value": 10}, {"value": 12}]})
    assert r["passed"] is False
    assert any(c["name"] == "funnel_monotonic" and not c["passed"] for c in r["checks"])


def test_result_validator_detects_contribution_not_conserved() -> None:
    r = validate_analysis_result(
        "anomaly",
        {
            "change": {"absolute": 10},
            "city_contributions": [{"change": 4}, {"change": 5}],
        },
    )
    assert r["passed"] is False
    assert any("contribution" in c["name"] and not c["passed"] for c in r["checks"])


def test_result_validator_accepts_real_analysis_results() -> None:
    from backend.agents.business_ops import BusinessOpsAgent

    agent = BusinessOpsAgent()
    cases = {
        "funnel": agent.funnel(),
        "retention": agent.retention(),
        "anomaly": agent.diagnose_anomaly(),
        "dimension": agent.dimension_analysis(),
        "segmentation": agent.segment_users(),
        "ab_experiment": agent.analyze_experiment(),
    }
    for kind, result in cases.items():
        r = validate_analysis_result(kind, result)
        assert r["passed"] is True, (kind, [c for c in r["checks"] if not c["passed"]])


# ---- 证据校验 ----

def test_evidence_claim_without_evidence_is_unverified() -> None:
    v = EvidenceValidator(EvidenceStore())
    claim = v.new_claim("GMV 下降 12%", observed_value=880, baseline_value=1000)
    v.verify_claim(claim)
    assert claim.verified is False
    assert any("未绑定" in r for r in claim.reasons)


def test_evidence_claim_cannot_reference_missing_evidence() -> None:
    v = EvidenceValidator(EvidenceStore())
    claim = v.new_claim("GMV 下降 12%", evidence_ids=["EV-999"])
    v.verify_claim(claim)
    assert claim.verified is False
    assert any("不存在" in r for r in claim.reasons)


def test_evidence_claim_verified_when_numbers_reproduce() -> None:
    store = EvidenceStore()
    store.add(
        query="SELECT SUM(gmv) FROM daily_metrics",
        rows=[{"gmv": 880}],
        observed_value=880,
        baseline_value=1000,
    )
    v = EvidenceValidator(store)
    claim = v.new_claim(
        "本月 GMV 下降 12.0%",
        evidence_ids=["EV-001"],
        observed_value=880,
        baseline_value=1000,
        calculation="(880 - 1000) / 1000",
    )
    v.verify_claim(claim)
    assert claim.verified is True, claim.reasons


def test_evidence_claim_rejected_when_percent_does_not_match() -> None:
    store = EvidenceStore()
    store.add(query="q", rows=[{"gmv": 880}], observed_value=880, baseline_value=1000)
    v = EvidenceValidator(store)
    claim = v.new_claim(
        "本月 GMV 下降 40%",
        evidence_ids=["EV-001"],
        observed_value=880,
        baseline_value=1000,
    )
    v.verify_claim(claim)
    assert claim.verified is False
    assert any("按证据计算" in r for r in claim.reasons)


def test_report_evidence_all_claims_verified() -> None:
    report = reports.generate_report("weekly", "gmv", save=False)
    validation = report["evidence_validation"]
    assert validation["fact_total"] >= 5
    assert validation["unverified"] == 0, [
        c for c in validation["claims"] if c["assertion_type"] == "fact" and not c["verified"]
    ]
    # 事实结论全部通过；行动建议单独统计，不与事实结论混算。
    assert report["meta"]["evidence_validation"]["verified"] == validation["fact_total"]
    assert validation["recommendation_total"] >= 1
    assert validation["recommendation_supported"] == validation["recommendation_total"]
    assert report["generation_status"] == "complete"
    assert report["evidence_status"] == "verified"
    assert "证据校验" in report["markdown"]


# ---- 执行状态机 ----

def test_pipeline_records_success_and_failure_nodes() -> None:
    trace = PipelineTrace("最近 7 天 GMV 是多少？")
    with trace.stage("sql_validation", input_summary="SELECT 1") as stage:
        stage.output("通过")
    with pytest.raises(ValueError):
        with trace.stage("sql_execution", input_summary="SELECT bad"):
            raise ValueError("boom")

    data = trace.finish("failed").to_dict()
    assert data["status"] == "failed"
    assert data["node_count"] == 2
    assert data["failed_node_count"] == 1
    assert data["stages"][0]["status"] == "success"
    assert data["stages"][1]["status"] == "failed"
    assert "boom" in data["stages"][1]["error_message"]
    assert data["stages"][1]["duration_ms"] >= 0
    assert data["trace_id"].startswith("trace_")


def test_pipeline_summary_does_not_dump_full_results() -> None:
    trace = PipelineTrace("q")
    with trace.stage("sql_execution") as stage:
        stage.output("x" * 1000)
    record = trace.stages[0]
    assert len(record.output_summary) <= 180


# ---- LLM Agent：校验拦截 + 证据链（不调用真实模型） ----

class _Usage:
    input_tokens = 10
    output_tokens = 5
    cache_read_input_tokens = 0


class _Block:
    def __init__(self, **kwargs: Any) -> None:
        self.__dict__.update(kwargs)


class _Response:
    def __init__(self, content: list[_Block], stop_reason: str) -> None:
        self.content = content
        self.stop_reason = stop_reason
        self.usage = _Usage()


class _Messages:
    def __init__(self, responses: list[_Response]) -> None:
        self._responses = responses

    def create(self, **kwargs: Any) -> _Response:
        return self._responses.pop(0)


class _FakeClient:
    def __init__(self, responses: list[_Response]) -> None:
        self.messages = _Messages(responses)


def test_llm_agent_blocks_invalid_sql_and_keeps_evidence(monkeypatch) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setenv("LLM_MODEL", "test-model")
    agent = LlmSqlAgent()

    real = __import__("backend.tools.sql_executor", fromlist=["run_query"]).run_query(
        "SELECT city, SUM(gmv) AS gmv FROM daily_metrics GROUP BY city ORDER BY gmv DESC"
    ).rows
    top = real[0]
    final_text = f"{top['city']} 的 GMV 最高，为 {top['gmv']}。"

    agent.client = _FakeClient(
        [
            _Response(
                [
                    _Block(
                        type="tool_use",
                        id="t1",
                        name="run_sql",
                        input={"sql": "DELETE FROM daily_metrics"},
                    )
                ],
                "tool_use",
            ),
            _Response(
                [
                    _Block(
                        type="tool_use",
                        id="t2",
                        name="run_sql",
                        input={
                            "sql": "SELECT city, SUM(gmv) AS gmv FROM daily_metrics "
                            "GROUP BY city ORDER BY gmv DESC"
                        },
                    )
                ],
                "tool_use",
            ),
            _Response([_Block(type="text", text=final_text)], "end_turn"),
        ]
    )

    result = agent.answer("哪个城市 GMV 最高？")
    assert result["status"] == "ok"
    assert result["reliability"]["blocked_sql"] == 1
    assert result["reliability"]["overall"] == "needs_review"  # 发生过一次被拦截的 SQL

    trace = result["trace"]
    node_names = [s["node_name"] for s in trace["stages"]]
    assert "sql_validation" in node_names
    assert any(
        s["node_name"] == "sql_validation" and s["status"] == "failed"
        for s in trace["stages"]
    )
    assert any(s["node_name"] == "evidence_validation" for s in trace["stages"])

    assert result["claims"]
    # 启发式文本抽取只做数字匹配，不能宣称 claim 已验证。
    assert all(c["evidence_matched"] for c in result["claims"]), result["claims"]
    assert all(c["verified"] is False for c in result["claims"])
    assert all(c["status"] == "needs_review" for c in result["claims"])
    assert result["reliability"]["evidence_items"]["count"] == 1


def test_llm_agent_model_failure_returns_failed_state(monkeypatch) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setenv("LLM_MODEL", "test-model")
    agent = LlmSqlAgent()

    class _BrokenMessages:
        def create(self, **kwargs: Any) -> Any:
            raise RuntimeError("upstream timeout")

    class _BrokenClient:
        messages = _BrokenMessages()

    agent.client = _BrokenClient()
    result = agent.answer("哪个城市 GMV 最高？")
    assert result["status"] == "failed"
    assert "模型调用失败" in result["error"]
    assert result["reliability"]["overall"] == "not_applicable"
    assert result["trace"]["status"] == "failed"


def test_llm_agent_reports_max_steps_without_final_answer(monkeypatch) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setenv("LLM_MODEL", "test-model")
    agent = LlmSqlAgent()

    tool = _Block(
        type="tool_use",
        id="t1",
        name="run_sql",
        input={"sql": "SELECT SUM(gmv) AS gmv FROM daily_metrics"},
    )
    # 永远只调用工具、不给最终文本：必须在 max_steps 后明确失败。
    responses = [_Response([tool], "tool_use") for _ in range(2)]
    agent.client = _FakeClient(responses)
    result = agent.answer("哪个城市 GMV 最高？", max_steps=2)
    assert result["status"] == "failed"
    assert "最大步数" in result["error"]


# ---- API 契约：分析结果必须带 reliability ----

def test_business_api_returns_reliability() -> None:
    with TestClient(app) as client:
        anomaly = client.get("/api/business/anomaly?metric=gmv").json()
        assert anomaly["reliability"]["result_validation"]["passed"] is True
        assert anomaly["reliability"]["overall"] == "trusted"

        funnel = client.get("/api/business/funnel").json()
        assert funnel["reliability"]["result_validation"]["passed"] is True


def test_sql_agent_api_returns_trace_and_reliability() -> None:
    with TestClient(app) as client:
        result = client.get("/api/sql-agent/query?question=哪个城市的 GMV 最高？").json()
        assert result["status"] == "ok"
        assert result["trace"]["trace_id"].startswith("trace_")
        assert result["reliability"]["overall"] in {"trusted", "needs_review"}
        assert result["claims"]


def test_report_api_returns_evidence_validation() -> None:
    with TestClient(app) as client:
        report = client.post("/api/reports/generate?type=weekly&metric=gmv").json()
        validation = report["evidence_validation"]
        assert validation["total"] >= 5
        assert validation["unverified"] == 0
        detail = client.get(f"/api/reports/{report['id']}").json()
        assert detail["meta"]["evidence_validation"]["verified"] == validation["fact_total"]
        assert detail["generation_status"] == "complete"
        assert detail["evidence_status"] == "verified"
        client.delete(f"/api/reports/{report['id']}")
