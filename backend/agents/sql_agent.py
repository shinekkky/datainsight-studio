from __future__ import annotations

from typing import Any

from backend.agents.base import AgentResponse
from backend.skills.local_life_skills import SKILL_REGISTRY, match_skill
from backend.tools.sql_executor import run_query


class SqlAgent:
    """第一版 SQL Agent：问题 →（skill 注册表派发）→ SQL → SQLite 执行 → 组回答。

    设计目标是让「SQL 从哪来」成为唯一可替换点：第一版由 SKILL_REGISTRY 里
    各 skill 自带的问题模式派发到参数化 SQL 模板，第二版把同一处换成 LLM 即可，
    run_query 与组回答逻辑不动。新增 v1 能力 = 在 skills 里注册一个新 skill。
    """

    def answer(self, question: str) -> dict[str, Any]:
        question = (question or "").strip()
        skill = match_skill(question)

        if skill is None:
            supported = "、".join(s.description for s in SKILL_REGISTRY.values())
            return AgentResponse(
                question=question,
                mode="v1",
                answer=f"抱歉，第一版只支持这些问题：{supported}",
            ).to_dict()

        result = run_query(skill["sql"], skill["params"])
        answer_text = self._compose_answer(question, skill, result.rows)

        return AgentResponse(
            question=question,
            mode="v1",
            intent=skill["intent"],
            sql=skill["sql"],
            params=list(skill["params"]),
            rows=result.rows,
            truncated=result.truncated,
            answer=answer_text,
        ).to_dict()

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
