from __future__ import annotations

from backend.agents.sql_agent import SqlAgent
from backend.database.connection import init_db


def setup_module(module) -> None:
    init_db()


def test_top_category_for_tianjin() -> None:
    agent = SqlAgent()
    result = agent.answer("最近天津哪个品类的 GMV 最高？")

    assert result["intent"] == "top_category_by_gmv"
    assert "WHERE city = ?" in result["sql"]
    assert result["params"] == ["天津"]
    assert result["rows"], "应至少返回一行"
    assert result["rows"][0]["category"] == "酒店"
    assert "天津" in result["answer"]
    assert "酒店" in result["answer"]


def test_city_extraction_from_question() -> None:
    agent = SqlAgent()
    result = agent.answer("最近北京哪个品类 GMV 最高？")
    assert result["params"] == ["北京"]
    assert result["rows"][0]["category"]  # 任意品类


def test_unsupported_question() -> None:
    agent = SqlAgent()
    result = agent.answer("明天天气怎么样？")
    assert result["intent"] is None
    assert result["sql"] is None
    assert result["rows"] == []
