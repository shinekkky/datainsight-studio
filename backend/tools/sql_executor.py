from __future__ import annotations

import re
import sqlite3
from typing import Any

from backend.database.connection import get_connection

# 只允许 SELECT 语句——这是 v2 接 LLM 时的安全基线。
_SELECT_ONLY = re.compile(r"^\s*(SELECT|WITH)\b", re.IGNORECASE)
_FORBIDDEN = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|ATTACH|DETACH|PRAGMA|REPLACE)\b",
    re.IGNORECASE,
)


class UnsafeQueryError(ValueError):
    """当 SQL 不是只读 SELECT 时抛出。"""


def execute_query(sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    """在 SQLite 上执行只读 SELECT，返回 list[dict]。

    这是 SQL Agent 真正执行 SQL 的唯一入口——第一版手写 SQL 用它，
    第二版接 LLM 后，LLM 生成的 SQL 也走同一个函数。
    """
    if not _SELECT_ONLY.search(sql) or _FORBIDDEN.search(sql):
        raise UnsafeQueryError("只允许只读 SELECT 查询。")

    conn = get_connection()
    try:
        cursor = conn.execute(sql, params)
        rows = [dict(row) for row in cursor.fetchall()]
        return rows
    finally:
        conn.close()


def get_schema() -> list[dict[str, Any]]:
    """返回 daily_metrics 表的列信息，供前端展示 / 未来 LLM 了解可查字段。"""
    conn = get_connection()
    try:
        rows = conn.execute("PRAGMA table_info(daily_metrics)").fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()
