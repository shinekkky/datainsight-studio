from __future__ import annotations

from typing import Any

from backend.skills.local_life_skills import match_skill

"""模型调用策略（模块三 · 优化四）。

不是每个问题都值得调用模型：
- 规则模板能覆盖的固定问法 → 直接走 v1，零 token；
- 规则覆盖不了 → 才进入 LLM Agent。

路由结果本身也是可观测的：响应里记录为什么选这条路径，方便评测时区分
「规则命中率」与「模型能力」。
"""


def route_question(question: str) -> dict[str, Any]:
    skill = match_skill(question or "")
    if skill:
        return {
            "strategy": "rule",
            "intent": skill["intent"],
            "requires_llm": False,
            "reason": f"命中规则模板 {skill['intent']}，跳过模型调用",
        }
    return {
        "strategy": "llm",
        "intent": None,
        "requires_llm": True,
        "reason": "规则模板未覆盖，交给 LLM Agent",
    }
