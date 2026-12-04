from __future__ import annotations

import json
from typing import Any

from backend.agents.llm_sql_agent import LlmSqlAgent
from backend.database.connection import init_db
from backend.tools.sql_executor import run_query

"""LLM Agent 结构化 Claim 契约测试。

这些测试使用 fake Anthropic client 模拟模型返回，但 SQL 执行、EvidenceStore、
EvidenceValidator 都是真实实现；不伪造数据库结果或验证状态。
"""

SQL = (
    "SELECT city, SUM(gmv) AS gmv FROM daily_metrics "
    "GROUP BY city ORDER BY gmv DESC"
)


def setup_module(module) -> None:
    init_db()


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


def _run_agent(monkeypatch, final_text: str, question: str = "哪个城市的 GMV 最高？") -> dict[str, Any]:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setenv("LLM_MODEL", "test-model")
    agent = LlmSqlAgent()
    agent.client = _FakeClient(
        [
            _Response(
                [
                    _Block(
                        type="tool_use",
                        id="tool-1",
                        name="run_sql",
                        input={"sql": SQL},
                    )
                ],
                "tool_use",
            ),
            _Response([_Block(type="text", text=final_text)], "end_turn"),
        ]
    )
    return agent.answer(question)


def _top_row() -> dict[str, Any]:
    return run_query(SQL).rows[0]


def _final_with_claims(top: dict[str, Any], claims: list[dict[str, Any]]) -> str:
    body = json.dumps(claims, ensure_ascii=False)
    return f"{top['city']} 的 GMV 最高，为 {top['gmv']}。\n```claims\n{body}\n```"


def test_structured_claim_referencing_real_evidence_is_verified(monkeypatch) -> None:
    top = _top_row()
    claims = [
        {
            "claim_text": f"{top['city']} 的 GMV 最高，为 {top['gmv']}",
            "evidence_ids": ["EV-001"],
            "metric": "gmv",
            "observed_value": top["gmv"],
            "assertion_type": "fact",
        }
    ]
    result = _run_agent(monkeypatch, _final_with_claims(top, claims))
    assert result["status"] == "ok"
    assert result["reliability"]["evidence"]["method"] == "structured_claim"
    assert result["claims"][0]["status"] == "verified"
    assert result["claims"][0]["claim_verified"] is True
    assert "```claims" not in result["answer"]
    assert "可信度" in result["answer"]
    assert result["reliability"]["overall"] == "trusted"


def test_structured_claim_with_fabricated_evidence_id_is_rejected(monkeypatch) -> None:
    top = _top_row()
    claims = [
        {
            "claim_text": f"{top['city']} 的 GMV 为 {top['gmv']}",
            "evidence_ids": ["EV-999"],
            "metric": "gmv",
            "observed_value": top["gmv"],
            "assertion_type": "fact",
        }
    ]
    result = _run_agent(monkeypatch, _final_with_claims(top, claims))
    assert result["claims"][0]["claim_verified"] is False
    assert result["claims"][0]["status"] == "needs_review"
    assert any("不存在" in r for r in result["claims"][0]["reasons"])
    assert result["reliability"]["overall"] == "needs_review"


def test_structured_claim_with_wrong_metric_is_rejected(monkeypatch) -> None:
    top = _top_row()
    claims = [
        {
            "claim_text": f"{top['city']} 的 GMV 为 {top['gmv']}",
            "evidence_ids": ["EV-001"],
            "metric": "orders",
            "observed_value": top["gmv"],
            "assertion_type": "fact",
        }
    ]
    result = _run_agent(monkeypatch, _final_with_claims(top, claims))
    assert result["claims"][0]["claim_verified"] is False
    assert any("指标" in r for r in result["claims"][0]["reasons"])


def test_structured_claim_time_range_requires_evidence_time_range(monkeypatch) -> None:
    top = _top_row()
    claims = [
        {
            "claim_text": f"{top['city']} 的 GMV 为 {top['gmv']}",
            "evidence_ids": ["EV-001"],
            "metric": "gmv",
            "observed_value": top["gmv"],
            "time_range": {"start": "2026-09-01", "end": "2026-09-07"},
            "assertion_type": "fact",
        }
    ]
    result = _run_agent(monkeypatch, _final_with_claims(top, claims))
    assert result["claims"][0]["claim_verified"] is False
    assert any("时间范围" in r for r in result["claims"][0]["reasons"])


def test_structured_fact_without_metric_is_needs_review(monkeypatch) -> None:
    top = _top_row()
    claims = [
        {
            "claim_text": f"{top['city']} 的 GMV 为 {top['gmv']}",
            "evidence_ids": ["EV-001"],
            "observed_value": top["gmv"],
            "assertion_type": "fact",
        }
    ]
    result = _run_agent(monkeypatch, _final_with_claims(top, claims))
    assert result["claims"][0]["claim_verified"] is False
    assert any("缺少 metric" in r for r in result["claims"][0]["reasons"])


def test_invalid_claims_json_does_not_crash_and_stays_unverified(monkeypatch) -> None:
    top = _top_row()
    final = (
        f"{top['city']} 的 GMV 最高，为 {top['gmv']}。\n"
        "```claims\n{this is not json}\n```"
    )
    result = _run_agent(monkeypatch, final)
    assert result["status"] == "ok"
    assert result["reliability"]["evidence"].get("parse_errors")
    assert all(c["claim_verified"] is False for c in result["claims"])
    assert result["reliability"]["overall"] == "needs_review"
    assert "```claims" not in result["answer"]


def test_recommendation_is_linked_not_verified_as_fact(monkeypatch) -> None:
    top = _top_row()
    claims = [
        {
            "claim_text": "建议加大高价值城市的供给投入",
            "evidence_ids": ["EV-001"],
            "assertion_type": "recommendation",
        }
    ]
    result = _run_agent(monkeypatch, _final_with_claims(top, claims))
    claim = result["claims"][0]
    assert claim["status"] == "recommendation_supported"
    assert claim["claim_verified"] is False
    assert claim["evidence_linked"] is True
    assert result["reliability"]["evidence"]["recommendation_supported"] == 1


def test_answer_separates_verified_and_needs_review(monkeypatch) -> None:
    top = _top_row()
    claims = [
        {
            "claim_text": f"{top['city']} 的 GMV 为 {top['gmv']}",
            "evidence_ids": ["EV-001"],
            "metric": "gmv",
            "observed_value": top["gmv"],
            "assertion_type": "fact",
        },
        {
            "claim_text": f"{top['city']} 的订单数为 {top['gmv']}",
            "evidence_ids": ["EV-999"],
            "metric": "orders",
            "observed_value": top["gmv"],
            "assertion_type": "fact",
        },
    ]
    result = _run_agent(monkeypatch, _final_with_claims(top, claims))
    assert "已验证事实 1" in result["answer"]
    assert "待复核 1" in result["answer"]
