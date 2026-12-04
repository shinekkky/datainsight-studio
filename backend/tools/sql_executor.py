from __future__ import annotations

import math
import sqlite3
import time
from dataclasses import dataclass, field
from typing import Any

from backend.database.connection import get_connection
from backend.validators.sql_validator import analyze_sql_references, validate_sql

"""SQL 只读执行入口（所有 Agent / 分析模块共用）。

安全分两层，缺一不可：

1. **前置诊断**：validators.sql_validator 做语法 / 范围 / 指标口径检查，
   产出结构化 issue，供 Agent 回喂模型修正。
2. **执行层兜底**：真实执行时给 SQLite 连接安装 authorizer，按 SQLite 实际
   编译出的访问计划限制动作——只允许 SELECT / READ / RECURSIVE，
   拒绝一切写入、DDL、ATTACH、PRAGMA；只允许读取授权表（内置表 + 上传表）
   和 SQL 中显式声明的 CTE；函数按白名单放行。

正则可以被注释、标识符引用、逗号连接等写法绕过，authorizer 不会：它看到的
是 SQLite 真正要访问的表和列。CTE 名不再依赖正则提取，而是用 EXPLAIN
阶段 authorizer 收集到的真实 READ 目标减去真实表集合来识别。

资源上限：max_rows 防止超大结果进入 Agent 上下文，progress_handler 中断超时查询。
"""

# 资源上限
DEFAULT_MAX_ROWS = 200
DEFAULT_TIMEOUT_SECONDS = 5.0
MAX_ALLOWED_ROWS = 100_000
MAX_TIMEOUT_SECONDS = 300.0
_PROGRESS_EVERY_N_OPS = 10_000

