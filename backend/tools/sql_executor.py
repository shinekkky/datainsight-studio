from __future__ import annotations

import re
import sqlite3
import time
from dataclasses import dataclass, field
from typing import Any

from backend.database.connection import get_connection

# 只允许 SELECT 语句——这是 v2 接 LLM 时的安全基线。
_SELECT_ONLY = re.compile(r"^\s*(SELECT|WITH)\b", re.IGNORECASE)
_FORBIDDEN = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|ATTACH|DETACH|PRAGMA|REPLACE)\b",
    re.IGNORECASE,
)

# 资源上限：防止 LLM 生成的查询拖垮进程、全量结果撑爆上下文。
DEFAULT_MAX_ROWS = 200
DEFAULT_TIMEOUT_SECONDS = 5.0
_PROGRESS_EVERY_N_OPS = 10_000  # 每执行这么多条 SQLite VM 指令检查一次超时


class UnsafeQueryError(ValueError):
    """当 SQL 不是只读 SELECT 时抛出。"""


class QueryTimeoutError(RuntimeError):
    """当查询超过时间上限被中断时抛出。"""


@dataclass
class QueryResult:
    """一次查询的完整结果：行数据 + 截断标记 + 耗时。"""

    rows: list[dict[str, Any]] = field(default_factory=list)
    truncated: bool = False
    elapsed_ms: float = 0.0


def run_query(
    sql: str,
    params: tuple[Any, ...] = (),
    max_rows: int = DEFAULT_MAX_ROWS,
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
) -> QueryResult:
    """在 SQLite 上执行只读 SELECT，带行数上限与超时保护。

    这是 SQL Agent 真正执行 SQL 的唯一入口——第一版手写 SQL 用它，
    第二版接 LLM 后，LLM 生成的 SQL 也走同一个函数。

    - max_rows：最多取回这么多行，超出则截断并置 truncated=True
      （截断信息会回喂给 LLM，提示它改用聚合或 LIMIT）
    - timeout_seconds：通过 progress_handler 中断长查询，抛 QueryTimeoutError
    """
    if not _SELECT_ONLY.search(sql) or _FORBIDDEN.search(sql):
        raise UnsafeQueryError("只允许只读 SELECT 查询。")

    conn = get_connection()
    start = time.perf_counter()
    timed_out = False

    def _check_timeout() -> int:
        nonlocal timed_out
        if time.perf_counter() - start > timeout_seconds:
            timed_out = True
            return 1  # 非零 → SQLite 中断当前语句
        return 0

    conn.set_progress_handler(_check_timeout, _PROGRESS_EVERY_N_OPS)
    try:
        cursor = conn.execute(sql, params)
        fetched = cursor.fetchmany(max_rows + 1)
        truncated = len(fetched) > max_rows
        rows = [dict(row) for row in fetched[:max_rows]]
        return QueryResult(
            rows=rows,
            truncated=truncated,
            elapsed_ms=(time.perf_counter() - start) * 1000,
        )
    except sqlite3.OperationalError as e:
        if timed_out:
            raise QueryTimeoutError(
                f"查询超过 {timeout_seconds}s 被中断，请简化查询（加 WHERE / LIMIT / 聚合）。"
            ) from e
        raise
    finally:
        conn.set_progress_handler(None, 0)
        conn.close()


def execute_query(sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    """兼容入口：只要行数据。限额与超时保护同 run_query。"""
    return run_query(sql, params).rows


def get_schema() -> list[dict[str, Any]]:
    """返回 daily_metrics 表的列信息，供前端展示 / 未来 LLM 了解可查字段。"""
    conn = get_connection()
    try:
        rows = conn.execute("PRAGMA table_info(daily_metrics)").fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()
