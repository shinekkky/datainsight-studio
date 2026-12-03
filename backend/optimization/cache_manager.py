from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime, timedelta
from typing import Any, Callable

from backend.database.connection import get_connection
from backend.validators.sql_validator import extract_tables

"""缓存管理（模块三 · 优化三）。

两类缓存：
- Schema Cache：缓存「问题 → 检索到的表结构 / 术语 / 口径上下文」，避免
  同一问题反复扫描 sqlite_master。
- Query Cache：相同 SQL + 相同参数 + 相同数据版本直接复用结果。

失效策略不是「过一段时间就当新的」，而是数据版本：
表结构 SQL + 行数 + 主键上界 + 时间列最大值 的指纹。
数据 append / delete / 结构变化 / 时间列更新都会导致版本变化，缓存自动失效。
原地 UPDATE 且没有时间列的场景无法由指纹发现，需要调用 invalidate_all()
（数据上传 / 导入流程会主动调用）。

缓存命中与未命中分开记录到 cache_events，避免把「缓存返回」误写成
「模型 token 下降」——两者是不同来源的节省，必须分开统计。
"""

_QUERY_CACHE: dict[str, dict[str, Any]] = {}
_SCHEMA_CACHE: dict[str, tuple[float, str, Any]] = {}
_STATS = {"query_hit": 0, "query_miss": 0, "schema_hit": 0, "schema_miss": 0}
_QUERY_TTL_SECONDS = 300
_SCHEMA_TTL_SECONDS = 600
_EVENTS_TABLE = "cache_events"

_TIME_COLUMNS = ("updated_at", "created_at", "date", "order_date", "event_time", "paid_at")


