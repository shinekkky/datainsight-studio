from __future__ import annotations

import math
import re
import sqlite3
import time
from dataclasses import dataclass, field
from typing import Any

from backend.database.connection import get_connection
from backend.validators.sql_validator import validate_sql

"""SQL 只读执行入口（所有 Agent / 分析模块共用）。

安全分两层，缺一不可：

1. **前置诊断**：validators.sql_validator 做语法 / 范围 / 指标口径检查，
   产出结构化 issue，供 Agent 回喂模型修正。
2. **执行层兜底**：真实执行时给 SQLite 连接安装 authorizer，按 SQLite 实际
   编译出的访问计划限制动作——只允许 SELECT / READ / FUNCTION / RECURSIVE，
   拒绝一切写入、DDL、ATTACH、PRAGMA；只允许读取授权表（内置表 + 上传表），
   直接读取 sqlite_master / _meta_tables 一律拒绝。

正则可以被注释、标识符引用、逗号连接等写法绕过，authorizer 不会：它看到的
是 SQLite 真正要访问的表和列。

资源上限：max_rows 防止超大结果进入 Agent 上下文，progress_handler 中断超时查询。
"""

# 资源上限：防止 LLM 生成的查询拖垮进程、全量结果撑爆上下文。
DEFAULT_MAX_ROWS = 200
DEFAULT_TIMEOUT_SECONDS = 5.0
MAX_ALLOWED_ROWS = 100_000
MAX_TIMEOUT_SECONDS = 300.0
_PROGRESS_EVERY_N_OPS = 10_000  # 每执行这么多条 SQLite VM 指令检查一次超时

# authorizer 只放行这些动作；其余（INSERT/UPDATE/DELETE/DDL/PRAGMA/ATTACH…）全部拒绝。
_ALLOWED_ACTIONS = frozenset(
    {
        sqlite3.SQLITE_SELECT,
        sqlite3.SQLITE_READ,
        sqlite3.SQLITE_FUNCTION,
        sqlite3.SQLITE_RECURSIVE,
    }
)
# 直接访问这些系统表会泄露 schema 或绕过表授权；视图展开时也不会读取它们。
_FORBIDDEN_TABLES = frozenset(
    {
        "sqlite_master",
        "sqlite_schema",
        "sqlite_temp_master",
        "sqlite_temp_schema",
        "sqlite_sequence",
        "_meta_tables",
    }
)


class UnsafeQueryError(ValueError):
    """当 SQL 不是只读 SELECT，或访问了未授权对象时抛出。"""


class QueryTimeoutError(RuntimeError):
    """当查询超过时间上限被中断时抛出。"""


@dataclass
class QueryResult:
    """一次查询的完整结果：行数据 + 截断标记 + 耗时。"""

    rows: list[dict[str, Any]] = field(default_factory=list)
    truncated: bool = False
    elapsed_ms: float = 0.0


def _validated_limits(max_rows: int, timeout_seconds: float) -> tuple[int, float]:
    """校验资源参数，避免 0 / 负数 / NaN / 超大值导致保护形同虚设。"""
    if isinstance(max_rows, bool) or not isinstance(max_rows, int):
        raise ValueError("max_rows 必须是整数")
    if max_rows < 1 or max_rows > MAX_ALLOWED_ROWS:
        raise ValueError(f"max_rows 必须在 1..{MAX_ALLOWED_ROWS} 之间")
    try:
        timeout = float(timeout_seconds)
    except (TypeError, ValueError) as exc:
        raise ValueError("timeout_seconds 必须是数字") from exc
    if not math.isfinite(timeout) or timeout <= 0 or timeout > MAX_TIMEOUT_SECONDS:
        raise ValueError(f"timeout_seconds 必须在 0..{MAX_TIMEOUT_SECONDS} 之间")
    return max_rows, timeout


