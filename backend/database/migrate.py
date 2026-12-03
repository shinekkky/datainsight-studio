from __future__ import annotations

import sqlite3
from pathlib import Path

"""业务数据底座的原地迁移（V1 → V2）。

原则：**不换数据库**。life_platform.db 原地演进，只做加表、改名、补列——
已有的 daily_metrics、电商 CSV 数据、商家与用户数据都保留。

这次迁移做四件事：

1. **电商演示表改名**：原 `products` / `orders` / `traffic` / `ads` / `reviews`
   是另一条业务线（数码商品电商）的 CSV 演示数据，和本地生活平台的商品/订单
   同名不同义。改名成 `ec_*` 前缀，把 `products` / `orders` 这两个名字还给
   统一业务模型。改名保留数据，SQL Agent 与上传表功能都不受影响。
   —— 同名不同义是埋点/指标口径混乱最常见的来源，这里从表名上就掐断。

2. **核心表建表**：users / sessions / events / products / orders / order_items /
   payments / experiments / experiment_assignments / experiment_metrics，
   全部带主键、外键与索引（见 schema_core.sql）。

3. **user_orders 兼容化**：老库里的扁平订单表归档为 legacy_user_orders
   （数据保留、可追溯），同名位置放一个**视图**，指向新标准订单表的
   「支付成功」口径。这样经营分析、指标口径、评测用例里的既有 SQL
   继续可用，而底层已经是规范的三段式模型（订单头 / 明细 / 支付流水）。

4. **users 表补列**：补齐 register_time / channel / user_level / status /
   created_at，老库用 ALTER TABLE ADD COLUMN 补，不丢数据。
"""

CORE_SCHEMA_PATH = Path(__file__).resolve().parent / "schema_core.sql"

# 电商演示表改名映射：旧名 → 新名
ECOMMERCE_RENAMES: dict[str, str] = {
    "products": "ec_products",
    "orders": "ec_orders",
    "traffic": "ec_traffic",
    "ads": "ec_ads",
    "reviews": "ec_reviews",
}

# 老库的用户订单明细归档名
LEGACY_ORDERS_ARCHIVE = "legacy_user_orders"

# users 表增量补列：列名 → 列定义（老库 ALTER 补齐，新库由 schema_core 建全）
_USER_COLUMN_DDL: dict[str, str] = {
    "register_time": "TEXT NOT NULL DEFAULT '2026-07-17T00:00:00'",
    "channel": "TEXT NOT NULL DEFAULT 'organic'",
    "user_level": "TEXT NOT NULL DEFAULT 'normal'",
    "status": "TEXT NOT NULL DEFAULT 'active'",
    "created_at": "TEXT NOT NULL DEFAULT '2026-07-17T00:00:00'",
}

# user_orders 兼容视图：只暴露「已支付成功」的订单，与经营分析的历史口径一致。
USER_ORDERS_VIEW_SQL = """
CREATE VIEW IF NOT EXISTS user_orders AS
SELECT
    o.order_id       AS order_id,
    o.user_id        AS user_id,
    o.shop_id        AS shop_id,
    o.city           AS city,
    o.category       AS category,
    o.order_date     AS order_date,
    o.total_amount   AS gmv
FROM orders o
WHERE o.pay_status = 'success'
"""


def _table_exists(conn: sqlite3.Connection, name: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)
    ).fetchone()
    return row is not None


def _view_exists(conn: sqlite3.Connection, name: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='view' AND name=?", (name,)
    ).fetchone()
    return row is not None


def _object_exists(conn: sqlite3.Connection, name: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE name=?", (name,)
    ).fetchone()
    return row is not None


def _columns(conn: sqlite3.Connection, table: str) -> set[str]:
    return {r["name"] for r in conn.execute(f"PRAGMA table_info({table})")}


def rename_ecommerce_tables(conn: sqlite3.Connection) -> list[str]:
    """把电商演示表改名成 ec_*，保留数据。返回实际改名的表。

    幂等：只在「ec_ 表还不存在」时执行。一旦 ec_products 落地，说明改名已完成，
    后续不再触碰 products / orders——因为迁移后这两个名字属于核心业务表，
    被 order_items / payments 的外键引用，再 rename/drop 会破坏引用完整性。
    """
    if _object_exists(conn, "ec_products"):
        return []
    renamed: list[str] = []
    for old, new in ECOMMERCE_RENAMES.items():
        if not _table_exists(conn, old):
            continue
        conn.execute(f"ALTER TABLE {old} RENAME TO {new}")
        renamed.append(old)
    return renamed


def create_core_tables(conn: sqlite3.Connection) -> None:
    """按 schema_core.sql 建核心表（全部 IF NOT EXISTS，可重复执行）。"""
    conn.executescript(CORE_SCHEMA_PATH.read_text(encoding="utf-8"))


def upgrade_users_table(conn: sqlite3.Connection) -> list[str]:
    """给老 users 表补齐新列。返回实际补齐的列名。"""
    if not _table_exists(conn, "users"):
        return []
    existing = _columns(conn, "users")
    added: list[str] = []
    for name, ddl in _USER_COLUMN_DDL.items():
        if name in existing:
            continue
        conn.execute(f"ALTER TABLE users ADD COLUMN {name} {ddl}")
        added.append(name)
    return added


def archive_legacy_user_orders(conn: sqlite3.Connection) -> bool:
    """把老的扁平订单表归档为 legacy_user_orders（保留数据，不删）。"""
    if not _table_exists(conn, "user_orders"):
        return False
    if _object_exists(conn, LEGACY_ORDERS_ARCHIVE):
        conn.execute("DROP TABLE user_orders")
        return True
    conn.execute(f"ALTER TABLE user_orders RENAME TO {LEGACY_ORDERS_ARCHIVE}")
    return True


def create_user_orders_view(conn: sqlite3.Connection) -> None:
    """建立 user_orders 兼容视图（成功支付口径）。"""
    if _table_exists(conn, "user_orders"):
        conn.execute("DROP TABLE user_orders")
    conn.executescript(USER_ORDERS_VIEW_SQL)


def migrate(conn: sqlite3.Connection) -> dict[str, object]:
    """执行完整迁移，返回各步骤结果摘要（幂等，可重复调用）。"""
    renamed = rename_ecommerce_tables(conn)
    create_core_tables(conn)
    added_columns = upgrade_users_table(conn)
    archived = archive_legacy_user_orders(conn)
    create_user_orders_view(conn)
    conn.commit()
    return {
        "renamed_ecommerce_tables": renamed,
        "added_user_columns": added_columns,
        "archived_legacy_orders": archived,
    }
