from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from backend.database.connection import get_connection

"""Agent 执行 Trace 的持久化（模块二）。

三张表：
- agent_traces      一次分析任务的整体信息（状态、耗时、Token、最终报告）
- agent_trace_steps 每个执行节点的摘要（不存原始数据 / 完整结果集）
- agent_evidence    查询结果与结论之间的证据关系

设计原则：
1. **只存摘要与证据**：step 的输入/输出在写入前已被 PipelineTrace 裁剪到 180 字；
   完整结果集不进 Trace，避免把日志系统变成第二个数据仓库。
2. **与统一任务号关联**：trace.task_id 指向 analysis_tasks，既能从任务找到
   执行链路，也能从链路回到任务 / 历史 / 报告。
3. **可重复写入**：同一 trace_id 重写时先清空旧 steps / evidence，便于重跑与修正。
4. 证据表以 (trace_id, evidence_id) 为主键：EV-001 只在单次任务内唯一，
   全局展示时用 trace_id + 本地 id 共同定位。

这里不展示模型隐藏思维链，只记录可审计的执行事实：调用了什么工具、输入输出
摘要、耗时、是否重试、失败原因。
"""

_TRACES = "agent_traces"
_STEPS = "agent_trace_steps"
_EVIDENCE = "agent_evidence"


