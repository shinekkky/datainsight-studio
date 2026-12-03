from __future__ import annotations

import csv
import io
import json
import math
import re
import sqlite3
from datetime import datetime
from typing import Any

from backend.database.connection import get_connection

"""通用 CSV 上传：自动建表 + 列类型推断 + 灌数 + 元信息登记。

设计目标：用户上传任意 CSV，系统自动建表并灌入 SQLite，LLM agent 经动态 schema
即可分析——execute_query / agent 循环 / 只读安全基线都不动，通用化只发生在
"让 LLM 看到这些表的结构"这一层。

表名：u_<safe_name> 前缀避免与内置表（daily_metrics）冲突，safe_name 保留中文。
SQL 引用上传表时一律用双引号包表名，避免非 ASCII / 关键字问题。
"""

_META_TABLE = "_meta_tables"  # 记录上传表的元信息，与数据表同库

# 内置业务表：表名 → 显示名。业务/电商表由 seed_business / seed_ecommerce 生成。
# 电商表统一带 ec_ 前缀：products / orders 已留给本地生活平台的标准业务底座，
# 同名不同义是指标口径混乱最常见的来源（见 migrate.py）。
BUILTIN_TABLES = (
    ("daily_metrics", "本地生活每日指标"),
    ("users", "用户"),
    ("shops", "商家"),
    ("orders", "订单（标准）"),
    ("payments", "支付流水"),
    ("user_orders", "订单明细（兼容视图）"),
    ("ec_products", "电商商品"),
    ("ec_orders", "电商订单"),
    ("ec_traffic", "电商流量"),
    ("ec_ads", "电商广告"),
    ("ec_reviews", "电商评价"),
)


# ---- 列类型推断 ----
_DATE_FORMATS = ("%Y-%m-%d", "%Y/%m/%d", "%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M:%S")


def _is_int(s: str) -> bool:
    try:
        int(s)
        return True
    except ValueError:
        return False


def _is_float(s: str) -> bool:
    try:
        float(s)
        return True
    except ValueError:
        return False


def _is_date(s: str) -> str | None:
    for fmt in _DATE_FORMATS:
        try:
            datetime.strptime(s, fmt)
            return fmt
        except ValueError:
            continue
    return None


def infer_column_types(rows: list[dict[str, str]]) -> list[dict[str, Any]]:
    """对每列采样所有非空值推断 SQLite 列类型。

    返回 [{name, type, date_format}]，type 为 INTEGER/REAL/TEXT，
    date_format 非空表示该列是日期（存为 TEXT 但标注格式供 LLM 知道）。
    """
    if not rows:
        return []
    columns: list[dict[str, Any]] = []
    for key in rows[0].keys():
        values = [r[key] for r in rows if r[key] not in ("", None)]
        sql_type = "TEXT"
        date_fmt: str | None = None
        if values and all(_is_int(v) for v in values):
            sql_type = "INTEGER"
        elif values and all(_is_float(v) for v in values):
            # 纯整数也算 float 通过，但上面 INTEGER 优先；这里只剩浮点
            sql_type = "REAL"
        else:
            # 试试是不是日期列
            fmts = [_is_date(v) for v in values]
            if values and all(f and f == fmts[0] for f in fmts):
                date_fmt = fmts[0]
        columns.append({"name": key, "type": sql_type, "date_format": date_fmt})
    return columns


# ---- 表名 sanitize ----
def _sanitize_table_name(filename: str) -> str:
    """文件名 → u_<safe> 表名。保留中文/字母数字，其余转下划线。"""
    stem = filename.rsplit(".", 1)[0] if "." in filename else filename
    safe = re.sub(r"[^\w一-鿿]", "_", stem, flags=re.UNICODE)
    safe = re.sub(r"_+", "_", safe).strip("_")
    if not safe:
        safe = "data"
    return f"u_{safe}"


