from __future__ import annotations

import json
import os
from typing import Any

import anthropic

from backend.agents.base import AgentResponse
from backend.tools.sql_executor import (
    DEFAULT_MAX_ROWS,
    QueryTimeoutError,
    UnsafeQueryError,
    run_query,
)
from rag.knowledge import build_prompt_context

"""第二版 LLM SQL Agent。

把第一版里「问题 → 手写规则 → SQL」这一步换成 LLM 生成 SQL，其余链路保持不变：
SQL 仍交给 backend.tools.sql_executor 在 SQLite 上执行，再把结果交给 LLM 组成回答。

使用手写 agent 循环（manual loop）而非 tool runner，目的是把每一步留成可观察的 trace，
便于在前端透明展示「思考 / 调工具 / 观察结果 / 回答」全过程，真正理解 agent 怎么工作。
"""

DEFAULT_MODEL = "claude-opus-5"

# 暴露给 LLM 的工具：在 SQLite 上跑只读 SQL
RUN_SQL_TOOL: dict[str, Any] = {
    "name": "run_sql",
    "description": (
        "在 SQLite 数据库上执行只读 SELECT 查询，返回结果行（JSON）。"
        "可能有多张表（内置 daily_metrics 与用户上传的表，表名见 system 上下文），可跨表 JOIN。"
        "只允许 SELECT，禁止任何写操作。"
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "sql": {
                "type": "string",
                "description": "SQLite 查询语句，仅 SELECT。用 ? 作参数占位不可用，直接把值写进 SQL。",
            }
        },
        "required": ["sql"],
        "additionalProperties": False,
    },
}

SYSTEM_PROMPT_TEMPLATE = """你是一个数据查询 SQL Agent。

数据库里可能有内置表（本地生活平台 daily_metrics）和用户上传的任意数据表。你的任务：
把用户的自然语言问题翻译成 SQL，用 run_sql 工具在 SQLite 上执行，然后基于返回结果用中文回答用户。

规则：
1. 只能用 run_sql 工具，且只能执行只读 SELECT。
2. 一次调用一个查询；拿到结果后直接基于真实数据回答，不要编造数字。
3. 回答要简洁、给出具体数值，例如「GMV 最高的是酒店，合计 ¥332,800」。
4. 如果一次查询不够，可以多轮调用工具，也可以跨表 JOIN。
5. 上下文里给出了所有可用表的表名和列结构，SQL 里用上下文给出的表名。

{context}"""


class LlmSqlAgent:
    """LLM 驱动的 SQL Agent。需要 ANTHROPIC_API_KEY。"""

    def __init__(self, model: str | None = None) -> None:
        self.model = model or os.environ.get("LLM_MODEL") or DEFAULT_MODEL
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            raise RuntimeError(
                "未设置 ANTHROPIC_API_KEY。第二版 LLM Agent 需要它；第一版手写 SQL 仍可用。"
            )
        # 支持第三方 Anthropic 兼容中转：设了 ANTHROPIC_BASE_URL 就走它
        base_url = os.environ.get("ANTHROPIC_BASE_URL")
        client_kwargs: dict[str, Any] = {"api_key": api_key}
        if base_url:
            client_kwargs["base_url"] = base_url
        self.client = anthropic.Anthropic(**client_kwargs)

    def answer(self, question: str, max_steps: int = 6) -> dict[str, Any]:
        """对一个问题跑完整 agent 循环，返回 trace + 最终回答。"""
        question = (question or "").strip()
        context = build_prompt_context(question)
        system_prompt = SYSTEM_PROMPT_TEMPLATE.format(context=context)

        messages: list[dict[str, Any]] = [{"role": "user", "content": question}]
        trace: list[dict[str, Any]] = []
        total_input = total_output = total_cache_read = 0
        last_sql: str | None = None
        last_rows: list[dict[str, Any]] = []
        last_truncated = False
        response: Any = None

        for step in range(max_steps):
            response = self.client.messages.create(
                model=self.model,
                max_tokens=4096,
                system=system_prompt,
                tools=[RUN_SQL_TOOL],
                messages=messages,
            )
            u = response.usage
            total_input += getattr(u, "input_tokens", 0) or 0
            total_output += getattr(u, "output_tokens", 0) or 0
            total_cache_read += getattr(u, "cache_read_input_tokens", 0) or 0

            # 记录本轮 assistant 输出（文本 + 工具调用）
            text_parts = [b.text for b in response.content if getattr(b, "type", "") == "text"]
            tool_use_blocks = [b for b in response.content if getattr(b, "type", "") == "tool_use"]
            tool_uses = [{"name": b.name, "input": b.input} for b in tool_use_blocks]

            # 没有 tool_use 说明 agent 已经准备好最终回答
            if response.stop_reason != "tool_use":
                trace.append({"step": step, "assistant_text": "".join(text_parts), "tool_uses": []})
                break

            # 执行每个工具调用，收集结果
            tool_results = []
            result_blocks = []
            for block in tool_use_blocks:
                sql = (block.input or {}).get("sql", "")
                last_sql = sql
                row_count = 0
                try:
                    result = run_query(sql)
                    last_rows = result.rows
                    last_truncated = result.truncated
                    row_count = len(result.rows)
                    result_str = json.dumps(result.rows, ensure_ascii=False)
                    if result.truncated:
                        result_str += (
                            f"\n（注意：结果超过 {DEFAULT_MAX_ROWS} 行已被截断，"
                            f"以上只是前 {DEFAULT_MAX_ROWS} 行。如需精确答案请改用聚合或 LIMIT。）"
                        )
                except UnsafeQueryError as e:
                    result_str = f"查询被拒绝（非只读）：{e}"
                except QueryTimeoutError as e:
                    result_str = f"查询超时被中断：{e}"
                except Exception as e:  # noqa: BLE001 - 把 SQL 错误回喂给 LLM 自我纠正
                    result_str = f"执行出错：{e}"
                tool_results.append({"sql": sql, "result": result_str, "row_count": row_count})
                result_blocks.append(
                    {"type": "tool_result", "tool_use_id": block.id, "content": result_str}
                )

            trace.append(
                {
                    "step": step,
                    "assistant_text": "".join(text_parts),
                    "tool_uses": tool_uses,
                    "tool_results": tool_results,
                }
            )

            # 把 assistant 回合（含 tool_use 块）原样追加，再把工具结果作为 user 回合
            messages.append({"role": "assistant", "content": response.content})
            messages.append({"role": "user", "content": result_blocks})

        final_text = ""
        if response is not None:
            final_text = "".join(
                getattr(b, "text", "") for b in response.content if getattr(b, "type", "") == "text"
            )

        return AgentResponse(
            question=question,
            mode="llm",
            model=self.model,
            steps=trace,
            sql=last_sql,
            rows=last_rows,
            truncated=last_truncated,
            answer=final_text or "（agent 未给出文本回答）",
            usage={
                "input_tokens": total_input,
                "output_tokens": total_output,
                "cache_read_input_tokens": total_cache_read,
            },
        ).to_dict()