def _ensure_tables(conn) -> None:
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {_TRACES} (
            trace_id           TEXT PRIMARY KEY,
            task_id            TEXT,
            user_query         TEXT,
            status             TEXT NOT NULL,
            model              TEXT,
            started_at         TEXT,
            finished_at        TEXT,
            total_duration_ms  REAL,
            total_tokens       INTEGER,
            total_cost         REAL,
            evidence_total     INTEGER,
            evidence_verified  INTEGER,
            final_report       TEXT,
            error_message      TEXT,
            meta_json          TEXT,
            created_at         TEXT NOT NULL
        )
        """
    )
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {_STEPS} (
            step_id        INTEGER PRIMARY KEY AUTOINCREMENT,
            trace_id       TEXT NOT NULL,
            step_index     INTEGER,
            step_name      TEXT NOT NULL,
            status         TEXT NOT NULL,
            input_summary  TEXT,
            output_summary TEXT,
            duration_ms    REAL,
            token_usage    INTEGER,
            retry_count    INTEGER NOT NULL DEFAULT 0,
            error_message  TEXT,
            created_at     TEXT NOT NULL
        )
        """
    )
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {_EVIDENCE} (
            evidence_id         TEXT NOT NULL,
            trace_id            TEXT NOT NULL,
            step_id             INTEGER,
            evidence_type       TEXT,
            source_query        TEXT,
            query_hash          TEXT,
            result_summary      TEXT,
            observed_value      REAL,
            baseline_value      REAL,
            metric              TEXT,
            time_range_json     TEXT,
            dimensions_json     TEXT,
            filters_json        TEXT,
            schema_version      INTEGER,
            field_values_json   TEXT,
            field_value_lists_json TEXT,
            numbers_json        TEXT,
            verification_status TEXT,
            created_at          TEXT NOT NULL,
            PRIMARY KEY (trace_id, evidence_id)
        )
        """
    )
    # 兼容已存在的开发库：补齐证据上下文列。
    evidence_columns = {
        row["name"] for row in conn.execute(f"PRAGMA table_info({_EVIDENCE})")
    }
    for column, ddl in (
        ("metric", "TEXT"),
        ("query_hash", "TEXT"),
        ("time_range_json", "TEXT"),
        ("dimensions_json", "TEXT"),
        ("filters_json", "TEXT"),
        ("schema_version", "INTEGER"),
        ("field_values_json", "TEXT"),
        ("field_value_lists_json", "TEXT"),
        ("numbers_json", "TEXT"),
    ):
        if column not in evidence_columns:
            conn.execute(f"ALTER TABLE {_EVIDENCE} ADD COLUMN {column} {ddl}")
    conn.execute(
        f"CREATE INDEX IF NOT EXISTS idx_{_TRACES}_created ON {_TRACES}(created_at DESC)"
    )
    conn.execute(
        f"CREATE INDEX IF NOT EXISTS idx_{_TRACES}_task ON {_TRACES}(task_id)"
    )
    conn.execute(
        f"CREATE INDEX IF NOT EXISTS idx_{_STEPS}_trace ON {_STEPS}(trace_id, step_index)"
    )
    conn.execute(
        f"CREATE INDEX IF NOT EXISTS idx_{_EVIDENCE}_trace ON {_EVIDENCE}(trace_id)"
    )


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _evidence_status(evidence_id: str, claims: list[dict[str, Any]]) -> str:
    """根据引用该证据的结论，给出 verification_status。

    - verified：所有引用它的「事实结论」都通过了 claim 校验；
    - unverified：至少一条事实结论未通过；
    - referenced_by_recommendation：只被行动建议引用（建议不是事实断言）；
    - unreferenced：没有被任何结论引用。
    """
    refs = [c for c in claims if evidence_id in (c.get("evidence_ids") or [])]
    if not refs:
        return "unreferenced"
    facts = [c for c in refs if c.get("assertion_type", "fact") == "fact"]
    if not facts:
        return "referenced_by_recommendation"
    return "verified" if all(c.get("claim_verified", c.get("verified")) for c in facts) else "unverified"


def save_trace(
    trace: dict[str, Any],
    *,
    task_id: str | None = None,
    model: str | None = None,
    usage: dict[str, Any] | None = None,
    evidence: dict[str, Any] | None = None,
    claims: list[dict[str, Any]] | None = None,
    final_report: str | None = None,
    error: str | None = None,
    cost: float | None = None,
    meta: dict[str, Any] | None = None,
) -> str:
    """把一次 PipelineTrace 写库（幂等）。返回 trace_id。"""
    trace_id = (trace or {}).get("trace_id")
    if not trace_id:
        raise ValueError("trace 缺少 trace_id")

    steps = trace.get("stages") or []
    items = (evidence or {}).get("items") or []
    claims = claims or []
    tokens = None
    if usage:
        tokens = int(usage.get("input_tokens") or 0) + int(usage.get("output_tokens") or 0)
    statuses = [_evidence_status(item.get("evidence_id"), claims) for item in items]
    verified = sum(1 for status in statuses if status == "verified")

    conn = get_connection()
    try:
        _ensure_tables(conn)
        conn.execute(f"DELETE FROM {_STEPS} WHERE trace_id = ?", (trace_id,))
        conn.execute(f"DELETE FROM {_EVIDENCE} WHERE trace_id = ?", (trace_id,))
        conn.execute(
            f"""
            INSERT OR REPLACE INTO {_TRACES}
                (trace_id, task_id, user_query, status, model, started_at, finished_at,
                 total_duration_ms, total_tokens, total_cost, evidence_total,
                 evidence_verified, final_report, error_message, meta_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                trace_id,
                task_id,
                trace.get("question"),
                trace.get("status") or "unknown",
                model,
                trace.get("started_at"),
                trace.get("finished_at"),
                trace.get("total_duration_ms"),
                tokens,
                cost,
                len(items),
                verified if claims else None,
                final_report,
                error,
                json.dumps(meta or {}, ensure_ascii=False),
                _now(),
            ),
        )

        # step_index → 数据库 step_id，供证据关联到具体执行节点
        step_ids: dict[int, int] = {}
        for step in steps:
            cur = conn.execute(
                f"""
                INSERT INTO {_STEPS}
                    (trace_id, step_index, step_name, status, input_summary,
                     output_summary, duration_ms, token_usage, retry_count,
                     error_message, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    trace_id,
                    step.get("step_index"),
                    step.get("node_name") or "unknown",
                    step.get("status") or "unknown",
                    step.get("input_summary"),
                    step.get("output_summary"),
                    step.get("duration_ms"),
                    step.get("token_usage"),
                    step.get("retry_count") or 0,
                    step.get("error_message"),
                    _now(),
                ),
            )
            if step.get("step_index") is not None:
                step_ids[int(step["step_index"])] = int(cur.lastrowid)

        # 证据按执行顺序关联到 sql_execution 节点；规则化报告没有 SQL 节点，
        # 退回到 analysis_execution，保证证据至少能定位到产生它的分析步骤。
        execution_step_ids = [
            step_ids[s["step_index"]]
            for s in steps
            if s.get("node_name") == "sql_execution" and s.get("step_index") in step_ids
        ]
        if not execution_step_ids:
            execution_step_ids = [
                step_ids[s["step_index"]]
                for s in steps
                if s.get("node_name") == "analysis_execution"
                and s.get("step_index") in step_ids
            ][:1]
        for i, item in enumerate(items):
            step_id = execution_step_ids[i] if i < len(execution_step_ids) else None
            verification = statuses[i] if i < len(statuses) else "unreferenced"
            conn.execute(
                f"""
                INSERT INTO {_EVIDENCE}
                    (evidence_id, trace_id, step_id, evidence_type, source_query,
                     query_hash, result_summary, observed_value, baseline_value, metric,
                     time_range_json, dimensions_json, filters_json, schema_version,
                     field_values_json, field_value_lists_json, numbers_json,
                     verification_status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item.get("evidence_id"),
                    trace_id,
                    step_id,
                    item.get("evidence_type") or "sql_result",
                    item.get("query"),
                    item.get("query_hash"),
                    item.get("result_summary"),
                    item.get("observed_value"),
                    item.get("baseline_value"),
                    item.get("metric"),
                    json.dumps(item.get("time_range"), ensure_ascii=False)
                    if item.get("time_range") is not None
                    else None,
                    json.dumps(item.get("dimensions") or [], ensure_ascii=False),
                    json.dumps(item.get("filters") or {}, ensure_ascii=False),
                    item.get("schema_version"),
                    json.dumps(item.get("field_values") or {}, ensure_ascii=False),
                    json.dumps(item.get("field_value_lists") or {}, ensure_ascii=False),
                    json.dumps(item.get("numbers") or [], ensure_ascii=False),
                    verification,
                    _now(),
                ),
            )
        conn.commit()
        return trace_id
    finally:
        conn.close()


