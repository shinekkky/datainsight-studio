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


def _ensure_table(conn) -> None:
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {_TABLE} (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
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


def record_history(entry: dict[str, Any]) -> int:
    """写入一条分析历史，返回自增 id。"""
    conn = get_connection()
    try:
        _ensure_table(conn)
        cur = conn.execute(
            f"""
            INSERT INTO {_TABLE}
                (kind, mode, question, metric, sql, answer, result_json,
                 latency_ms, input_tokens, output_tokens, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                entry.get("kind", "analysis"),
                entry.get("mode"),
                entry.get("question"),
                entry.get("metric"),
                entry.get("sql"),
                entry.get("answer"),
                json.dumps(entry.get("result", {}), ensure_ascii=False) if entry.get("result") else None,
                entry.get("latency_ms"),
                entry.get("input_tokens"),
                entry.get("output_tokens"),
                datetime.now().isoformat(timespec="seconds"),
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
