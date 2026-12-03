from __future__ import annotations

import json
import math
import secrets
from datetime import datetime, timedelta
from typing import Any

from backend.database.connection import get_connection

"""统一分析任务实体。

一次用户发起的查询 / 异动诊断 / 漏斗 / 留存 / 分层 / A/B 实验 / 报告生成，
都会先创建一条 analysis_tasks 记录，再把同一个 task_id 写入 analysis_history
与 reports。这样「任务」不再只是报告里的一个时间戳字符串，而是可以跨模块
追溯的真实记录：

    analysis_tasks (1) ── (0..1) analysis_history
                     └── (0..1) reports

任务号格式：AN-YYYYMMDD-HHMMSS-XXXX（XXXX 为随机段，避免同一秒冲突）。
"""

_TABLE = "analysis_tasks"
TASK_ID_PREFIX = "AN-"

# running 之外的状态都是终态。success 与 completed 等价（保留 success 以兼容旧数据）。
TERMINAL_STATUSES = frozenset(
    {
        "success",
        "completed",
        "failed",
        "timeout",
        "cancelled",
        "needs_clarification",
        "insufficient_data",
        "unsupported",
    }
)
_RUNNING_STATUSES = frozenset({"created", "running"})


def new_task_id() -> str:
    now = datetime.now()
    return f"{TASK_ID_PREFIX}{now:%Y%m%d-%H%M%S}-{secrets.token_hex(2).upper()}"


