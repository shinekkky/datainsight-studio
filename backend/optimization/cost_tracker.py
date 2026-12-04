from __future__ import annotations

import math
from datetime import datetime, timedelta
from typing import Any

from backend.database.connection import get_connection
from backend.optimization.model_pricing import PricingConfig, load_pricing

"""模型调用成本记录与聚合（模块三 · 3.1）。

每次模型调用落一行 model_calls：模型、输入/输出/缓存命中 token、延迟、
估算成本、价格来源（含 demo 标记）。成本按调用时的配置计算并冻结，
后续改价格不会追溯修改历史成本。

聚合口径：
- 平均每次分析 = 按 trace_id 去重的 token / 成本
- 缓存命中 token 单独展示，不混入「节省的 prompt token」
- 未配置价格的调用单列，不用 0 或默认价掩盖未知成本
"""

_TABLE = "model_calls"


def _ensure_table(conn) -> None:
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {_TABLE} (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            trace_id          TEXT,
            task_id           TEXT,
            stage             TEXT,
            model             TEXT,
            input_tokens      INTEGER NOT NULL DEFAULT 0,
            output_tokens     INTEGER NOT NULL DEFAULT 0,
            cache_read_tokens INTEGER NOT NULL DEFAULT 0,
            latency_ms        REAL,
            estimated_cost    REAL,
            currency          TEXT,
            price_source      TEXT,
            pricing_version   TEXT,
            used_default_price INTEGER NOT NULL DEFAULT 0,
            usage_source      TEXT NOT NULL DEFAULT 'api',
            is_demo_price     INTEGER NOT NULL DEFAULT 0,
            created_at        TEXT NOT NULL
        )
        """
    )
    # 兼容已存在的开发库：补齐口径字段。
    columns = {row["name"] for row in conn.execute(f"PRAGMA table_info({_TABLE})")}
    for column, ddl in (
        ("pricing_version", "TEXT"),
        ("used_default_price", "INTEGER NOT NULL DEFAULT 0"),
        ("usage_source", "TEXT NOT NULL DEFAULT 'api'"),
    ):
        if column not in columns:
            conn.execute(f"ALTER TABLE {_TABLE} ADD COLUMN {column} {ddl}")
    conn.execute(
        f"CREATE INDEX IF NOT EXISTS idx_{_TABLE}_created ON {_TABLE}(created_at DESC)"
    )
    conn.execute(
        f"CREATE INDEX IF NOT EXISTS idx_{_TABLE}_trace ON {_TABLE}(trace_id)"
    )


def _token_count(value: Any, field: str) -> int:
    if value is None:
        return 0
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{field} 必须是整数")
    number = float(value)
    if not math.isfinite(number) or number < 0 or number != int(number):
        raise ValueError(f"{field} 必须是非负整数")
    return int(number)


def record_call(
    *,
    trace_id: str | None,
    model: str | None,
    usage: dict[str, Any] | None,
    latency_ms: float | None = None,
    task_id: str | None = None,
    stage: str = "llm_call",
    pricing: PricingConfig | None = None,
    usage_source: str = "api",
) -> dict[str, Any]:
    """记录一次模型调用，返回含估算成本的字典。

    usage_source: api（模型 API 返回的真实 usage）/ estimated（字符数等估算）
    / missing（未取得 usage）。三者不能混为「真实 Token」。
    """
    if usage_source not in {"api", "estimated", "missing"}:
        raise ValueError("usage_source 必须是 api / estimated / missing")
    usage = usage or {}
    input_tokens = _token_count(usage.get("input_tokens"), "input_tokens")
    output_tokens = _token_count(usage.get("output_tokens"), "output_tokens")
    cache_read = _token_count(
        usage.get("cache_read_input_tokens"), "cache_read_input_tokens"
    )
    config = pricing or load_pricing()
    estimate = config.estimate(model, input_tokens, output_tokens, cache_read)
    if usage_source == "missing":
        # 没有 API usage 时不能把 0 token 当成真实调用成本。
        estimate = {
            **estimate,
            "cost": None,
            "price_source": "missing_usage",
            "reason": "未取得模型 API usage，成本不可计算",
        }

    conn = get_connection()
    try:
        _ensure_table(conn)
        conn.execute(
            f"""
            INSERT INTO {_TABLE}
                (trace_id, task_id, stage, model, input_tokens, output_tokens,
                 cache_read_tokens, latency_ms, estimated_cost, currency,
                 price_source, pricing_version, used_default_price, usage_source,
                 is_demo_price, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                trace_id,
                task_id,
                stage,
                model,
                input_tokens,
                output_tokens,
                cache_read,
                latency_ms,
                estimate.get("cost"),
                estimate.get("currency"),
                estimate.get("price_source"),
                estimate.get("pricing_version"),
                1 if estimate.get("used_default_price") else 0,
                usage_source,
                1 if estimate.get("demo") else 0,
                datetime.now().isoformat(timespec="seconds"),
            ),
        )
        conn.commit()
    finally:
        conn.close()
    return {
        "model": model,
        "usage_source": usage_source,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cache_read_tokens": cache_read,
        "latency_ms": latency_ms,
        **estimate,
    }