def _allowed_table_names(conn: sqlite3.Connection) -> set[str]:
    """当前连接可读的用户表 / 视图（排除 SQLite 内部表与上传元信息表）。"""
    rows = conn.execute(
        "SELECT name FROM sqlite_master WHERE type IN ('table', 'view')"
    ).fetchall()
    allowed: set[str] = set()
    for row in rows:
        name = str(row[0])
        lowered = name.lower()
        if lowered.startswith("sqlite_") or lowered in _FORBIDDEN_TABLES:
            continue
        allowed.add(lowered)
    return allowed


_CTE_NAME = re.compile(
    r"(?:\bWITH\s+(?:RECURSIVE\s+)?|,)\s*([A-Za-z_][\w$]*)"
    r"(?:\s*\([^)]*\))?\s+AS\s*\(",
    re.IGNORECASE,
)


def _cte_names(sql: str) -> set[str]:
    """CTE 名不是真实表，但递归 CTE 执行时 authorizer 会以 READ 动作访问它。

    只放行 SQL 中显式声明的 CTE 名，不等于放行任意临时表。
    """
    return {m.group(1).lower() for m in _CTE_NAME.finditer(sql)}


def _readonly_authorizer(allowed_tables: set[str], cte_names: set[str] | None = None):
    """构造只读 authorizer：SQLite 执行前的最后一道强制约束。

    返回 SQLITE_OK 表示允许，SQLITE_DENY 表示拒绝。视图展开时 source 参数
    是视图名，底层表也必须位于授权清单内；CTE 名由 SQL 文本显式声明后放行。
    """
    readable = set(allowed_tables) | set(cte_names or ())

    def authorizer(
        action: int, arg1: str | None, arg2: str | None, dbname: str | None, source: str | None
    ) -> int:
        if action not in _ALLOWED_ACTIONS:
            return sqlite3.SQLITE_DENY
        if action == sqlite3.SQLITE_READ:
            table = (arg1 or "").lower()
            if table in _FORBIDDEN_TABLES or table.startswith("sqlite_"):
                return sqlite3.SQLITE_DENY
            if table not in readable:
                return sqlite3.SQLITE_DENY
            if dbname and dbname.lower() not in ("main",):
                return sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_OK

    return authorizer


def run_query(
    sql: str,
    params: tuple[Any, ...] = (),
    max_rows: int = DEFAULT_MAX_ROWS,
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
) -> QueryResult:
    """在 SQLite 上执行只读 SELECT，带行数上限、超时与 authorizer 约束。

    这是 SQL Agent 真正执行 SQL 的唯一入口——v1 手写 SQL、LLM 生成的 SQL、
    规则化业务分析都走同一个函数。

    - max_rows：最多取回这么多行，超出则截断并置 truncated=True
    - timeout_seconds：通过 progress_handler 中断长查询，抛 QueryTimeoutError
    """
    max_rows, timeout_seconds = _validated_limits(max_rows, timeout_seconds)
    conn = get_connection()
    try:
        report = validate_sql(sql, conn=conn, strict_business=False)
        if not report.passed:
            raise UnsafeQueryError(report.error_message())

        allowed = _allowed_table_names(conn)
        conn.set_authorizer(_readonly_authorizer(allowed, _cte_names(sql)))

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
            if "not authorized" in str(e).lower() or "prohibited" in str(e).lower():
                raise UnsafeQueryError(f"SQLite 只读授权拒绝执行：{e}") from e
            raise
        except sqlite3.DatabaseError as e:
            message = str(e).lower()
            if "not authorized" in message or "prohibited" in message:
                raise UnsafeQueryError(f"SQLite 只读授权拒绝执行：{e}") from e
            raise
        finally:
            conn.set_progress_handler(None, 0)
    finally:
        conn.set_authorizer(None)
        conn.close()


def execute_query(sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    """兼容入口：只要行数据。限额、超时与 authorizer 约束同 run_query。"""
    return run_query(sql, params).rows


def get_schema() -> list[dict[str, Any]]:
    """返回 daily_metrics 表的列信息，供前端展示 / LLM 了解可查字段。"""
    conn = get_connection()
    try:
        rows = conn.execute("PRAGMA table_info(daily_metrics)").fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()
