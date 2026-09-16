from __future__ import annotations

from typing import Any

"""具名查询能力（skills）。

每个 skill 封装一条「带参数的查询意图」，返回 {intent, sql, params, describe}。
第一版 SqlAgent 用问题模式匹配到 skill；第二版可以让 LLM 选择/组合 skill，
或绕过 skill 直接生成 SQL——无论哪种，SQL 最终都交给 tools.sql_executor 执行。
"""


def top_category_by_gmv(city: str) -> dict[str, Any]:
    """回答「某城市哪个品类 GMV 最高」：按品类汇总 GMV 降序。"""
    return {
        "intent": "top_category_by_gmv",
        "describe": f"查询城市「{city}」各品类 GMV 汇总，按降序排列",
        "sql": (
            "SELECT category, SUM(gmv) AS total_gmv "
            "FROM daily_metrics "
            "WHERE city = ? "
            "GROUP BY category "
            "ORDER BY total_gmv DESC"
        ),
        "params": (city,),
    }


def total_gmv_by_city() -> dict[str, Any]:
    """回答「各城市 GMV 多少」：按城市汇总 GMV 降序。"""
    return {
        "intent": "total_gmv_by_city",
        "describe": "查询各城市 GMV 汇总，按降序排列",
        "sql": (
            "SELECT city, SUM(gmv) AS total_gmv "
            "FROM daily_metrics "
            "GROUP BY city "
            "ORDER BY total_gmv DESC"
        ),
        "params": (),
    }


# 意图名 → skill 函数 的注册表（第二版可由 LLM 选择）
SKILL_REGISTRY = {
    "top_category_by_gmv": top_category_by_gmv,
    "total_gmv_by_city": total_gmv_by_city,
}
