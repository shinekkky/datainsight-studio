from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from backend.database.connection import get_connection
from backend.optimization.model_pricing import load_pricing

"""评测工作台：把每次评测运行落库，支持版本对比与成本统计。

一次 run 存进 eval_runs（总览）+ eval_results（逐 case 明细），
前端工作台可：跑 v1 评测（免 key）、看历史、按 mode/model 对比
正确率 / 延迟 / token 消耗 / 估算成本。

价格不再写死在代码里：统一从 config/model_pricing.json 读取，并返回
price_source / cost_known，避免把「未知价格」展示成 $0。
"""

_RUN_TABLE = "eval_runs"
_RESULT_TABLE = "eval_results"


def _ensure_tables(conn) -> None:
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {_RUN_TABLE} (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            label           TEXT NOT NULL,
            mode            TEXT NOT NULL,
            model           TEXT,
            num_cases       INTEGER NOT NULL,
            passed          INTEGER NOT NULL,
            total_latency_ms REAL,
            input_tokens    INTEGER,
            output_tokens   INTEGER,
            cache_read_tokens INTEGER,
            created_at      TEXT NOT NULL
        )
        """
    )
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {_RESULT_TABLE} (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            run_id     INTEGER NOT NULL,
            case_id    TEXT NOT NULL,
            passed     INTEGER NOT NULL,
            failures_json TEXT,
            latency_ms REAL
        )
        """
    )


def record_run(run: dict[str, Any]) -> int:
    """落库一次评测运行。run 含 label/mode/model/num_cases/passed/cases/tokens 等。"""
    conn = get_connection()
    try:
        _ensure_tables(conn)
        cases = run.get("cases", [])
        cur = conn.execute(
            f"""
            INSERT INTO {_RUN_TABLE}
                (label, mode, model, num_cases, passed, total_latency_ms,
                 input_tokens, output_tokens, cache_read_tokens, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                run.get("label", f"{run.get('mode', '')} 评测"),
                run.get("mode", "v1"),
                run.get("model"),
                run.get("num_cases", len(cases)),
                run.get("passed", sum(1 for c in cases if c.get("passed"))),
                run.get("total_latency_ms"),
                run.get("input_tokens", 0),
                run.get("output_tokens", 0),
                run.get("cache_read_tokens", 0),
                datetime.now().isoformat(timespec="seconds"),
            ),
        )
        run_id = int(cur.lastrowid)
        conn.executemany(
            f"""
            INSERT INTO {_RESULT_TABLE} (run_id, case_id, passed, failures_json, latency_ms)
            VALUES (?, ?, ?, ?, ?)
            """,
            [
                (
                    run_id,
                    c.get("case_id", ""),
                    1 if c.get("passed") else 0,
                    json.dumps(c.get("failures", []), ensure_ascii=False),
                    c.get("latency_ms"),
                )
                for c in cases
            ],
        )
        conn.commit()
        return run_id
    finally:
        conn.close()


def _estimate(run: dict[str, Any]) -> dict[str, Any]:
    return load_pricing().estimate(
        run.get("model"),
        int(run.get("input_tokens") or 0),
        int(run.get("output_tokens") or 0),
        int(run.get("cache_read_tokens") or 0),
    )


def _apply_cost(item: dict[str, Any]) -> dict[str, Any]:
    estimate = _estimate(item)
    known = estimate.get("cost") is not None
    item["est_cost_usd"] = round(float(estimate["cost"]), 4) if known else 0.0
    item["cost_known"] = known
    item["price_source"] = estimate.get("price_source")
    item["price_demo"] = bool(estimate.get("demo"))
    return item


def list_runs(limit: int = 50) -> list[dict[str, Any]]:
    """返回评测 run 列表（含成本），供工作台展示。"""
    conn = get_connection()
    try:
        _ensure_tables(conn)
        rows = conn.execute(f"SELECT * FROM {_RUN_TABLE} ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        out = []
        for r in rows:
            item = dict(r)
            item["accuracy"] = item["passed"] / item["num_cases"] if item["num_cases"] else 0.0
            out.append(_apply_cost(item))
        return out
    finally:
        conn.close()


def get_run(run_id: int) -> dict[str, Any] | None:
    """单次 run 的完整明细（含逐 case 结果）。"""
    conn = get_connection()
    try:
        _ensure_tables(conn)
        row = conn.execute(f"SELECT * FROM {_RUN_TABLE} WHERE id = ?", (run_id,)).fetchone()
        if not row:
            return None
        item = _apply_cost(dict(row))
        item["accuracy"] = item["passed"] / item["num_cases"] if item["num_cases"] else 0.0
        cases = conn.execute(
            f"SELECT case_id, passed, failures_json, latency_ms FROM {_RESULT_TABLE} WHERE run_id = ? ORDER BY id",
            (run_id,),
        ).fetchall()
        item["cases"] = [
            {
                "case_id": c["case_id"],
                "passed": bool(c["passed"]),
                "failures": json.loads(c["failures_json"]) if c["failures_json"] else [],
                "latency_ms": c["latency_ms"],
            }
            for c in cases
        ]
        return item
    finally:
        conn.close()


def compare_runs(limit: int = 20) -> dict[str, Any]:
    """按 (mode, model) 聚合历史 run，输出版本对比。"""
    runs = list_runs(limit)
    groups: dict[str, dict[str, Any]] = {}
    for r in runs:
        key = f"{r['mode']} / {r.get('model') or '（规则）'}"
        g = groups.setdefault(
            key,
            {
                "mode": r["mode"],
                "model": r.get("model"),
                "run_count": 0,
                "avg_accuracy": 0.0,
                "avg_latency_ms": 0.0,
                "total_input_tokens": 0,
                "total_output_tokens": 0,
                "total_cost_usd": 0.0,
            },
        )
        g["run_count"] += 1
        g["avg_accuracy"] += r["accuracy"]
        g["avg_latency_ms"] += r.get("total_latency_ms") or 0.0
        g["total_input_tokens"] += r.get("input_tokens") or 0
        g["total_output_tokens"] += r.get("output_tokens") or 0
        g["total_cost_usd"] += r.get("est_cost_usd") or 0.0
    for g in groups.values():
        n = g["run_count"] or 1
        g["avg_accuracy"] = round(g["avg_accuracy"] / n, 4)
        g["avg_latency_ms"] = round(g["avg_latency_ms"] / n, 1)
        g["total_cost_usd"] = round(g["total_cost_usd"], 4)
    return {"comparison": list(groups.values()), "runs": runs}