def _ensure_events_table(conn) -> None:
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {_EVENTS_TABLE} (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            kind       TEXT NOT NULL,
            outcome    TEXT NOT NULL,
            cache_key  TEXT,
            created_at TEXT NOT NULL
        )
        """
    )


def _record_event(kind: str, outcome: str, cache_key: str | None = None) -> None:
    try:
        conn = get_connection()
        try:
            _ensure_events_table(conn)
            conn.execute(
                f"INSERT INTO {_EVENTS_TABLE} (kind, outcome, cache_key, created_at) VALUES (?, ?, ?, ?)",
                (kind, outcome, cache_key, datetime.now().isoformat(timespec="seconds")),
            )
            conn.commit()
        finally:
            conn.close()
    except Exception:  # noqa: BLE001 - 观测失败不影响缓存本身
        pass


def _objects(conn) -> dict[str, str]:
    return {
        r["name"]: r["type"]
        for r in conn.execute(
            "SELECT name, type FROM sqlite_master WHERE type IN ('table', 'view') "
            "AND name NOT LIKE 'sqlite_%'"
        ).fetchall()
    }


def _fingerprint(conn, name: str, obj_type: str) -> str:
    try:
        count = conn.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
    except Exception:  # noqa: BLE001
        return f"{name}:missing"
    parts = [name, obj_type, str(count)]
    schema = conn.execute(
        "SELECT sql FROM sqlite_master WHERE name = ?", (name,)
    ).fetchone()
    if schema and schema[0]:
        parts.append(hashlib.sha1(str(schema[0]).encode("utf-8")).hexdigest()[:8])
    if obj_type == "table":
        try:
            columns = {
                r["name"] for r in conn.execute(f'PRAGMA table_info("{name}")').fetchall()
            }
            for column in _TIME_COLUMNS:
                if column in columns:
                    value = conn.execute(
                        f'SELECT MAX("{column}") FROM "{name}"'
                    ).fetchone()[0]
                    parts.append(f"{column}={value}")
                    break
        except Exception:  # noqa: BLE001
            pass
    return "|".join(parts)


def data_version(tables: list[str] | str | None = None) -> str:
    """业务数据版本指纹；tables 为空时覆盖全部表。"""
    conn = get_connection()
    try:
        objects = _objects(conn)
        if isinstance(tables, str):
            tables = [tables]
        names = list(tables) if tables else sorted(objects)
        parts = [
            _fingerprint(conn, name, objects.get(name, "unknown"))
            for name in names
        ]
        return hashlib.sha1("||".join(parts).encode("utf-8")).hexdigest()
    finally:
        conn.close()


def _query_key(sql: str, params: Any) -> str:
    raw = f"{sql}||{json.dumps(params, ensure_ascii=False, default=str)}"
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()


def get_query(sql: str, params: Any = ()) -> dict[str, Any] | None:
    """命中返回缓存值（含 cached=True），否则 None 并记录 miss。"""
    key = _query_key(sql, params)
    entry = _QUERY_CACHE.get(key)
    if entry is None:
        _STATS["query_miss"] += 1
        _record_event("query", "miss", key[:12])
        return None
    if time.time() - entry["ts"] > _QUERY_TTL_SECONDS:
        _QUERY_CACHE.pop(key, None)
        _STATS["query_miss"] += 1
        _record_event("query", "miss", key[:12])
        return None
    if entry["version"] != data_version(entry["tables"]):
        _QUERY_CACHE.pop(key, None)
        _STATS["query_miss"] += 1
        _record_event("query", "invalidated", key[:12])
        return None
    _STATS["query_hit"] += 1
    _record_event("query", "hit", key[:12])
    value = dict(entry["value"])
    value["cached"] = True
    value["cached_at"] = entry["ts"]
    return value


def put_query(
    sql: str,
    params: Any,
    *,
    rows: list[dict[str, Any]],
    truncated: bool = False,
    elapsed_ms: float = 0.0,
) -> None:
    key = _query_key(sql, params)
    tables = extract_tables(sql)
    _QUERY_CACHE[key] = {
        "ts": time.time(),
        "version": data_version(tables),
        "tables": tables,
        "value": {
            "rows": rows,
            "truncated": truncated,
            "elapsed_ms": elapsed_ms,
        },
    }


def get_schema(key: str) -> Any | None:
    entry = _SCHEMA_CACHE.get(key)
    if entry is None:
        _STATS["schema_miss"] += 1
        _record_event("schema", "miss", key[:12])
        return None
    ts, version, value = entry
    if time.time() - ts > _SCHEMA_TTL_SECONDS or version != data_version():
        _SCHEMA_CACHE.pop(key, None)
        _STATS["schema_miss"] += 1
        _record_event("schema", "invalidated", key[:12])
        return None
    _STATS["schema_hit"] += 1
    _record_event("schema", "hit", key[:12])
    return value


def put_schema(key: str, value: Any) -> None:
    _SCHEMA_CACHE[key] = (time.time(), data_version(), value)


def get_or_build_schema(key: str, builder: Callable[[], Any]) -> tuple[Any, bool]:
    cached = get_schema(key)
    if cached is not None:
        return cached, True
    value = builder()
    put_schema(key, value)
    return value, False


def invalidate_all() -> None:
    _QUERY_CACHE.clear()
    _SCHEMA_CACHE.clear()


def clear_cache() -> dict[str, int]:
    n_query = len(_QUERY_CACHE)
    n_schema = len(_SCHEMA_CACHE)
    invalidate_all()
    return {"query_entries": n_query, "schema_entries": n_schema}


def in_memory_stats() -> dict[str, Any]:
    query_total = _STATS["query_hit"] + _STATS["query_miss"]
    schema_total = _STATS["schema_hit"] + _STATS["schema_miss"]
    return {
        **_STATS,
        "query_entries": len(_QUERY_CACHE),
        "schema_entries": len(_SCHEMA_CACHE),
        "query_hit_rate": round(_STATS["query_hit"] / query_total, 4) if query_total else 0.0,
        "schema_hit_rate": round(_STATS["schema_hit"] / schema_total, 4) if schema_total else 0.0,
    }


def cache_report(days: int = 7) -> dict[str, Any]:
    """缓存命中 / 未命中分别统计。"""
    days = max(1, min(90, int(days)))
    since = (datetime.now() - timedelta(days=days)).isoformat(timespec="seconds")
    conn = get_connection()
    try:
        _ensure_events_table(conn)
        rows = [
            dict(r)
            for r in conn.execute(
                f"SELECT kind, outcome, COUNT(*) AS n FROM {_EVENTS_TABLE} "
                f"WHERE created_at >= ? GROUP BY kind, outcome",
                (since,),
            ).fetchall()
        ]
    finally:
        conn.close()

    by_kind: dict[str, dict[str, int]] = {}
    for row in rows:
        item = by_kind.setdefault(row["kind"], {})
        item[row["outcome"]] = int(row["n"])
    summary = []
    for kind, outcomes in sorted(by_kind.items()):
        hits = outcomes.get("hit", 0)
        misses = outcomes.get("miss", 0) + outcomes.get("invalidated", 0)
        total = hits + misses
        summary.append(
            {
                "kind": kind,
                "hits": hits,
                "misses": outcomes.get("miss", 0),
                "invalidated": outcomes.get("invalidated", 0),
                "total": total,
                "hit_rate": round(hits / total, 4) if total else 0.0,
            }
        )
    return {
        "window_days": days,
        "by_kind": summary,
        "in_memory": in_memory_stats(),
        "note": "缓存命中与非命中分开统计；命中结果不计入模型 token 节省。",
    }
