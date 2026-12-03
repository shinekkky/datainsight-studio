from __future__ import annotations

import json
from typing import Any

"""上下文裁剪（模块三 · 优化二）。

LLM Agent 的成本不只来自 system prompt，还来自每一轮工具结果回喂：
一次 200 行的查询足以把上下文撑到几万 token，而且其中大部分行对结论没有
增量信息。这里做两件事：

1. compact_rows：工具结果最多回喂 N 行 / 字符预算，超出部分明确告诉模型
   「已省略，请改用聚合或 LIMIT」——而不是悄悄截断让它误以为数据只有这些。
2. trim_messages：多轮工具调用只保留最近 K 轮，更早的轮次丢掉；
   第一轮用户问题始终保留，否则模型会忘记任务。

裁剪只影响「喂给模型的内容」，不影响落库的完整结果与 Trace。
"""

DEFAULT_MAX_ROWS = 20
DEFAULT_MAX_CHARS = 4000
DEFAULT_KEEP_EXCHANGES = 2


def compact_rows(
    rows: list[dict[str, Any]] | None,
    *,
    max_rows: int = DEFAULT_MAX_ROWS,
    max_chars: int = DEFAULT_MAX_CHARS,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    rows = rows or []
    if not rows:
        return [], {
            "original_rows": 0,
            "sent_rows": 0,
            "omitted_rows": 0,
            "chars": 2,
            "truncated": False,
        }

    sent: list[dict[str, Any]] = []
    for row in rows[:max_rows]:
        candidate = sent + [row]
        text = json.dumps(candidate, ensure_ascii=False)
        if len(text) > max_chars and sent:
            break
        sent = candidate
        if len(text) > max_chars:
            break
    text = json.dumps(sent, ensure_ascii=False)
    return sent, {
        "original_rows": len(rows),
        "sent_rows": len(sent),
        "omitted_rows": max(0, len(rows) - len(sent)),
        "chars": len(text),
        "truncated": len(sent) < len(rows),
    }


def tool_result_text(
    rows: list[dict[str, Any]] | None,
    *,
    max_rows: int = DEFAULT_MAX_ROWS,
    max_chars: int = DEFAULT_MAX_CHARS,
) -> tuple[str, dict[str, Any]]:
    """把查询结果压成回喂模型的一段 JSON；返回文本与裁剪元信息。"""
    sent, meta = compact_rows(rows, max_rows=max_rows, max_chars=max_chars)
    text = json.dumps(sent, ensure_ascii=False)
    if meta["omitted_rows"]:
        text += (
            f"\n（注意：原始结果 {meta['original_rows']} 行，为保证上下文效率只回传前 "
            f"{meta['sent_rows']} 行。如需精确结论请改用聚合或 LIMIT。）"
        )
    return text, meta


def trim_messages(
    messages: list[dict[str, Any]],
    *,
    keep_exchanges: int = DEFAULT_KEEP_EXCHANGES,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """保留首轮用户问题 + 最近 K 轮 assistant/tool_result 交互。

    调用方保证 messages[1:] 是成对的 (assistant, user)，因此按偶数从尾部
    截取不会把 tool_use 与 tool_result 拆散。
    """
    if keep_exchanges < 1:
        keep_exchanges = 1
    max_tail = keep_exchanges * 2
    if len(messages) <= 1 + max_tail:
        return messages, {"dropped_messages": 0, "kept_exchanges": keep_exchanges}
    trimmed = [messages[0]] + messages[-max_tail:]
    return trimmed, {
        "dropped_messages": len(messages) - len(trimmed),
        "kept_exchanges": keep_exchanges,
    }
