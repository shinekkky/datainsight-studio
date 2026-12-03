from __future__ import annotations

import pytest

from backend.agents.sql_agent import SqlAgent
from backend.database.connection import init_db
from backend.skills.local_life_skills import SKILL_REGISTRY, match_skill
from backend.tools.sql_executor import QueryTimeoutError, run_query


def setup_module(module) -> None:
    init_db()


# ---- run_query 资源上限 ----

def test_run_query_row_cap_and_truncated_flag() -> None:
    result = run_query("SELECT * FROM daily_metrics", max_rows=5)
    assert len(result.rows) == 5
    assert result.truncated is True


def test_run_query_within_cap_not_truncated() -> None:
    result = run_query("SELECT * FROM daily_metrics")  # 112 行 < 默认 200
    assert len(result.rows) == 112
    assert result.truncated is False
    assert result.elapsed_ms >= 0


def test_run_query_timeout_interrupts_long_query() -> None:
    # 递归 CTE 制造长查询，0.1s 超时应被 progress_handler 中断
    slow_sql = (
        "WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM c WHERE x < 100000000) "
        "SELECT COUNT(*) FROM c"
    )
    with pytest.raises(QueryTimeoutError):
        run_query(slow_sql, timeout_seconds=0.1)


# ---- 统一返回格式 ----

UNIFIED_KEYS = {
    "question", "mode", "answer", "status", "missing", "suggestions",
    "intent", "sql", "params",
    "rows", "truncated", "steps", "model", "usage", "error",
    "reliability", "trace", "claims", "optimization",
}


def test_v1_response_has_unified_keys() -> None:
    result = SqlAgent().answer("最近天津哪个品类的 GMV 最高？")
    assert set(result.keys()) == UNIFIED_KEYS
    assert result["mode"] == "v1"
    assert result["status"] == "ok"
    assert result["error"] is None


def test_v1_unsupported_question_has_unified_keys() -> None:
    result = SqlAgent().answer("明天天气怎么样？")
    assert set(result.keys()) == UNIFIED_KEYS
    assert result["intent"] is None
    assert result["status"] == "unsupported"
    assert result["rows"] == []

    clarify = SqlAgent().answer("GMV 怎么样？")
    assert clarify["status"] == "needs_clarification"
    assert "时间范围" in clarify["missing"]
    assert clarify["suggestions"]

    # 信息齐全但规则模式没有对应能力：应诚实返回 unsupported，而不是继续要求补充
    unsupported = SqlAgent().answer("最近 7 天各城市订单转化率排名")
    assert unsupported["status"] == "unsupported"
    assert "转化率" in unsupported["answer"]


# ---- skill 注册表真派发 ----

def test_registry_skills_all_have_patterns() -> None:
    assert len(SKILL_REGISTRY) >= 2
    for skill in SKILL_REGISTRY.values():
        assert skill.patterns, f"skill {skill.intent} 没有触发模式"
        assert skill.description


def test_total_gmv_by_city_is_reachable() -> None:
    # 盘点发现的死 skill：注册了但 v1 路由不到。现在应能派发
    result = SqlAgent().answer("哪个城市的 GMV 最高？")
    assert result["intent"] == "total_gmv_by_city"
    assert result["rows"], "应返回各城市 GMV 汇总"
    top_city = result["rows"][0]["city"]
    assert top_city in result["answer"]


def test_match_skill_returns_none_for_unknown() -> None:
    assert match_skill("明天天气怎么样？") is None