# ---- 元信息表 ----
def _ensure_meta(conn: sqlite3.Connection) -> None:
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS "{_META_TABLE}" (
            display_name TEXT PRIMARY KEY,
            table_name   TEXT NOT NULL,
            columns_json TEXT NOT NULL,
            row_count    INTEGER NOT NULL,
            created_at   TEXT NOT NULL
        )
        """
    )


def _value_for_type(value: str, sql_type: str) -> Any:
    """按推断类型把字符串转成 Python 值，空串转 None。"""
    if value == "" or value is None:
        return None
    if sql_type == "INTEGER":
        try:
            return int(value)
        except ValueError:
            return None
    if sql_type == "REAL":
        try:
            number = float(value)
        except ValueError:
            return None
        # NaN / Infinity 不是合法的业务数值，按缺失处理而不是写入脏数据。
        return number if math.isfinite(number) else None
    return value


# ---- 对外 API ----
def ingest_csv(filename: str, content: bytes) -> dict[str, Any]:
    """解析 CSV 内容 → 建表 → 灌数 → 登记元信息。同名覆盖。

    返回 {display_name, table_name, columns, row_count}。
    """
    text = content.decode("utf-8-sig") if content.startswith(b"\xef\xbb\xbf") else content.decode("utf-8", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    fieldnames = list(reader.fieldnames or [])
    if not fieldnames:
        raise ValueError("CSV 缺少表头")
    if any(not str(name).strip() for name in fieldnames):
        raise ValueError("CSV 表头存在空列名")
    if len(set(fieldnames)) != len(fieldnames):
        raise ValueError("CSV 表头存在重复列名")
    rows = list(reader)
    if not rows:
        raise ValueError("CSV 为空或无数据行")

    table_name = _sanitize_table_name(filename)
    display_name = filename.rsplit(".", 1)[0] if "." in filename else filename
    columns = infer_column_types(rows)

    conn = get_connection()
    try:
        _ensure_meta(conn)
        conn.execute(f'DROP TABLE IF EXISTS "{table_name}"')
        col_defs = ", ".join(f'"{c["name"]}" {c["type"]}' for c in columns)
        conn.execute(f'CREATE TABLE "{table_name}" ({col_defs})')

        col_names = [c["name"] for c in columns]
        placeholders = ", ".join("?" * len(col_names))
        insert_sql = f'INSERT INTO "{table_name}" ({", ".join(f"""\"{n}\"""" for n in col_names)}) VALUES ({placeholders})'
        typed_rows = [
            tuple(_value_for_type(r.get(c, ""), t) for c, t in [(col["name"], col["type"]) for col in columns])
            for r in rows
        ]
        conn.executemany(insert_sql, typed_rows)

        conn.execute(f'DELETE FROM "{_META_TABLE}" WHERE table_name = ?', (table_name,))
        conn.execute(
            f'INSERT OR REPLACE INTO "{_META_TABLE}" (display_name, table_name, columns_json, row_count, created_at) VALUES (?, ?, ?, ?, ?)',
            (display_name, table_name, json.dumps(columns, ensure_ascii=False), len(rows), datetime.now().isoformat()),
        )
        conn.commit()
        _invalidate_caches()
        return {
            "display_name": display_name,
            "table_name": table_name,
            "columns": columns,
            "row_count": len(rows),
        }
    finally:
        conn.close()


def _invalidate_caches() -> None:
    """数据表结构 / 内容变化后主动清缓存（数据版本指纹之外的双保险）。"""
    try:
        from backend.optimization.cache_manager import invalidate_all

        invalidate_all()
    except Exception:  # noqa: BLE001 - 缓存失效失败不应阻断数据导入
        pass


def _table_columns(conn: sqlite3.Connection, table_name: str) -> list[dict[str, Any]]:
    rows = conn.execute(f'PRAGMA table_info("{table_name}")').fetchall()
    return [{"name": r["name"], "type": r["type"]} for r in rows]


def _table_row_count(conn: sqlite3.Connection, table_name: str) -> int:
    try:
        return int(conn.execute(f'SELECT COUNT(*) FROM "{table_name}"').fetchone()[0])
    except sqlite3.OperationalError:
        return 0


def list_tables() -> list[dict[str, Any]]:
    """返回所有可查表：内置业务表 + 上传表。

    只列出数据库中真实存在的表 / 视图：BUILTIN_TABLES 是期望清单，
    旧库迁移或简易测试库可能缺表，列出来反而会让「可查表」失真。
    """
    conn = get_connection()
    try:
        existing = {
            r["name"]
            for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type IN ('table', 'view')"
            ).fetchall()
        }
        result: list[dict[str, Any]] = [
            {
                "display_name": f"{label}（内置）",
                "table_name": name,
                "source": "builtin",
                "columns": _table_columns(conn, name),
                "row_count": _table_row_count(conn, name),
            }
            for name, label in BUILTIN_TABLES
            if name in existing
        ]
        try:
            rows = conn.execute(
                f'SELECT display_name, table_name, columns_json, row_count FROM "{_META_TABLE}" ORDER BY created_at DESC'
            ).fetchall()
        except sqlite3.OperationalError:
            rows = []
        for r in rows:
            cols = json.loads(r["columns_json"]) if r["columns_json"] else _table_columns(conn, r["table_name"])
            result.append(
                {
                    "display_name": r["display_name"],
                    "table_name": r["table_name"],
                    "source": "upload",
                    "columns": cols,
                    "row_count": r["row_count"],
                }
            )
        return result
    finally:
        conn.close()


def get_table_schema(table_name: str) -> list[dict[str, Any]] | None:
    """单表列结构。表不存在返回 None。"""
    conn = get_connection()
    try:
        exists = conn.execute(
            'SELECT name FROM sqlite_master WHERE type="table" AND name=?', (table_name,)
        ).fetchone()
        if not exists:
            return None
        return _table_columns(conn, table_name)
    finally:
        conn.close()


def drop_table(display_name: str) -> bool:
    """按显示名删除上传表 + 元信息。返回是否删除成功。"""
    conn = get_connection()
    try:
        _ensure_meta(conn)
        row = conn.execute(
            f'SELECT table_name FROM "{_META_TABLE}" WHERE display_name = ?', (display_name,)
        ).fetchone()
        if not row:
            return False
        table_name = row["table_name"]
        conn.execute(f'DROP TABLE IF EXISTS "{table_name}"')
        conn.execute(f'DELETE FROM "{_META_TABLE}" WHERE display_name = ?', (display_name,))
        conn.commit()
        _invalidate_caches()
        return True
    finally:
        conn.close()
