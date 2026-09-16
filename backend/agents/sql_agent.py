from __future__ import annotations

import re
from typing import Any

from backend.skills.local_life_skills import SKILL_REGISTRY, top_category_by_gmv
from backend.tools.sql_executor import execute_query


# 第一版：用关键词规则把自然语言问题映射到 skill（即「SQL 从哪来」这步是手写规则）。
# 第二版：把这一步换成 LLM 生成 SQL，其余链路（executor + 组回答）保持不变。
_QUESTION_PATTERNS = [
    # 「最近天津哪个品类的 GMV 最高？」
    (
        re.compile(r"哪个品类.*GMV\s*最高|GMV.*最高的品类|哪个品类.*最高"),
        lambda q: top_category_by_gmv(_extract_city(q, default="天津")),
    ),
]


def _extract_city(question: str, default: str = "天津") -> str:
    cities = ("天津", "北京", "上海", "广州")
    for city in cities:
        if city in question:
            return city
    return default


class SqlAgent:
    """第一版 SQL Agent：问题 →（手写规则）→ SQL → SQLite 执行 → 组回答。

    设计目标是让「SQL 从哪来」成为唯一可替换点：第一版是规则匹配 + skill 模板，
    第二版把同一处换成 LLM 即可，execute_query 与组回答逻辑不动。
    """

    def __init__(self) -> None:
        self._patterns = _QUESTION_PATTERNS

    def answer(self, question: str) -> dict[str, Any]:
        question = (question or "").strip()
        skill = self._match_skill(question)

        if skill is None:
            return {
                "question": question,
                "intent": None,
                "sql": None,
                "params": [],
                "rows": [],
                "answer": "抱歉，第一版只支持「最近某城市哪个品类的 GMV 最高」这类问题。",
            }

        rows = execute_query(skill["sql"], skill["params"])
        answer_text = self._compose_answer(question, skill, rows)

        return {
            "question": question,
            "intent": skill["intent"],
            "sql": skill["sql"],
            "params": list(skill["params"]),
            "rows": rows,
            "answer": answer_text,
        }

    def _match_skill(self, question: str) -> dict[str, Any] | None:
        for pattern, builder in self._patterns:
            if pattern.search(question):
                return builder(question)
        return None

    def _compose_answer(
        self, question: str, skill: dict[str, Any], rows: list[dict[str, Any]]
    ) -> str:
        if not rows:
            return "查询到 0 行结果，无法回答。"

        if skill["intent"] == "top_category_by_gmv":
            city = skill["params"][0]
            top = rows[0]
            return (
                f"在最近这段时间，{city} GMV 最高的品类是「{top['category']}」，"
                f"合计 GMV 为 ¥{top['total_gmv']:,.2f}。"
            )

        if skill["intent"] == "total_gmv_by_city":
            top = rows[0]
            return f"GMV 最高的城市是「{top['city']}」，合计 ¥{top['total_gmv']:,.2f}。"

        return str(rows[0])


# 便于 API 层一次性拿到可支持的意图列表
SUPPORTED_INTENTS = list(SKILL_REGISTRY.keys())