def _trace_row(row) -> dict[str, Any]:
    item = dict(row)
    item["meta"] = json.loads(item.pop("meta_json")) if item.get("meta_json") else {}
    return item


def _evidence_row(row) -> dict[str, Any]:
    """把证据上下文 JSON 解析回结构，便于恢复后重新校验。"""
    item = dict(row)
    for column, target, default in (
        ("time_range_json", "time_range", None),
        ("dimensions_json", "dimensions", []),
        ("filters_json", "filters", {}),
        ("field_values_json", "field_values", {}),
        ("field_value_lists_json", "field_value_lists", {}),
        ("numbers_json", "numbers", []),
    ):
        raw = item.pop(column, None)
        if raw in (None, ""):
            item[target] = default
        else:
            try:
                item[target] = json.loads(raw)
            except (TypeError, ValueError):
                item[target] = default
    return item


def get_trace(trace_id: str) -> dict[str, Any] | None:
    conn = get_connection()
    try:
        _ensure_tables(conn)
        row = conn.execute(
            f"SELECT * FROM {_TRACES} WHERE trace_id = ?", (trace_id,)
        ).fetchone()
        if row is None:
            return None
        trace = _trace_row(row)
        steps = [
            dict(r)
            for r in conn.execute(
                f"SELECT * FROM {_STEPS} WHERE trace_id = ? ORDER BY step_index, step_id",
                (trace_id,),
            ).fetchall()
        ]
        evidence = [
            _evidence_row(r)
            for r in conn.execute(
                f"SELECT * FROM {_EVIDENCE} WHERE trace_id = ? ORDER BY evidence_id",
                (trace_id,),
            ).fetchall()
        ]
        trace["steps"] = steps
        trace["evidence"] = evidence
        return trace
    finally:
        conn.close()


