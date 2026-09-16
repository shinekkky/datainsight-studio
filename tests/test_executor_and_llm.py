from __future__ import annotations

import os

from backend.api.main import get_llm_agent
from backend.database.connection import init_db
from backend.tools.sql_executor import UnsafeQueryError, execute_query


def setup_module(module) -> None:
    init_db()


def test_select_is_allowed() -> None:
    rows = execute_query(
        "SELECT category, SUM(gmv) AS g FROM daily_metrics "
        "WHERE city = '天津' GROUP BY category ORDER BY g DESC LIMIT 1"
    )
    assert rows
    assert rows[0]["category"] == "酒店"


def test_write_operations_are_blocked() -> None:
    # DDL/DML 都该被拒——这是 v2 接 LLM 的安全基线
    for sql in [
        "DELETE FROM daily_metrics",
        "UPDATE daily_metrics SET gmv = 0",
        "DROP TABLE daily_metrics",
        "INSERT INTO daily_metrics VALUES ('x','x','x',0,0,0,0)",
    ]:
        try:
            execute_query(sql)
            assert False, f"应被拒绝：{sql}"
        except UnsafeQueryError:
            pass  # 期望


def test_llm_agent_requires_key(monkeypatch) -> None:
    # 清掉 env，模拟未配置 key
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    from backend.agents.llm_sql_agent import LlmSqlAgent

    raised = False
    try:
        LlmSqlAgent()
    except RuntimeError as e:
        raised = True
        assert "ANTHROPIC_API_KEY" in str(e)
    assert raised, "无 key 时应抛 RuntimeError"


def test_api_get_llm_agent_none_without_key(monkeypatch) -> None:
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert get_llm_agent() is None
