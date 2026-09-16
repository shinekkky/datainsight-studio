from __future__ import annotations

import csv
import sqlite3
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
CSV_PATH = ROOT_DIR / "data" / "raw" / "life_platform_daily.csv"


def seed_daily_metrics(conn: sqlite3.Connection) -> int:
    """从 life_platform_daily.csv 灌入 daily_metrics 表。返回插入行数。"""
    if not CSV_PATH.exists():
        raise FileNotFoundError(f"缺少原始数据：{CSV_PATH}")

    with CSV_PATH.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    conn.executemany(
        """
        INSERT OR REPLACE INTO daily_metrics
            (date, city, category, impressions, clicks, orders, gmv)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                r["date"],
                r["city"],
                r["category"],
                int(r["impressions"]),
                int(r["clicks"]),
                int(r["orders"]),
                float(r["gmv"]),
            )
            for r in rows
        ],
    )
    return len(rows)