# authorizer 只放行这些动作；其余（INSERT/UPDATE/DELETE/DDL/PRAGMA/ATTACH…）全部拒绝。
# 注意：SQLITE_FUNCTION 不在此集合中——函数调用走单独的白名单检查。
_ALLOWED_ACTIONS = frozenset(
    {
        sqlite3.SQLITE_SELECT,
        sqlite3.SQLITE_READ,
        sqlite3.SQLITE_RECURSIVE,
    }
)
# 直接访问这些系统表会泄露 schema 或绕过表授权。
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
# 函数白名单：只允许无副作用的只读标量/聚合函数。
# SQLite 内建函数通过 SQLITE_FUNCTION 回调，arg2 为函数名（小写）。
_ALLOWED_FUNCTIONS = frozenset(
    {
        # 聚合
        "sum", "count", "avg", "min", "max", "total", "group_concat",
        # 数学
        "abs", "round", "ceil", "floor", "sqrt", "pow", "power", "log", "ln",
        "exp", "mod", "sign", "trunc", "pi",
        # 字符串
        "length", "lower", "upper", "substr", "substring", "trim", "ltrim",
        "rtrim", "replace", "instr", "coalesce", "ifnull", "nullif", "concat",
        # 类型转换
        "cast", "typeof", "quote",
        # 日期/时间
        "date", "time", "datetime", "julianday", "strftime", "unixepoch",
        # 条件 / 匹配（LIKE/GLOB 由 SQLite 以函数动作回调）
        "iif", "case", "in", "like", "glob",
        # 窗口
        "row_number", "rank", "dense_rank", "lag", "lead", "first_value",
        "last_value", "ntile", "cume_dist", "percent_rank", "nvl",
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


def _allowed_table_names(conn: sqlite3.Connection) -> set[str] | None:
    """当前连接可读的用户表 / 视图。

    返回 None 表示无法读取表清单（数据库不可用）。
    调用方必须按 fail-closed 策略处理 None。
    """
    try:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type IN ('table', 'view')"
        ).fetchall()
    except sqlite3.Error:
        return None
    allowed: set[str] = set()
    for row in rows:
        name = str(row[0])
        lowered = name.lower()
        if lowered.startswith("sqlite_") or lowered in _FORBIDDEN_TABLES:
            continue
        allowed.add(lowered)
    return allowed


def _identify_cte_names(
    references: dict[str, Any] | None, allowed: set[str]
) -> set[str]:
    """从 EXPLAIN authorizer 收集的 READ 目标中识别 CTE 名。

    CTE 不是真实表，但递归 CTE 执行时 authorizer 会以 READ 动作访问它。
    用 EXPLAIN 阶段收集的 READ 表减去真实表集合，差集就是 CTE 名。
    这比正则提取可靠：它来自 SQLite 自身的解析结果。
    """
    if not references:
        return set()
    ref_tables = {t.lower() for t in references.get("tables", [])}
    # READ 目标中不在真实表集合内的 = CTE（或子查询别名，SQLite 以 READ 报告）
    return ref_tables - allowed


def _readonly_authorizer(
    allowed_tables: set[str], cte_names: set[str]
):
    """构造只读 authorizer：SQLite 执行前的最后一道强制约束。

    - 非 SELECT/READ/RECURSIVE 动作全部拒绝；
    - READ 必须命中授权表或 CTE 名，且不得是内部系统表；
    - 函数按白名单放行，未登记函数一律拒绝；
    - 不允许跨数据库访问（dbname 必须是 main）。
    """
    readable = set(allowed_tables) | set(cte_names)

    def authorizer(
        action: int, arg1: str | None, arg2: str | None, dbname: str | None, source: str | None
    ) -> int:
        if action == sqlite3.SQLITE_FUNCTION:
            func = (arg2 or "").lower()
            if func not in _ALLOWED_FUNCTIONS:
                return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK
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
    params: tuple[Any, ...] | dict[str, Any] = (),
    max_rows: int = DEFAULT_MAX_ROWS,
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
) -> QueryResult:
    """在 SQLite 上执行只读 SELECT，带行数上限、超时与 authorizer 约束。

    这是 SQL Agent 真正执行 SQL 的唯一入口——v1 手写 SQL、LLM 生成的 SQL、
    规则化业务分析都走同一个函数。

    - max_rows：最多取回这么多行，超出则截断并置 truncated=True
    - timeout_seconds：通过 progress_handler 中断长查询，抛 QueryTimeoutError

    超时只覆盖 SQL 执行阶段（conn.execute + fetchmany），不覆盖前置校验。
    调用方如需控制整体耗时，应在外层设置自己的超时。
    """
    max_rows, timeout_seconds = _validated_limits(max_rows, timeout_seconds)
    conn = get_connection()
    try:
        # ---- 前置诊断（不含业务语义，执行器底座用）----
        report = validate_sql(sql, conn=conn, strict_business=False)
        if not report.passed:
            raise UnsafeQueryError(report.error_message())

        # ---- fail-closed：无法确认表清单时拒绝执行 ----
        allowed = _allowed_table_names(conn)
        if allowed is None:
            raise UnsafeQueryError("无法读取数据库表清单，按 fail-closed 策略拒绝执行")

        # ---- 用 EXPLAIN authorizer 收集的真实引用识别 CTE 名 ----
        references = analyze_sql_references(sql, conn=conn)
        if references is None:
            # EXPLAIN 失败说明 SQL 有结构性问题；validate_sql 通常已拦截，
            # 但如果走到这里，fail-closed。
            raise UnsafeQueryError("无法解析 SQL 引用，拒绝执行")
        cte_names = _identify_cte_names(references, allowed)

        conn.set_authorizer(_readonly_authorizer(allowed, cte_names))

        # ---- SQL 执行阶段（超时只覆盖这一段）----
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
        except sqlite3.ProgrammingError as e:
            # 缺少/多余参数、参数类型不支持等绑定错误必须显式暴露，
            # 不能让校验阶段与执行阶段对参数数量产生不同理解。
            raise ValueError(f"SQL 参数绑定失败：{e}") from e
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
    """返回 daily_metrics 表的列信息，供前端展示 / LLM 了解可查字段。

    这是系统内部元数据读取，使用独立连接、不走用户 SQL 的 authorizer。
    用户提交的 SQL 不允许执行 PRAGMA（由 authorizer 拦截）。
    """
    conn = get_connection()
    try:
        rows = conn.execute("PRAGMA table_info(daily_metrics)").fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()
