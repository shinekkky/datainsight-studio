from __future__ import annotations

import csv
import sqlite3
from pathlib import Path

from backend.database.connection import get_connection
from backend.database.upload import infer_column_types

"""把电商 5 张 CSV（products/orders/traffic/ads/reviews）建表灌入 SQLite。

原电商经营诊断 Agent（ecommerce_ops.py）直接读 CSV 在内存里做规则计算，是一条
独立数据通路。这里把同样的数据也灌进 SQLite，让 SQL Agent（v2 LLM）能跨表查
电商数据——「电商诊断复用 SQL 查询能力」即体现在数据源统一，两个 Agent 各取所需：
EcommerceOpsAgent 继续内存规则计算（可解释），SQL Agent 用 SQL 查同一批数据。
"""

ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT_DIR / "data" / "raw"

ECOMMERCE_TABLES = ("products", "orders", "traffic", "ads", "reviews")


def _coerce(value: str, sql_type: str):
    if value == "" or value is None:
        return None
    if sql_type == "INTEGER":
        try:
            return int(value)
        except ValueError:
            return value
    if sql_type == "REAL":
        try:
            return float(value)
        except ValueError:
            return value
    return value


def ensure_ecommerce_data() -> dict[str, int]:
    """幂等灌入电商表。返回各表行数。"""
    conn = get_connection()
    try:
        counts: dict[str, int] = {}
        for name in ECOMMERCE_TABLES:
            path = DATA_DIR / f"{name}.csv"
            if not path.exists():
                continue
            with path.open("r", encoding="utf-8-sig", newline="") as f:
                rows = list(csv.DictReader(f))
            if not rows:
                continue

            # 幂等：表已有数据则跳过（与 daily_metrics 一致）
            try:
                existing = conn.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
            except sqlite3.OperationalError:
                existing = 0
            if existing > 0:
                counts[name] = existing
                continue

            columns = infer_column_types(rows)
            col_defs = ", ".join(f'"{c["name"]}" {c["type"]}' for c in columns)
            conn.execute(f'CREATE TABLE IF NOT EXISTS "{name}" ({col_defs})')

            col_names = [c["name"] for c in columns]
            placeholders = ", ".join("?" * len(col_names))
            insert_sql = (
                f'INSERT INTO "{name}" ({", ".join(f"""\"{n}\"""" for n in col_names)}) '
                f"VALUES ({placeholders})"
            )
            typed = [
                tuple(_coerce(r.get(c, ""), t) for c, t in [(c["name"], c["type"]) for c in columns])
                for r in rows
            ]
            conn.executemany(insert_sql, typed)
            counts[name] = len(rows)
        conn.commit()
        return counts
    finally:
        conn.close()