def _ensure_table(conn) -> None:
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {_TABLE} (
            task_id        TEXT PRIMARY KEY,
            parent_task_id TEXT,
            kind           TEXT NOT NULL,
            module         TEXT NOT NULL,
            mode           TEXT,
            question       TEXT,
            metric         TEXT,
            params_json    TEXT,
            status         TEXT NOT NULL DEFAULT 'running',
            error          TEXT,
            result_json    TEXT,
            history_id     INTEGER,
            report_id      INTEGER,
            trace_id       TEXT,
            created_at     TEXT NOT NULL,
            finished_at    TEXT,
            duration_ms    REAL
        )
        """
    )
    # 兼容已存在的开发库：补 trace_id，把任务与执行链路关联起来。
    columns = {row["name"] for row in conn.execute(f"PRAGMA table_info({_TABLE})")}
    if "trace_id" not in columns:
        conn.execute(f"ALTER TABLE {_TABLE} ADD COLUMN trace_id TEXT")
    conn.execute(
        f"CREATE INDEX IF NOT EXISTS idx_{_TABLE}_created "
        f"ON {_TABLE}(created_at DESC)"
    )
    conn.execute(
        f"CREATE INDEX IF NOT EXISTS idx_{_TABLE}_kind "
        f"ON {_TABLE}(kind, created_at DESC)"
    )


def start_task(
    kind: str,
    module: str,
    *,
    mode: str | None = None,
    question: str | None = None,
    metric: str | None = None,
    params: dict[str, Any] | None = None,
    parent_task_id: str | None = None,
) -> str:
    """创建一个 running 状态的任务，返回 task_id。

    parent_task_id 表示「由某个父任务派生的子任务」（例如从一次诊断任务
    发起报告生成）。它是业务追溯关系，不做级联删除；为空表示顶层任务。
    created → running 被视为瞬时转换，创建时直接进入 running，避免留下
    永远没有执行者的 created 记录。
    """
    task_id = new_task_id()
    conn = get_connection()
    try:
        _ensure_table(conn)
        conn.execute(
            f"""
            INSERT INTO {_TABLE}
                (task_id, parent_task_id, kind, module, mode, question, metric,
                 params_json, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'running', ?)
            """,
            (
                task_id,
                parent_task_id,
                kind,
                module,
                mode,
                question,
                metric,
                json.dumps(params, ensure_ascii=False) if params else None,
                datetime.now().isoformat(timespec="seconds"),
            ),
        )
        conn.commit()
        return task_id
    finally:
        conn.close()


def finish_task(
    task_id: str,
    status: str = "success",
    *,
    result: dict[str, Any] | None = None,
    error: str | None = None,
    duration_ms: float | None = None,
    conn=None,
) -> bool:
    """把任务置为最终状态（原子条件更新，防止并发竞态）。

    规则：
    - task_id 必须真实存在，否则返回 False；
    - 只允许合法终态；
    - 已经是终态的任务不会被重复 finish 覆盖（原子 WHERE status='running'）；
    - conn 由调用方传入时复用同一事务，不在这里 commit / close。
    """
    if status not in TERMINAL_STATUSES:
        raise ValueError(f"非法的任务终态：{status}")
    # 校验 duration_ms（6.6）
    if duration_ms is not None:
        duration_ms = float(duration_ms)
        if not math.isfinite(duration_ms) or duration_ms < 0:
            raise ValueError("duration_ms 必须是非负有限数值")
    owned = conn is None
    if owned:
        conn = get_connection()
    try:
        _ensure_table(conn)
        # 原子条件更新：只更新 running 状态的任务，防止并发覆盖（6.1）
        cur = conn.execute(
            f"""
            UPDATE {_TABLE}
               SET status = ?, result_json = ?, error = ?, duration_ms = ?, finished_at = ?
             WHERE task_id = ? AND status NOT IN ({_terminal_placeholders()})
            """,
            (
                status,
                json.dumps(result, ensure_ascii=False) if result is not None else None,
                error,
                duration_ms,
                datetime.now().isoformat(timespec="seconds"),
                task_id,
            )
            + tuple(TERMINAL_STATUSES),
        )
        if owned:
            conn.commit()
        return cur.rowcount > 0
    finally:
        if owned:
            conn.close()


def _terminal_placeholders() -> str:
    """生成终态占位符列表，用于 NOT IN 子句。"""
    return ",".join("?" for _ in TERMINAL_STATUSES)


def attach_history(task_id: str, history_id: int) -> None:
    _attach(task_id, "history_id", history_id)


def attach_report(task_id: str, report_id: int, *, conn=None) -> None:
    _attach(task_id, "report_id", report_id, conn=conn)


def attach_trace(task_id: str, trace_id: str) -> None:
    """把统一任务号与执行 Trace 关联；Trace 是过程，任务号是业务实体。"""
    _attach(task_id, "trace_id", trace_id)


def _attach(task_id: str, column: str, value: Any, *, conn=None) -> None:
    """关联 task_id 与 history/report/trace。

    保护策略（6.3）：
    - 同一个 ID 重复绑定：允许幂等；
    - 不同 ID 再次绑定：拒绝（防止覆盖）；
    - task 不存在：拒绝。
    """
    if column not in {"history_id", "report_id", "trace_id"}:
        raise ValueError(f"不支持的关联字段：{column}")
    owned = conn is None
    if owned:
        conn = get_connection()
    try:
        _ensure_table(conn)
        row = conn.execute(
            f"SELECT {column} FROM {_TABLE} WHERE task_id = ?", (task_id,)
        ).fetchone()
        if row is None:
            raise ValueError(f"任务 {task_id} 不存在，无法关联 {column}")
        current = row[0] if not hasattr(row, "keys") else row[column]
        if current is not None and current != value:
            raise ValueError(
                f"任务 {task_id} 已关联 {column}={current}，"
                f"不能覆盖为 {value}（如需更换请走独立修正逻辑）"
            )
        conn.execute(
            f"UPDATE {_TABLE} SET {column} = ? WHERE task_id = ?", (value, task_id)
        )
        if owned:
            conn.commit()
    finally:
        if owned:
            conn.close()


def reap_stale_tasks(max_running_minutes: int = 30) -> int:
    """把长期停留在 running 的任务标记为 timeout，避免永久 running。

    超时回收会计算从创建到现在的耗时并写入 duration_ms（6.2）。
    默认 30 分钟；分析任务正常远小于这个时长。
    """
    if max_running_minutes < 1:
        raise ValueError("max_running_minutes 必须 >= 1")
    cutoff = (datetime.now() - timedelta(minutes=max_running_minutes)).isoformat(
        timespec="seconds"
    )
    now = datetime.now().isoformat(timespec="seconds")
    conn = get_connection()
    try:
        _ensure_table(conn)
        # 先查出要回收的任务，计算 duration_ms
        stale = conn.execute(
            f"SELECT task_id, created_at FROM {_TABLE} WHERE status = 'running' AND created_at < ?",
            (cutoff,),
        ).fetchall()
        for row in stale:
            task_id = row["task_id"]
            created = row["created_at"]
            try:
                created_dt = datetime.fromisoformat(created)
                duration = (datetime.now() - created_dt).total_seconds() * 1000
            except (ValueError, TypeError):
                duration = None
            conn.execute(
                f"""
                UPDATE {_TABLE}
                   SET status = 'timeout',
                       error = COALESCE(error, '任务超过运行时限未结束，已自动标记为 timeout'),
                       finished_at = ?,
                       duration_ms = ?
                 WHERE task_id = ? AND status = 'running'
                """,
                (now, duration, task_id),
            )
        conn.commit()
        return len(stale)
    finally:
        conn.close()


def _row_to_dict(row) -> dict[str, Any]:
    item = dict(row)
    # JSON 损坏时不应让整个列表查询失败（6.6）
    params_raw = item.pop("params_json", None)
    try:
        item["params"] = json.loads(params_raw) if params_raw else None
    except (json.JSONDecodeError, TypeError):
        item["params"] = None
    result_raw = item.pop("result_json", None)
    try:
        item["result"] = json.loads(result_raw) if result_raw else None
    except (json.JSONDecodeError, TypeError):
        item["result"] = None
    return item


def get_task(task_id: str) -> dict[str, Any] | None:
    conn = get_connection()
    try:
        _ensure_table(conn)
        row = conn.execute(
            f"SELECT * FROM {_TABLE} WHERE task_id = ?", (task_id,)
        ).fetchone()
        return _row_to_dict(row) if row else None
    finally:
        conn.close()


def list_tasks(limit: int = 50, kind: str | None = None) -> list[dict[str, Any]]:
    # limit 校验（6.5）
    limit = max(1, min(500, int(limit)))
    # 列表接口顺带回收长期 running 的任务，避免 UI 永远显示「运行中」。
    reap_stale_tasks()
    conn = get_connection()
    try:
        _ensure_table(conn)
        if kind:
            rows = conn.execute(
                f"SELECT * FROM {_TABLE} WHERE kind = ? ORDER BY created_at DESC, rowid DESC LIMIT ?",
                (kind, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                f"SELECT * FROM {_TABLE} ORDER BY created_at DESC, rowid DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [_row_to_dict(r) for r in rows]
    finally:
        conn.close()


def clear_tasks() -> int:
    conn = get_connection()
    try:
        _ensure_table(conn)
        n = conn.execute(f"SELECT COUNT(*) FROM {_TABLE}").fetchone()[0]
        conn.execute(f"DELETE FROM {_TABLE}")
        conn.commit()
        return int(n)
    finally:
        conn.close()