def list_traces(limit: int = 50, status: str | None = None) -> list[dict[str, Any]]:
    limit = max(1, min(200, int(limit)))
    conn = get_connection()
    try:
        _ensure_tables(conn)
        if status:
            rows = conn.execute(
                f"SELECT * FROM {_TRACES} WHERE status = ? ORDER BY created_at DESC LIMIT ?",
                (status, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                f"SELECT * FROM {_TRACES} ORDER BY created_at DESC LIMIT ?", (limit,)
            ).fetchall()
        return [_trace_row(r) for r in rows]
    finally:
        conn.close()


def delete_trace(trace_id: str) -> bool:
    conn = get_connection()
    try:
        _ensure_tables(conn)
        found = conn.execute(
            f"SELECT 1 FROM {_TRACES} WHERE trace_id = ?", (trace_id,)
        ).fetchone()
        if not found:
            return False
        conn.execute(f"DELETE FROM {_STEPS} WHERE trace_id = ?", (trace_id,))
        conn.execute(f"DELETE FROM {_EVIDENCE} WHERE trace_id = ?", (trace_id,))
        conn.execute(f"DELETE FROM {_TRACES} WHERE trace_id = ?", (trace_id,))
        conn.commit()
        return True
    finally:
        conn.close()


def clear_traces() -> int:
    conn = get_connection()
    try:
        _ensure_tables(conn)
        n = conn.execute(f"SELECT COUNT(*) FROM {_TRACES}").fetchone()[0]
        conn.execute(f"DELETE FROM {_STEPS}")
        conn.execute(f"DELETE FROM {_EVIDENCE}")
        conn.execute(f"DELETE FROM {_TRACES}")
        conn.commit()
        return int(n)
    finally:
        conn.close()


def trace_summary(days: int = 7) -> dict[str, Any]:
    """Trace 看板摘要：成功率、平均耗时、失败节点分布、Token 总量。"""
    from datetime import timedelta

    since = (datetime.now() - timedelta(days=max(1, int(days)))).isoformat(timespec="seconds")
    conn = get_connection()
    try:
        _ensure_tables(conn)
        rows = [
            dict(r)
            for r in conn.execute(
                f"SELECT * FROM {_TRACES} WHERE created_at >= ? ORDER BY created_at DESC",
                (since,),
            ).fetchall()
        ]
        failed_nodes = [
            dict(r)
            for r in conn.execute(
                f"""
                SELECT step_name, COUNT(*) AS n
                  FROM {_STEPS}
                 WHERE status = 'failed'
                 GROUP BY step_name
                 ORDER BY n DESC
                """,
            ).fetchall()
        ]
    finally:
        conn.close()

    total = len(rows)
    success = sum(1 for r in rows if r["status"] == "success")
    durations = [float(r["total_duration_ms"]) for r in rows if r.get("total_duration_ms") is not None]
    tokens = [int(r["total_tokens"]) for r in rows if r.get("total_tokens") is not None]
    return {
        "window_days": days,
        "has_data": total > 0,
        "total": total,
        "success": success,
        "failed": sum(1 for r in rows if r["status"] == "failed"),
        "success_rate": round(success / total, 4) if total else None,
        "avg_duration_ms": round(sum(durations) / len(durations), 1) if durations else None,
        "total_tokens": sum(tokens) if tokens else None,
        "avg_tokens": round(sum(tokens) / len(tokens), 1) if tokens else None,
        "failed_nodes": failed_nodes,
    }
