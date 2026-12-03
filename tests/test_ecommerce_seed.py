from __future__ import annotations

from backend.database.connection import init_db
from backend.database.upload import list_tables
from backend.tools.sql_executor import run_query


def setup_module(module) -> None:
    init_db()


def test_ecommerce_tables_are_queryable() -> None:
    # 电商 5 张 CSV 建表灌入 SQLite 后，能被 SQL 查询能力（run_query）查到。
    # 迁移后表名统一加 ec_ 前缀，避免与本地生活平台的 products / orders 同名不同义。
    n = run_query("SELECT COUNT(*) AS n FROM ec_products").rows
    assert n[0]["n"] > 0
    rev = run_query("SELECT SUM(revenue) AS total FROM ec_orders").rows
    assert rev[0]["total"] > 0


def test_ecommerce_cross_table_join() -> None:
    # 商品 × 订单 跨表 JOIN：卖得最好的商品
    rows = run_query(
        "SELECT p.product_name, SUM(o.revenue) AS rev "
        "FROM ec_products p JOIN ec_orders o ON p.product_id = o.product_id "
        "GROUP BY p.product_id ORDER BY rev DESC LIMIT 1"
    ).rows
    assert rows
    assert rows[0]["product_name"]
    assert rows[0]["rev"] > 0


def test_ecommerce_tables_in_dynamic_schema() -> None:
    tables = {t["table_name"] for t in list_tables()}
    for name in ("ec_products", "ec_orders", "ec_traffic", "ec_ads", "ec_reviews"):
        assert name in tables, f"电商表 {name} 应出现在动态 schema 里"
    # 同名不同义已在数据层解决：products / orders 属于标准业务底座
    assert "orders" in tables
    assert "ec_orders" in tables
