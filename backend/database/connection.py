from __future__ import annotations

import os
import sqlite3
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"
# 测试可通过 DI_DB_PATH 指向独立临时库，避免 pytest 写入开发库/评测工作台。
DB_PATH = Path(
    os.environ.get("DI_DB_PATH", str(ROOT_DIR / "data" / "processed" / "life_platform.db"))
)


def get_connection() -> sqlite3.Connection:
    """返回一个 row_factory=Row 的 sqlite3 连接。调用方负责 close。"""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def table_exists(conn: sqlite3.Connection, table: str) -> bool:
    row = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table,)
    ).fetchone()
    return row is not None


def table_row_count(conn: sqlite3.Connection, table: str) -> int:
    return int(conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])


def init_db() -> dict[str, int]:
    """建表 + 从 CSV 灌数（幂等：表已存在且有数据则跳过）。返回 {rows: n}。"""
    from backend.database.seed import seed_daily_metrics
    from backend.database.seed_business import ensure_business_data
    from backend.database.seed_ecommerce import ensure_ecommerce_data

    conn = get_connection()
    try:
        with SCHEMA_PATH.open("r", encoding="utf-8") as f:
            conn.executescript(f.read())
        conn.commit()

        need_seed = (
            not table_exists(conn, "daily_metrics")
            or table_row_count(conn, "daily_metrics") == 0
        )
        inserted = 0
        if need_seed:
            inserted = seed_daily_metrics(conn)
            conn.commit()

        business = ensure_business_data()
        ecommerce = ensure_ecommerce_data()
        return {
            "rows": table_row_count(conn, "daily_metrics"),
            "inserted": inserted,
            "business": business,
            "ecommerce": ecommerce,
        }
    finally:
        conn.close()