def bind_task(trace_id: str, task_id: str) -> None:
    """Trace 落库后，把此前记录的模型调用补上统一任务号。"""
    conn = get_connection()
    try:
        _ensure_table(conn)
        conn.execute(
            f"UPDATE {_TABLE} SET task_id = ? WHERE trace_id = ? AND task_id IS NULL",
            (task_id, trace_id),
        )
        conn.commit()
    finally:
        conn.close()


def cost_report(days: int = 30) -> dict[str, Any]:
    days = max(1, min(365, int(days)))
    since = (datetime.now() - timedelta(days=days)).isoformat(timespec="seconds")
    conn = get_connection()
    try:
        _ensure_table(conn)
        rows = [
            dict(r)
            for r in conn.execute(
                f"SELECT * FROM {_TABLE} WHERE created_at >= ? ORDER BY created_at",
                (since,),
            ).fetchall()
        ]
    finally:
        conn.close()

    def _sum(rows_: list[dict[str, Any]], key: str) -> float:
        return sum(float(r.get(key) or 0) for r in rows_)

    by_model: dict[str, dict[str, Any]] = {}
    for r in rows:
        item = by_model.setdefault(
            r.get("model") or "(unknown)",
            {
                "model": r.get("model") or "(unknown)",
                "calls": 0,
                "input_tokens": 0,
                "output_tokens": 0,
                "cache_read_tokens": 0,
                "estimated_cost": 0.0,
                "unknown_price_calls": 0,
                "demo_price_calls": 0,
            },
        )
        item["calls"] += 1
        item["input_tokens"] += int(r.get("input_tokens") or 0)
        item["output_tokens"] += int(r.get("output_tokens") or 0)
        item["cache_read_tokens"] += int(r.get("cache_read_tokens") or 0)
        if r.get("estimated_cost") is None:
            item["unknown_price_calls"] += 1
        else:
            item["estimated_cost"] += float(r["estimated_cost"])
        if r.get("is_demo_price"):
            item["demo_price_calls"] += 1

    trace_ids = {r["trace_id"] for r in rows if r.get("trace_id")}
    trace_count = len(trace_ids)
    total_input = int(_sum(rows, "input_tokens"))
    total_output = int(_sum(rows, "output_tokens"))
    total_cache = int(_sum(rows, "cache_read_tokens"))
    total_cost = sum(float(r["estimated_cost"]) for r in rows if r.get("estimated_cost") is not None)
    unknown = sum(1 for r in rows if r.get("estimated_cost") is None)
    usage_sources: dict[str, int] = {}
    pricing_versions: set[str] = set()
    default_price_calls = 0
    for r in rows:
        source = str(r.get("usage_source") or "unknown")
        usage_sources[source] = usage_sources.get(source, 0) + 1
        if r.get("pricing_version"):
            pricing_versions.add(str(r["pricing_version"]))
        if r.get("used_default_price"):
            default_price_calls += 1
    cache_denominator = total_input + total_cache

    daily: dict[str, dict[str, Any]] = {}
    for r in rows:
        day = (r.get("created_at") or "")[:10]
        item = daily.setdefault(
            day, {"date": day, "calls": 0, "tokens": 0, "cost": 0.0}
        )
        item["calls"] += 1
        item["tokens"] += int(r.get("input_tokens") or 0) + int(r.get("output_tokens") or 0)
        item["cost"] += float(r.get("estimated_cost") or 0)

    pricing = load_pricing()
    return {
        "window_days": days,
        "has_data": bool(rows),
        "currency": pricing.currency,
        "pricing_note": pricing.note,
        "pricing_effective_date": pricing.effective_date,
        "pricing_version": pricing.pricing_version,
        "calls": len(rows),
        "model_call_count": len(rows),
        "traces": trace_count,
        "input_tokens": total_input,
        "output_tokens": total_output,
        "cache_read_tokens": total_cache,
        "total_input_tokens": total_input,
        "total_output_tokens": total_output,
        "total_cache_read_tokens": total_cache,
        "total_tokens": total_input + total_output,
        "estimated_cost": round(total_cost, 6),
        "total_estimated_cost": round(total_cost, 6),
        "cache_hit_rate": (
            round(total_cache / cache_denominator, 4) if cache_denominator else None
        ),
        "usage_sources": usage_sources,
        "pricing_versions": sorted(pricing_versions),
        "default_price_calls": default_price_calls,
        "unknown_price_calls": unknown,
        "avg_tokens_per_call": round((total_input + total_output) / len(rows), 1) if rows else 0.0,
        "avg_tokens_per_trace": (
            round((total_input + total_output) / trace_count, 1) if trace_count else 0.0
        ),
        "avg_cost_per_trace": round(total_cost / trace_count, 6) if trace_count else 0.0,
        "avg_calls_per_trace": round(len(rows) / trace_count, 2) if trace_count else 0.0,
        "by_model": sorted(by_model.values(), key=lambda x: x["calls"], reverse=True),
        "daily": [daily[d] for d in sorted(daily)],
    }


def clear_calls() -> int:
    conn = get_connection()
    try:
        _ensure_table(conn)
        n = conn.execute(f"SELECT COUNT(*) FROM {_TABLE}").fetchone()[0]
        conn.execute(f"DELETE FROM {_TABLE}")
        conn.commit()
        return int(n)
    finally:
        conn.close()
