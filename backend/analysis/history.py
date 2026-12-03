from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from backend.database.connection import get_connection

"""分析任务历史：把每次 SQL 查询 / 经营诊断落库，可回看、可追踪。

与 execute_query 的只读约束分开——历史写入走独立的写连接（get_connection），
不经过 SQL Agent 的只读入口，因为这是系统自身的记录，不属于「用户数据查询」。
"""

_TABLE = "analysis_history"
# 单条历史的结果 JSON 上限：超过后只保留摘要，避免把整页数据反复写库。
_MAX_RESULT_CHARS = 100_000
_RESULT_PREVIEW_CHARS = 2_000


def _encode_result(result: Any) -> str | None:
    """区分「没有结果」（None）与「结果为空」（{} / []），并限制体积。"""
    if result is None:
        return None
    text = json.dumps(result, ensure_ascii=False)
    if len(text) <= _MAX_RESULT_CHARS:
        return text
    summary: dict[str, Any] = {
        "truncated": True,
        "original_chars": len(text),
        "preview": text[:_RESULT_PREVIEW_CHARS],
    }
    if isinstance(result, dict):
        summary["keys"] = list(result.keys())
        for key in ("task_id", "status", "row_count", "report_id", "title", "answer"):
            if key in result:
                summary[key] = result[key]
    return json.dumps(summary, ensure_ascii=False)


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _ensure_table(conn) -> None:
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {_TABLE} (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id       TEXT,
            kind          TEXT NOT NULL,
            mode          TEXT,
            question      TEXT,
            metric        TEXT,
            sql           TEXT,
            answer        TEXT,
            result_json   TEXT,
            latency_ms    REAL,
            input_tokens  INTEGER,
            output_tokens INTEGER,
            created_at    TEXT NOT NULL
        )
        """
    )
    # 兼容已存在的开发库：老表没有 task_id 时补列，不丢历史数据。
    columns = {row["name"] for row in conn.execute(f"PRAGMA table_info({_TABLE})")}
    if "task_id" not in columns:
        conn.execute(f"ALTER TABLE {_TABLE} ADD COLUMN task_id TEXT")


def record_history(entry: dict[str, Any]) -> int:
    """写入一条分析历史，返回自增 id。"""
    conn = get_connection()
    try:
        _ensure_table(conn)
        cur = conn.execute(
            f"""
            INSERT INTO {_TABLE}
                (task_id, kind, mode, question, metric, sql, answer, result_json,
                 latency_ms, input_tokens, output_tokens, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                entry.get("task_id"),
                entry.get("kind", "analysis"),
                entry.get("mode"),
                entry.get("question"),
                entry.get("metric"),
                entry.get("sql"),
                entry.get("answer"),
                _encode_result(entry.get("result")),
                entry.get("latency_ms"),
                entry.get("input_tokens"),
                entry.get("output_tokens"),
                _now(),
            ),
        )
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()


def list_history(limit: int = 50) -> list[dict[str, Any]]:
    """按时间倒序返回历史（result_json 解析回 dict）。"""
    conn = get_connection()
    try:
        _ensure_table(conn)
        rows = conn.execute(
            f"SELECT * FROM {_TABLE} ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        out = []
        for r in rows:
            item = dict(r)
            item["result"] = json.loads(item["result_json"]) if item["result_json"] else None
            item.pop("result_json", None)
            out.append(item)
        return out
    finally:
        conn.close()


def get_history(history_id: int) -> dict[str, Any] | None:
    conn = get_connection()
    try:
        _ensure_table(conn)
        row = conn.execute(f"SELECT * FROM {_TABLE} WHERE id = ?", (history_id,)).fetchone()
        if not row:
            return None
        item = dict(row)
        item["result"] = json.loads(item["result_json"]) if item["result_json"] else None
        item.pop("result_json", None)
        return item
    finally:
        conn.close()


def clear_history() -> int:
    """清空历史，返回删除条数。"""
    conn = get_connection()
    try:
        _ensure_table(conn)
        n = conn.execute(f"SELECT COUNT(*) FROM {_TABLE}").fetchone()[0]
        conn.execute(f"DELETE FROM {_TABLE}")
        conn.commit()
        return int(n)
    finally:
        conn.close()
