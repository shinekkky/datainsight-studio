from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Callable

"""具名查询能力（skills）。

每个 skill 封装一条「带参数的查询意图」，返回 {intent, sql, params, describe}，
并自带触发模式（patterns）注册进 SKILL_REGISTRY——v1 SqlAgent 遍历注册表派发，
新增 skill 只需在本文件加一个 @register_skill 函数，agent 侧零改动。
第二版 LLM 可绕过 skill 直接生成 SQL——无论哪种，SQL 最终都交给 tools.sql_executor 执行。
"""


@dataclass(frozen=True)
class Skill:
    intent: str
    description: str
    patterns: tuple[re.Pattern[str], ...]
    build: Callable[[str], dict[str, Any]]  # question -> {intent, sql, params, describe}

    def matches(self, question: str) -> bool:
        return any(p.search(question) for p in self.patterns)


# 意图名 → Skill 的注册表；v1 据此派发，API 层据此展示支持的意图
SKILL_REGISTRY: dict[str, Skill] = {}


def register_skill(
    intent: str, description: str, patterns: list[str]
) -> Callable[[Callable[[str], dict[str, Any]]], Callable[[str], dict[str, Any]]]:
    """把「问题模式 → 参数化 SQL 构造函数」注册为可派发的 skill。"""

    def decorator(build: Callable[[str], dict[str, Any]]):
        SKILL_REGISTRY[intent] = Skill(
            intent=intent,
            description=description,
            patterns=tuple(re.compile(p) for p in patterns),
            build=build,
        )
        return build

    return decorator


def match_skill(question: str) -> dict[str, Any] | None:
    """按注册顺序匹配问题，返回第一个命中的 skill 构造结果；无命中返回 None。"""
    for skill in SKILL_REGISTRY.values():
        if skill.matches(question):
            return skill.build(question)
    return None


def _extract_city(question: str, default: str = "天津") -> str:
    cities = ("天津", "北京", "上海", "广州")
    for city in cities:
        if city in question:
            return city
    return default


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
    """回答「各城市 GMV 多少 / 哪个城市 GMV 最高」：按城市汇总 GMV 降序。"""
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


@register_skill(
    "top_category_by_gmv",
    "某城市各品类 GMV 汇总排序（如：最近天津哪个品类的 GMV 最高？）",
    [r"哪个品类.*GMV\s*最高", r"GMV.*最高的品类", r"哪个品类.*最高"],
)
def _build_top_category_by_gmv(question: str) -> dict[str, Any]:
    return top_category_by_gmv(_extract_city(question))


@register_skill(
    "total_gmv_by_city",
    "各城市 GMV 汇总排序（如：哪个城市的 GMV 最高？）",
    [r"哪个城市.*GMV", r"GMV.*最高的城市", r"各城市.*GMV", r"城市.*GMV.*(最高|排名|排行|汇总|对比)"],
)
def _build_total_gmv_by_city(question: str) -> dict[str, Any]:
    return total_gmv_by_city()
