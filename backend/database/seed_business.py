from __future__ import annotations

import random
import sqlite3

from backend.database.connection import get_connection

"""造一份带用户/商家/实验分组的明细数据（合成演示数据，确定性生成）。

daily_metrics 是聚合表（日期×城市×品类），没有用户/商家粒度。为了演示
「用户分层」「商家分层」「A/B 实验分析」，这里生成一份订单明细：

- users        用户（城市 + 实验分组）
- shops        商家（城市 + 品类）
- user_orders  订单明细（用户 → 商家 → GMV）

实验设计：users 随机 50/50 分到 control / treatment，treatment 组客单价高约 8%，
用于演示「A/B 实验分析」能检测到显著差异。用固定随机种子保证可复现。
"""

CITIES = ("天津", "北京", "上海", "广州")
CATEGORIES = ("餐饮", "酒店", "美业", "娱乐")
# 品类基准客单价（元）
_BASE_PRICE = {"餐饮": 80.0, "酒店": 250.0, "美业": 150.0, "娱乐": 120.0}
_TREATMENT_LIFT = 1.08  # treatment 组客单价提升 8%
_SEED = 42


def _ensure_tables(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            user_id          TEXT PRIMARY KEY,
            city             TEXT NOT NULL,
            experiment_group TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS shops (
            shop_id   TEXT PRIMARY KEY,
            shop_name TEXT NOT NULL,
            city      TEXT NOT NULL,
            category  TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS user_orders (
            order_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id    TEXT NOT NULL,
            shop_id    TEXT NOT NULL,
            city       TEXT NOT NULL,
            category   TEXT NOT NULL,
            order_date TEXT NOT NULL,
            gmv        REAL NOT NULL
        );
        """
    )


def _has_data(conn: sqlite3.Connection) -> bool:
    try:
        n = conn.execute("SELECT COUNT(*) FROM user_orders").fetchone()[0]
    except sqlite3.OperationalError:
        return False
    return n > 0


def ensure_business_data() -> dict[str, int]:
    """幂等生成业务明细数据。返回 {users, shops, orders} 行数。"""
    conn = get_connection()
    try:
        _ensure_tables(conn)
        if _has_data(conn):
            return {
                "users": conn.execute("SELECT COUNT(*) FROM users").fetchone()[0],
                "shops": conn.execute("SELECT COUNT(*) FROM shops").fetchone()[0],
                "orders": conn.execute("SELECT COUNT(*) FROM user_orders").fetchone()[0],
            }

        rng = random.Random(_SEED)

        # 商家：每城市 6 家，品类轮转
        shops = []
        shop_idx = 0
        for city in CITIES:
            for i in range(6):
                shop_idx += 1
                category = CATEGORIES[i % len(CATEGORIES)]
                shops.append(
                    (f"s{shop_idx:03d}", f"{city}{category}{i + 1}店", city, category)
                )

        # 用户：每城市 30 个，50/50 分实验组
        users = []
        user_idx = 0
        for city in CITIES:
            for i in range(30):
                user_idx += 1
                group = "treatment" if i % 2 == 0 else "control"
                users.append((f"u{user_idx:04d}", city, group))

        # 订单：每用户固定 10 单，treatment 客单价 ×1.08。
        # 固定订单数是为了让实验效应清晰——否则订单数随机波动会稀释 8% 的
        # 客单价提升，演示 A/B 时人均 GMV 差异会被噪声淹没（这本身就是实验设计要避免的坑）。
        city_shops: dict[str, list[tuple[str, str]]] = {}
        for sid, _, scity, scat in shops:
            city_shops.setdefault(scity, []).append((sid, scat))

        dates = ["2026-09-%02d" % d for d in range(8, 15)]
        orders = []
        for uid, ucity, group in users:
            for _ in range(10):
                sid, category = rng.choice(city_shops[ucity])
                base = _BASE_PRICE[category] * rng.uniform(0.7, 1.3)
                gmv = base * (_TREATMENT_LIFT if group == "treatment" else 1.0)
                orders.append(
                    (uid, sid, ucity, category, rng.choice(dates), round(gmv, 2))
                )

        conn.executemany(
            "INSERT INTO shops (shop_id, shop_name, city, category) VALUES (?, ?, ?, ?)",
            shops,
        )
        conn.executemany(
            "INSERT INTO users (user_id, city, experiment_group) VALUES (?, ?, ?)",
            users,
        )
        conn.executemany(
            "INSERT INTO user_orders (user_id, shop_id, city, category, order_date, gmv) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            orders,
        )
        conn.commit()
        return {"users": len(users), "shops": len(shops), "orders": len(orders)}
    finally:
        conn.close()
