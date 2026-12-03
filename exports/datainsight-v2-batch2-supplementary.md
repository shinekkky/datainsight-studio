# DataInsight Studio · 代码上传包

> 生成时间：2026-12-02T16:26:02
> 项目：DataInsight Studio（Python + FastAPI + SQLite，V2 工程升级）
> 说明：原清单中的 `app/` 目录在本项目中对应 `backend/`；本包按两批清单导出。
> 不包含：`.env`、数据库文件、`__pycache__`、前端静态资源、图片。

## 目录映射

| 清单路径 | 本项目路径 |
|---|---|
| `app/agents/` | `backend/agents/` |
| `app/services/` | `backend/analysis/`、`backend/services/`、`backend/experiments/` |
| `app/core/` | `backend/tools/`、`backend/validators/`、`backend/optimization/`、`backend/tracing/` |
| `app/evaluation/` | `backend/evaluation/`、`evaluation/`、`evals/` |
| `tests/` | `tests/` |

---

# 第二批：补充代码


## 1. SQL 执行器


### `backend/tools/sql_executor.py`

- 行数：106 ｜ 大小：3572 bytes ｜ 语言：python

```python
from __future__ import annotations

import sqlite3
import time
from dataclasses import dataclass, field
from typing import Any

from backend.database.connection import get_connection
from backend.validators.sql_validator import validate_sql

# 只读安全基线由 validators.sql_validator 统一判定（语法 / 范围 / 表授权）。
# 这里保留 UnsafeQueryError，保证所有调用方的异常契约不变。

# 资源上限：防止 LLM 生成的查询拖垮进程、全量结果撑爆上下文。
DEFAULT_MAX_ROWS = 200
DEFAULT_TIMEOUT_SECONDS = 5.0
_PROGRESS_EVERY_N_OPS = 10_000  # 每执行这么多条 SQLite VM 指令检查一次超时


class UnsafeQueryError(ValueError):
    """当 SQL 不是只读 SELECT 时抛出。"""


class QueryTimeoutError(RuntimeError):
    """当查询超过时间上限被中断时抛出。"""


@dataclass
class QueryResult:
    """一次查询的完整结果：行数据 + 截断标记 + 耗时。"""

    rows: list[dict[str, Any]] = field(default_factory=list)
    truncated: bool = False
    elapsed_ms: float = 0.0


def run_query(
    sql: str,
    params: tuple[Any, ...] = (),
    max_rows: int = DEFAULT_MAX_ROWS,
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
) -> QueryResult:
    """在 SQLite 上执行只读 SELECT，带行数上限与超时保护。

    这是 SQL Agent 真正执行 SQL 的唯一入口——第一版手写 SQL 用它，
    第二版接 LLM 后，LLM 生成的 SQL 也走同一个函数。

    - max_rows：最多取回这么多行，超出则截断并置 truncated=True
      （截断信息会回喂给 LLM，提示它改用聚合或 LIMIT）
    - timeout_seconds：通过 progress_handler 中断长查询，抛 QueryTimeoutError
    """
    conn = get_connection()
    try:
        report = validate_sql(sql, conn=conn, strict_business=False)
    except Exception:
        conn.close()
        raise
    if not report.passed:
        conn.close()
        raise UnsafeQueryError(report.error_message())

    start = time.perf_counter()
    timed_out = False

    def _check_timeout() -> int:
        nonlocal timed_out
        if time.perf_counter() - start > timeout_seconds:
            timed_out = True
            return 1  # 非零 → SQLite 中断当前语句
        return 0

    conn.set_progress_handler(_check_timeout, _PROGRESS_EVERY_N_OPS)
    try:
        cursor = conn.execute(sql, params)
        fetched = cursor.fetchmany(max_rows + 1)
        truncated = len(fetched) > max_rows
        rows = [dict(row) for row in fetched[:max_rows]]
        return QueryResult(
            rows=rows,
            truncated=truncated,
            elapsed_ms=(time.perf_counter() - start) * 1000,
        )
    except sqlite3.OperationalError as e:
        if timed_out:
            raise QueryTimeoutError(
                f"查询超过 {timeout_seconds}s 被中断，请简化查询（加 WHERE / LIMIT / 聚合）。"
            ) from e
        raise
    finally:
        conn.set_progress_handler(None, 0)
        conn.close()


def execute_query(sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    """兼容入口：只要行数据。限额与超时保护同 run_query。"""
    return run_query(sql, params).rows


def get_schema() -> list[dict[str, Any]]:
    """返回 daily_metrics 表的列信息，供前端展示 / 未来 LLM 了解可查字段。"""
    conn = get_connection()
    try:
        rows = conn.execute("PRAGMA table_info(daily_metrics)").fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()
```


## 2. RAG / Schema 检索


### `rag/knowledge.py`

- 行数：144 ｜ 大小：5853 bytes ｜ 语言：python

```python
from __future__ import annotations

from typing import Any

"""RAG 知识层（演示用）。

在 LLM 生成 SQL 前，根据用户问题检索「表结构 + 业务术语」并注入 system prompt，
提升生成准确率。单表场景下检索看似简单，但它完整演示了 RAG 的核心：
知识库 → 按问题检索相关片段 → 拼进提示词。第二版接更复杂的 schema 时，
把这里换成向量检索/SQL 示例库即可，agent 侧代码不变。
"""

# 表结构知识（事实层）
SCHEMA_DOC = """表名：daily_metrics
字段：
- date TEXT        日期，格式 YYYY-MM-DD
- city TEXT         城市，取值：天津、北京、上海、广州
- category TEXT     品类，取值：餐饮、酒店、美业、娱乐
- impressions INT   曝光（内容被展示的次数）
- clicks INT        点击
- orders INT        订单数
- gmv REAL          GMV（成交总额，单位元）
主键：(date, city, category)，即每天每城市每品类一行。"""

# 业务术语知识库：每个条目含术语、定义、关键词、关联字段
GLOSSARY: list[dict[str, Any]] = [
    {
        "term": "GMV",
        "definition": "Gross Merchandise Volume，成交总额。对应字段 gmv，单位元。",
        "keywords": ("GMV", "gmv", "成交", "交易额", "销售额"),
        "related": ("gmv",),
    },
    {
        "term": "曝光",
        "definition": "内容被展示给用户的次数，对应字段 impressions。曝光高但点击低说明内容不够吸引。",
        "keywords": ("曝光", "展现", "impressions"),
        "related": ("impressions",),
    },
    {
        "term": "点击",
        "definition": "用户点击内容的次数，对应字段 clicks。点击率 = clicks / impressions。",
        "keywords": ("点击", "click", "clicks"),
        "related": ("clicks",),
    },
    {
        "term": "订单",
        "definition": "成交订单数，对应字段 orders。转化率可近似为 orders / clicks。",
        "keywords": ("订单", "下单", "orders"),
        "related": ("orders",),
    },
    {
        "term": "品类",
        "definition": "本地生活服务的分类：餐饮、酒店、美业、娱乐。对应字段 category。",
        "keywords": ("品类", "类别", "分类", "行业", "category"),
        "related": ("category",),
    },
    {
        "term": "城市",
        "definition": "城市维度，取值天津、北京、上海、广州。对应字段 city。",
        "keywords": ("城市", "地区", "城市", "city", "天津", "北京", "上海", "广州"),
        "related": ("city",),
    },
    {
        "term": "最高",
        "definition": "求最大值，SQL 用 SUM 聚合后 ORDER BY DESC 取第一条。",
        "keywords": ("最高", "最大", "最多", "排行", "排名", "靠前"),
        "related": ("gmv", "impressions", "orders"),
    },
]


def retrieve_context(question: str) -> dict[str, Any]:
    """按关键词检索相关业务术语，返回要注入 prompt 的上下文。

    返回：
      - schema：表结构文档（动态，覆盖内置表 + 所有上传表）
      - glossary：命中的术语条目（仅对内置本地生活平台术语有意义）
    """
    matched = []
    q = question or ""
    for entry in GLOSSARY:
        if any(kw in q for kw in entry["keywords"]):
            matched.append(entry)
    return {"schema": build_dynamic_schema_context(), "glossary": matched}


def build_dynamic_schema_context() -> str:
    """遍历所有可查表（内置 + 上传），拼成多表 schema 文档。

    这是通用化的关键：上传任意 CSV 后，LLM 经这段上下文就能知道有哪些表、
    每张表的列和类型，从而生成正确的 SQL。agent 循环与 execute_query 都不动。
    """
    try:
        from backend.database.upload import list_tables

        tables = list_tables()
    except Exception:
        return SCHEMA_DOC  # 数据层不可用时退回写死的内置表文档

    lines: list[str] = []
    for t in tables:
        cols = t.get("columns", [])
        col_descs = []
        for c in cols:
            name = c.get("name", "")
            ctype = c.get("type", "TEXT")
            # 上传表推断出的 date_format / 内置表无此字段
            if c.get("date_format"):
                col_descs.append(f"{name} {ctype}（日期，格式 {c['date_format']}）")
            else:
                col_descs.append(f"{name} {ctype}")
        src = t.get("source") == "builtin" and "（内置）" or ""
        lines.append(f"表名：{t['table_name']}{src}　显示名：{t.get('display_name', '')}")
        lines.append(f"字段：{', '.join(col_descs)}")
        if t.get("row_count") is not None:
            lines.append(f"行数：{t['row_count']}")
        lines.append("")
    return "\n".join(lines).strip() or SCHEMA_DOC


def build_prompt_context(question: str) -> str:
    """把检索结果拼成一段提示词上下文文本。

    除表结构与业务术语外，还会检索「指标口径知识库」——同名指标在不同团队
    可能有不同定义（如 GMV 是否扣退款），把认证口径显式注入 prompt，
    是减少 LLM「查对了数、答错了口径」的关键一步。
    """
    ctx = retrieve_context(question)
    lines = ["【数据库结构】", ctx["schema"]]
    if ctx["glossary"]:
        lines.append("")
        lines.append("【业务术语】")
        for entry in ctx["glossary"]:
            lines.append(f"- {entry['term']}：{entry['definition']}")
    try:
        from backend.analysis.metrics_catalog import build_metric_context

        metric_ctx = build_metric_context(question)
    except Exception:
        metric_ctx = ""
    if metric_ctx:
        lines.append("")
        lines.append(metric_ctx)
    return "\n".join(lines)
```


### `backend/database/upload.py`

- 行数：292 ｜ 大小：10110 bytes ｜ 语言：python

```python
from __future__ import annotations

import csv
import io
import json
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
            return value
    if sql_type == "REAL":
        try:
            return float(value)
        except ValueError:
            return value
    return value


# ---- 对外 API ----
def ingest_csv(filename: str, content: bytes) -> dict[str, Any]:
    """解析 CSV 内容 → 建表 → 灌数 → 登记元信息。同名覆盖。

    返回 {display_name, table_name, columns, row_count}。
    """
    text = content.decode("utf-8-sig") if content.startswith(b"\xef\xbb\xbf") else content.decode("utf-8", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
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
```


### `backend/analysis/metrics_catalog.py`

- 行数：457 ｜ 大小：20028 bytes ｜ 语言：python

```python
from __future__ import annotations

from typing import Any

"""指标口径知识库（Metric Catalog）。

解决「同一个指标，运营、产品、分析师各说各话」的问题：每个指标都登记
定义、计算公式、数据源、统计粒度、负责团队、更新频率和口径注意事项。
它是三个地方共用的单一事实源：

1. 指标中心页面（用户查口径）
2. LLM SQL Agent 的 RAG 上下文（生成 SQL 前注入口径，减少「同名不同义」）
3. 报告与验收文档（结论引用同一套定义）

这里只登记「认证口径」（status=certified）与少量「观察指标」（status=watch），
演示项目不追求指标数量，追求每个指标都说得清、查得到、能复核。
"""

# 指标分类：用于指标中心筛选与报告分组
CATEGORIES: tuple[str, ...] = ("核心规模", "转化效率", "用户价值", "实验评估", "质量与运营")

# 口径治理信息（V1.0 统一登记；变更历史从纳入指标中心开始记录）
CATALOG_VERSION = "V1.0"
CATALOG_UPDATED_AT = "2026-11-24"

_CATEGORY_SCENARIOS: dict[str, list[str]] = {
    "核心规模": ["经营总览与趋势", "异动贡献度拆解", "多维对比"],
    "转化效率": ["转化漏斗", "异动诊断", "实验主指标与护栏评估"],
    "用户价值": ["留存复购", "用户/商家分层", "A/B 实验主指标"],
    "实验评估": ["A/B 实验有效性判断", "实验复盘报告"],
    "质量与运营": ["评测与质量看板", "产品迭代评估"],
}

_CATEGORY_PERIODS: dict[str, str] = {
    "核心规模": "日（演示数据窗口 7 天）",
    "转化效率": "日（演示数据窗口 7 天，先汇总再相除）",
    "用户价值": "日 / 7 日窗口（按指标定义）",
    "实验评估": "实验周期（结束后 T+1）",
    "质量与运营": "实时 / 按日（随埋点更新）",
}


def _metric_type(metric: dict[str, Any]) -> str:
    """按单位与公式粗分指标类型，仅用于指标中心展示与检索。"""
    if metric["category"] == "实验评估":
        return "统计指标"
    if metric["category"] == "质量与运营":
        return "运营指标"
    if metric["unit"] == "%":
        return "比率指标"
    if "/" in metric["unit"] or "/" in metric["formula"]:
        return "派生指标"
    return "规模指标"


def _enrich_metric(metric: dict[str, Any]) -> dict[str, Any]:
    """在原始口径上补齐治理字段；不改变任何计算公式。"""
    return {
        **metric,
        "metric_type": _metric_type(metric),
        "period": _CATEGORY_PERIODS.get(metric["category"], "日"),
        "version": CATALOG_VERSION,
        "updated_at": CATALOG_UPDATED_AT,
        "scenarios": list(_CATEGORY_SCENARIOS.get(metric["category"], [])),
        "change_history": [
            {
                "version": CATALOG_VERSION,
                "date": CATALOG_UPDATED_AT,
                "change": "纳入指标中心：统一名称、公式、数据源与口径注意事项，并接入问答 RAG、报告与评测。",
                "owner": metric["owner"],
            }
        ],
    }

METRIC_CATALOG: list[dict[str, Any]] = [
    {
        "key": "gmv",
        "name": "GMV",
        "aliases": ("成交总额", "交易额", "销售额", "营收"),
        "category": "核心规模",
        "definition": "统计周期内所有成交订单的商品交易总额，单位为元。演示数据中为本地生活平台到店业务的成交金额。",
        "formula": "SUM(daily_metrics.gmv)",
        "source": "daily_metrics",
        "grain": "日期 × 城市 × 品类",
        "unit": "元",
        "dimensions": ("date", "city", "category"),
        "owner": "经营分析组",
        "freshness": "T+1",
        "status": "certified",
        "caveats": "不扣除退款与补贴；演示数据为合成数据，仅用于项目评测。",
        "related": ("orders", "aov", "ab_lift"),
    },
    {
        "key": "orders",
        "name": "订单量",
        "aliases": ("订单数", "成交单量", "单量"),
        "category": "核心规模",
        "definition": "统计周期内成交的订单笔数。一个用户同一天在同一商家多笔支付按多笔计算。",
        "formula": "SUM(daily_metrics.orders)",
        "source": "daily_metrics",
        "grain": "日期 × 城市 × 品类",
        "unit": "单",
        "dimensions": ("date", "city", "category"),
        "owner": "经营分析组",
        "freshness": "T+1",
        "status": "certified",
        "caveats": "与 user_orders 明细的订单口径一致，但聚合表按城市 × 品类汇总。",
        "related": ("gmv", "aov", "order_cvr"),
    },
    {
        "key": "impressions",
        "name": "曝光量",
        "aliases": ("曝光", "展现量", "展示次数"),
        "category": "核心规模",
        "definition": "内容或商品在列表、搜索、推荐等场景被展示给用户的次数。同一用户多次看到会重复计数。",
        "formula": "SUM(daily_metrics.impressions)",
        "source": "daily_metrics",
        "grain": "日期 × 城市 × 品类",
        "unit": "次",
        "dimensions": ("date", "city", "category"),
        "owner": "流量运营组",
        "freshness": "T+1",
        "status": "certified",
        "caveats": "曝光去重口径（UV）另算，本指标为 PV 口径。",
        "related": ("clicks", "ctr"),
    },
    {
        "key": "clicks",
        "name": "点击量",
        "aliases": ("点击", "点击次数", "click"),
        "category": "核心规模",
        "definition": "用户在曝光后点击内容或商品的次数，是曝光到下单的中间环节。",
        "formula": "SUM(daily_metrics.clicks)",
        "source": "daily_metrics",
        "grain": "日期 × 城市 × 品类",
        "unit": "次",
        "dimensions": ("date", "city", "category"),
        "owner": "流量运营组",
        "freshness": "T+1",
        "status": "certified",
        "caveats": "点击后未下单的行为也计入，不能直接等同于意向订单。",
        "related": ("impressions", "ctr", "order_cvr"),
    },
    {
        "key": "ctr",
        "name": "点击率（CTR）",
        "aliases": ("点击率", "CTR", "曝光点击率"),
        "category": "转化效率",
        "definition": "点击量占曝光量的比例，衡量内容/商品对用户的吸引力。",
        "formula": "SUM(clicks) / SUM(impressions)",
        "source": "daily_metrics（派生）",
        "grain": "日期 × 城市 × 品类（汇总后计算）",
        "unit": "%",
        "dimensions": ("date", "city", "category"),
        "owner": "流量运营组",
        "freshness": "T+1",
        "status": "certified",
        "caveats": "先汇总再相除，不能对每日 CTR 取简单平均，否则会被小流量日期拉偏。",
        "related": ("clicks", "impressions"),
    },
    {
        "key": "order_cvr",
        "name": "下单转化率",
        "aliases": ("转化率", "下单率", "CVR", "点击转化率"),
        "category": "转化效率",
        "definition": "订单量占点击量的比例，衡量点击后的成交效率。",
        "formula": "SUM(orders) / SUM(clicks)",
        "source": "daily_metrics（派生）",
        "grain": "日期 × 城市 × 品类（汇总后计算）",
        "unit": "%",
        "dimensions": ("date", "city", "category"),
        "owner": "交易产品组",
        "freshness": "T+1",
        "status": "certified",
        "caveats": "下单后取消/退款未从分子扣除，是「支付口径」而非「净成交口径」。",
        "related": ("orders", "clicks", "ctr"),
    },
    {
        "key": "aov",
        "name": "客单价（AOV）",
        "aliases": ("客单价", "AOV", "平均订单金额"),
        "category": "用户价值",
        "definition": "统计周期内 GMV 除以订单量，反映每笔订单的平均成交金额。",
        "formula": "SUM(gmv) / SUM(orders)",
        "source": "daily_metrics（派生）",
        "grain": "日期 × 城市 × 品类（汇总后计算）",
        "unit": "元/单",
        "dimensions": ("date", "city", "category"),
        "owner": "经营分析组",
        "freshness": "T+1",
        "status": "certified",
        "caveats": "受品类结构影响大；跨品类比较前需做结构拆分。",
        "related": ("gmv", "orders"),
    },
    {
        "key": "arpu",
        "name": "人均 GMV",
        "aliases": ("ARPU", "人均消费", "人均成交额"),
        "category": "用户价值",
        "definition": "统计周期内 GMV 除以去重用户数，是 A/B 实验的核心主指标。",
        "formula": "SUM(user_orders.gmv) / COUNT(DISTINCT user_orders.user_id)",
        "source": "user_orders / users",
        "grain": "用户 × 实验分组",
        "unit": "元/人",
        "dimensions": ("experiment_group", "city", "category"),
        "owner": "增长实验组",
        "freshness": "T+1",
        "status": "certified",
        "caveats": "分母是下单用户数，不是曝光用户数；不能把未下单用户算进来。",
        "related": ("gmv", "ab_lift", "aov"),
    },
    {
        "key": "repurchase_rate",
        "name": "复购率",
        "aliases": ("复购", "重复购买率", "留存率"),
        "category": "用户价值",
        "definition": "统计周期内下单次数 ≥ 2 的用户占全部下单用户的比例。演示数据用 7 天窗口。",
        "formula": "COUNT(user_id WHERE order_count >= 2) / COUNT(DISTINCT user_id)",
        "source": "user_orders",
        "grain": "用户 × 7 日窗口",
        "unit": "%",
        "dimensions": ("city", "category"),
        "owner": "用户运营组",
        "freshness": "T+1",
        "status": "watch",
        "caveats": "演示数据每位用户固定 10 单，复购率天然偏高；真实业务需按自然周/月口径重算。",
        "related": ("arpu", "active_users"),
    },
    {
        "key": "active_users",
        "name": "下单用户数",
        "aliases": ("活跃用户", "用户数", "成交用户数", "DAU"),
        "category": "核心规模",
        "definition": "统计周期内至少产生一笔成交订单的去重用户数。",
        "formula": "COUNT(DISTINCT user_orders.user_id)",
        "source": "user_orders",
        "grain": "用户 × 日期",
        "unit": "人",
        "dimensions": ("date", "city", "experiment_group"),
        "owner": "用户运营组",
        "freshness": "T+1",
        "status": "certified",
        "caveats": "本指标是「成交活跃」口径，不是 App 启动 DAU。",
        "related": ("arpu", "repurchase_rate"),
    },
    {
        "key": "ab_lift",
        "name": "实验提升幅度",
        "aliases": ("提升幅度", "lift", "实验增益"),
        "category": "实验评估",
        "definition": "实验组主指标相对对照组的相对变化：(treatment - control) / control。",
        "formula": "(mean(treatment_gmv) - mean(control_gmv)) / mean(control_gmv)",
        "source": "user_orders / users",
        "grain": "实验 × 分组",
        "unit": "%",
        "dimensions": ("experiment_group", "city"),
        "owner": "增长实验组",
        "freshness": "实验结束后 T+1",
        "status": "certified",
        "caveats": "必须同时看显著性、置信区间和护栏指标，不能只看提升幅度。",
        "related": ("arpu", "ab_p_value", "ab_srm"),
    },
    {
        "key": "ab_p_value",
        "name": "实验 p 值",
        "aliases": ("p值", "显著性", "p-value"),
        "category": "实验评估",
        "definition": "在原假设（两组无差异）成立时，观察到当前或更极端差异的概率。本项目用双侧 z 检验（大样本近似）。",
        "formula": "2 × (1 - Φ(|z|))，z = (mean_treatment - mean_control) / SE",
        "source": "user_orders / users（计算）",
        "grain": "实验 × 主指标",
        "unit": "概率",
        "dimensions": ("experiment_group",),
        "owner": "增长实验组",
        "freshness": "实验结束后 T+1",
        "status": "certified",
        "caveats": "p < 0.05 只说明「不太可能是随机波动」，不说明效应大小或业务价值；需结合置信区间。",
        "related": ("ab_lift", "ab_srm"),
    },
    {
        "key": "ab_srm",
        "name": "样本比例失衡（SRM）",
        "aliases": ("SRM", "样本比例", "分流检查"),
        "category": "实验评估",
        "definition": "检查实际分流比例是否符合设计比例（本项目为 50/50）。p < 0.001 视为分流异常，实验结论不可用。",
        "formula": "χ² = Σ(observed - expected)² / expected；df = 1",
        "source": "users / user_orders（计算）",
        "grain": "实验 × 分组",
        "unit": "p 值",
        "dimensions": ("experiment_group",),
        "owner": "增长实验组",
        "freshness": "实验开始后每日",
        "status": "certified",
        "caveats": "SRM 异常通常来自分流 bug、埋点丢失或样本过滤，必须先排查再解读结果。",
        "related": ("ab_p_value", "ab_lift"),
    },
    {
        "key": "shop_pareto",
        "name": "商家集中度",
        "aliases": ("帕累托", "头部集中度", "商家集中度"),
        "category": "用户价值",
        "definition": "GMV 排名前 20% 的商家贡献的 GMV 占比，衡量供给端集中风险。",
        "formula": "SUM(top_20pct_shops.gmv) / SUM(all_shops.gmv)",
        "source": "user_orders / shops",
        "grain": "商家 × 统计周期",
        "unit": "%",
        "dimensions": ("city", "category"),
        "owner": "商家运营组",
        "freshness": "T+1",
        "status": "watch",
        "caveats": "商家数较少时（本项目 24 家）20% 分位取整方式会影响结果，需在报告中说明。",
        "related": ("gmv",),
    },
    {
        "key": "task_completion_rate",
        "name": "任务完成率",
        "aliases": ("完成率", "任务成功率", "TCR"),
        "category": "质量与运营",
        "definition": "成功完成的分析任务数 / 发起的分析任务数。由前端埋点 task_started / task_completed / task_failed 计算。",
        "formula": "completed_tasks / started_tasks",
        "source": "product_events（产品埋点）",
        "grain": "会话 × 任务",
        "unit": "%",
        "dimensions": ("module", "page", "date"),
        "owner": "产品团队",
        "freshness": "实时",
        "status": "watch",
        "caveats": "演示环境事件量小，仅用于验证埋点与指标口径，不代表真实用户表现。",
        "related": ("feedback_csat", "report_success_rate"),
    },
    {
        "key": "sql_execution_success_rate",
        "name": "SQL 执行成功率",
        "aliases": ("SQL成功率", "查询成功率", "执行成功率"),
        "category": "质量与运营",
        "definition": "成功执行并返回结果的 SQL 次数 / 确实生成 SQL 的请求数。未命中规则、缺 key 等没有生成 SQL 的请求不计入分母。",
        "formula": "successful_sql_events / sql_executed_events",
        "source": "product_events（产品埋点）",
        "grain": "查询 × 日期",
        "unit": "%",
        "dimensions": ("module", "date"),
        "owner": "产品团队",
        "freshness": "实时",
        "status": "watch",
        "caveats": "只统计确实生成 SQL 的请求；失败包含 SQL 执行错误、超时与被拒绝。",
        "related": ("task_completion_rate", "report_success_rate"),
    },
    {
        "key": "feedback_csat",
        "name": "用户满意度（CSAT）",
        "aliases": ("满意度", "CSAT", "好评率"),
        "category": "质量与运营",
        "definition": "用户对回答/分析/报告 1-5 分评分的平均值；同时统计「有用率」（点赞/总反馈）。",
        "formula": "AVG(product_feedback.rating)",
        "source": "product_feedback（产品埋点）",
        "grain": "反馈 × 目标类型",
        "unit": "分（1-5）",
        "dimensions": ("target_type", "date"),
        "owner": "产品团队",
        "freshness": "实时",
        "status": "watch",
        "caveats": "主动反馈有选择偏差，需结合任务完成率与回访访谈解读。",
        "related": ("task_completion_rate",),
    },
    {
        "key": "report_success_rate",
        "name": "报告生成成功率",
        "aliases": ("报告成功率", "报告生成"),
        "category": "质量与运营",
        "definition": "成功生成且包含全部必填章节的报告数 / 发起生成的报告数。",
        "formula": "successful_reports / report_attempts",
        "source": "product_events + reports",
        "grain": "报告 × 日期",
        "unit": "%",
        "dimensions": ("report_type", "date"),
        "owner": "产品团队",
        "freshness": "实时",
        "status": "watch",
        "caveats": "「成功」的定义是结构完整且含数据依据，不只是接口返回 200。",
        "related": ("task_completion_rate", "feedback_csat"),
    },
]

_BY_KEY: dict[str, dict[str, Any]] = {m["key"]: m for m in METRIC_CATALOG}


def list_metrics(query: str | None = None, category: str | None = None) -> list[dict[str, Any]]:
    """返回指标列表（含治理字段），可按关键词和分类过滤。"""
    out = METRIC_CATALOG
    if category:
        out = [m for m in out if m["category"] == category]
    q = (query or "").strip().lower()
    if q:
        out = [
            m
            for m in out
            if q in m["key"].lower()
            or q in m["name"].lower()
            or q in m["definition"].lower()
            or any(q in a.lower() for a in m["aliases"])
        ]
    return [_enrich_metric(m) for m in out]


def get_metric(key: str) -> dict[str, Any] | None:
    """按 key 取单个指标口径（含治理字段）。"""
    metric = _BY_KEY.get(key)
    return _enrich_metric(metric) if metric else None


def matched_metrics(question: str, limit: int = 4) -> list[dict[str, Any]]:
    """从自然语言问题中匹配相关指标口径，供 RAG 注入与右侧口径卡片使用。"""
    q = question or ""
    if not q.strip():
        return []
    scored: list[tuple[int, dict[str, Any]]] = []
    for m in METRIC_CATALOG:
        score = 0
        if m["key"].lower() in q.lower():
            score += 3
        if m["name"] in q:
            score += 3
        for alias in m["aliases"]:
            if alias and alias.lower() in q.lower():
                score += 2
        # 公式/定义里的通用词不参与，避免「订单」命中所有指标
        if score:
            scored.append((score, m))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [m for _, m in scored[:limit]]


def build_metric_context(question: str) -> str:
    """把命中的指标口径拼成 LLM prompt 片段。"""
    metrics = matched_metrics(question)
    if not metrics:
        return ""
    lines = ["【指标口径】"]
    for m in metrics:
        lines.append(
            f"- {m['name']}（{m['key']}）：{m['definition']} 公式：{m['formula']}；"
            f"来源：{m['source']}；注意：{m['caveats']}"
        )
    return "\n".join(lines)


def catalog_summary() -> dict[str, Any]:
    """指标中心首页摘要。"""
    by_category: dict[str, int] = {c: 0 for c in CATEGORIES}
    for m in METRIC_CATALOG:
        by_category[m["category"]] = by_category.get(m["category"], 0) + 1
    return {
        "total": len(METRIC_CATALOG),
        "certified": sum(1 for m in METRIC_CATALOG if m["status"] == "certified"),
        "watch": sum(1 for m in METRIC_CATALOG if m["status"] == "watch"),
        "categories": [{"name": k, "count": v} for k, v in by_category.items()],
    }
```


## 3. Prompt 模板


### `docs/technical/prompt_templates.md`

- 行数：62 ｜ 大小：2761 bytes ｜ 语言：markdown

````markdown
# Prompt 模板与工具定义

> 代码位置：`backend/agents/llm_sql_agent.py`
> 本文单独抽出提示词与工具 schema，方便评审时快速查看，不需要在 Agent 代码里翻找。

## 1. LLM SQL Agent · System Prompt

```text
你是一个数据查询 SQL Agent。

数据库里可能有内置表（本地生活平台 daily_metrics）和用户上传的任意数据表。你的任务：
把用户的自然语言问题翻译成 SQL，用 run_sql 工具在 SQLite 上执行，然后基于返回结果用中文回答用户。

规则：
1. 只能用 run_sql 工具，且只能执行只读 SELECT。
2. 一次调用一个查询；拿到结果后直接基于真实数据回答，不要编造数字。
3. 回答要简洁、给出具体数值，例如「GMV 最高的是酒店，合计 ¥332,800」。
4. 如果一次查询不够，可以多轮调用工具，也可以跨表 JOIN。
5. 上下文里给出了所有可用表的表名和列结构，SQL 里用上下文给出的表名。
6. 回答中的每一个数字都必须来自 run_sql 的真实返回结果；不要估算、补全或使用记忆中的数字。
7. 如果查询结果不足以支撑结论，明确说明「数据不足」，不要用推测代替数据。

{context}
```

`{context}` 由三层知识拼成：

```text
【数据库结构】相关表的结构（Prompt 压缩后只保留相关表，其余只给表名）
【业务术语】命中的业务术语
【指标口径】命中的指标定义、公式、来源、口径注意事项
```

## 2. run_sql 工具 Schema

```json
{
  "name": "run_sql",
  "description": "在 SQLite 数据库上执行只读 SELECT 查询，返回结果行（JSON）。可能有多张表（内置 daily_metrics 与用户上传的表，表名见 system 上下文），可跨表 JOIN。只允许 SELECT，禁止任何写操作。",
  "input_schema": {
    "type": "object",
    "properties": {
      "sql": {
        "type": "string",
        "description": "SQLite 查询语句，仅 SELECT。用 ? 作参数占位不可用，直接把值写进 SQL。"
      }
    },
    "required": ["sql"],
    "additionalProperties": false
  }
}
```

## 3. 提示词之外的三道约束

Prompt 只负责「让模型知道该怎么答」，不能保证答对。真正兜底的是代码层：

1. **执行前**：`backend/validators/sql_validator.py` 校验只读、单语句、表授权、指标口径；
2. **执行后**：`backend/validators/result_validator.py` 校验空结果、负值、比率越界、业务约束；
3. **回答后**：`backend/validators/evidence_validator.py` 校验结论里的数字能否在查询结果中找到。

模型生成的回答即使不遵守规则 6，第 3 步也会把它标记为「待复核」，而不是默认可信。
````


### `backend/agents/llm_sql_agent.py`

- 行数：447 ｜ 大小：20124 bytes ｜ 语言：python

```python
from __future__ import annotations

import os
import time
from typing import Any

import anthropic

from backend.agents.base import AgentResponse
from backend.agents.pipeline import PipelineTrace
from backend.optimization import cache_manager, context_manager, cost_tracker
from backend.optimization.prompt_compressor import build_optimized_context
from backend.tools.sql_executor import (
    DEFAULT_MAX_ROWS,
    QueryTimeoutError,
    UnsafeQueryError,
    run_query,
)
from backend.validators.evidence_validator import EvidenceStore, EvidenceValidator
from backend.validators.metric_bindings import primary_metric_for_question
from backend.validators.result_validator import validate_rows
from backend.validators.sql_validator import validate_sql

"""第二版 LLM SQL Agent（已接入可靠性校验与执行状态机）。

链路：
    用户问题
      → 意图 / 指标口径识别（metric_bindings + metrics_catalog）
      → Schema / 术语 / 口径检索（RAG）
      → LLM 生成 SQL
      → SQL 三层校验（只读 / 范围 / 口径）——不通过则不执行，把原因回喂模型修正
      → 执行（唯一入口 run_query，只读 + 超时 + 行数上限）
      → 结果质量校验（空结果 / NULL / 数值越界）
      → 结论生成
      → 结论证据校验（回答中的数字必须能在本次查询结果中找到）

每个节点写入 PipelineTrace；响应里同时返回 reliability（校验结论）与 claims
（结论 ↔ 证据绑定）。这样「Agent 说得对不对」不再只能靠肉眼判断。
"""

DEFAULT_MODEL = "claude-opus-5"

# 暴露给 LLM 的工具：在 SQLite 上跑只读 SQL
RUN_SQL_TOOL: dict[str, Any] = {
    "name": "run_sql",
    "description": (
        "在 SQLite 数据库上执行只读 SELECT 查询，返回结果行（JSON）。"
        "可能有多张表（内置 daily_metrics 与用户上传的表，表名见 system 上下文），可跨表 JOIN。"
        "只允许 SELECT，禁止任何写操作。"
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "sql": {
                "type": "string",
                "description": "SQLite 查询语句，仅 SELECT。用 ? 作参数占位不可用，直接把值写进 SQL。",
            }
        },
        "required": ["sql"],
        "additionalProperties": False,
    },
}

SYSTEM_PROMPT_TEMPLATE = """你是一个数据查询 SQL Agent。

数据库里可能有内置表（本地生活平台 daily_metrics）和用户上传的任意数据表。你的任务：
把用户的自然语言问题翻译成 SQL，用 run_sql 工具在 SQLite 上执行，然后基于返回结果用中文回答用户。

规则：
1. 只能用 run_sql 工具，且只能执行只读 SELECT。
2. 一次调用一个查询；拿到结果后直接基于真实数据回答，不要编造数字。
3. 回答要简洁、给出具体数值，例如「GMV 最高的是酒店，合计 ¥332,800」。
4. 如果一次查询不够，可以多轮调用工具，也可以跨表 JOIN。
5. 上下文里给出了所有可用表的表名和列结构，SQL 里用上下文给出的表名。
6. 回答中的每一个数字都必须来自 run_sql 的真实返回结果；不要估算、补全或使用记忆中的数字。
7. 如果查询结果不足以支撑结论，明确说明「数据不足」，不要用推测代替数据。

{context}"""


def _usage(u: Any) -> tuple[int, int, int]:
    return (
        getattr(u, "input_tokens", 0) or 0,
        getattr(u, "output_tokens", 0) or 0,
        getattr(u, "cache_read_input_tokens", 0) or 0,
    )


class LlmSqlAgent:
    """LLM 驱动的 SQL Agent。需要 ANTHROPIC_API_KEY。"""

    def __init__(self, model: str | None = None) -> None:
        self.model = model or os.environ.get("LLM_MODEL") or DEFAULT_MODEL
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            raise RuntimeError(
                "未设置 ANTHROPIC_API_KEY。第二版 LLM Agent 需要它；第一版手写 SQL 仍可用。"
            )
        # 支持第三方 Anthropic 兼容中转：设了 ANTHROPIC_BASE_URL 就走它
        base_url = os.environ.get("ANTHROPIC_BASE_URL")
        client_kwargs: dict[str, Any] = {"api_key": api_key}
        if base_url:
            client_kwargs["base_url"] = base_url
        self.client = anthropic.Anthropic(**client_kwargs)

    def answer(self, question: str, max_steps: int = 6) -> dict[str, Any]:
        """对一个问题跑完整 agent 循环，返回 trace + 最终回答 + 可靠性报告。"""
        question = (question or "").strip()
        trace = PipelineTrace(question)
        evidence_store = EvidenceStore()
        evidence_validator = EvidenceValidator(evidence_store)
        reliability: dict[str, Any] = {
            "sql_validations": [],
            "result_validations": [],
            "blocked_sql": 0,
            "evidence": None,
            "overall": "not_applicable",
        }

        # ---- 意图 + 指标口径 ----
        with trace.stage("intent", input_summary=question) as st:
            metric_key = primary_metric_for_question(question)
            st.output(f"命中指标口径：{metric_key}" if metric_key else "未命中指标口径")

        # ---- RAG：schema / 术语 / 口径（Prompt 压缩 + Schema Cache）----
        with trace.stage("schema_retrieval", input_summary=question) as st:
            compression = build_optimized_context(question)
            context = compression.text
            st.output(
                f"上下文 {compression.original_chars} → {compression.compressed_chars} 字符"
                f"（保留表：{', '.join(compression.kept_tables) or '无'}；"
                f"schema cache {'命中' if compression.schema_cache_hit else '未命中'}）"
            )

        system_prompt = SYSTEM_PROMPT_TEMPLATE.format(context=context)
        optimization: dict[str, Any] = {
            "strategy": "llm",
            "prompt_compression": compression.to_dict(),
            "context": {
                "dropped_messages": 0,
                "compacted_results": 0,
                "omitted_rows": 0,
            },
            "query_cache": {"hits": 0, "misses": 0},
        }
        total_cost = 0.0
        unknown_cost_calls = 0
        pricing_demo = False
        pricing_currency: str | None = None
        messages: list[dict[str, Any]] = [{"role": "user", "content": question}]
        steps: list[dict[str, Any]] = []
        total_input = total_output = total_cache_read = 0
        last_sql: str | None = None
        last_rows: list[dict[str, Any]] = []
        last_truncated = False
        executed_any = False
        response: Any = None

        for step in range(max_steps):
            # 多轮工具调用只保留最近 3 轮，首轮用户问题始终保留
            messages, trim_meta = context_manager.trim_messages(messages, keep_exchanges=3)
            optimization["context"]["dropped_messages"] += trim_meta["dropped_messages"]
            with trace.stage("llm_call", input_summary=f"第 {step + 1} 轮") as st:
                call_started = time.perf_counter()
                try:
                    response = self.client.messages.create(
                        model=self.model,
                        max_tokens=4096,
                        system=system_prompt,
                        tools=[RUN_SQL_TOOL],
                        messages=messages,
                    )
                except Exception as exc:  # noqa: BLE001 - 模型超时/网络错误要留痕
                    st.output(f"模型调用失败：{exc}")
                    trace.finish("failed")
                    return AgentResponse(
                        question=question,
                        mode="llm",
                        status="failed",
                        model=self.model,
                        error=f"模型调用失败：{exc}",
                        suggestions=["稍后重试", "切回规则模式 v1"],
                        reliability=self._finalize_reliability(reliability, "failed"),
                        trace=trace.to_dict(),
                        steps=steps,
                        optimization=optimization,
                    ).to_dict()
                latency_ms = (time.perf_counter() - call_started) * 1000
                inp, out, cache = _usage(response.usage)
                call = cost_tracker.record_call(
                    trace_id=trace.trace_id,
                    model=self.model,
                    usage={
                        "input_tokens": inp,
                        "output_tokens": out,
                        "cache_read_input_tokens": cache,
                    },
                    latency_ms=round(latency_ms, 1),
                )
                if call.get("cost") is None:
                    unknown_cost_calls += 1
                else:
                    total_cost += float(call["cost"])
                pricing_demo = pricing_demo or bool(call.get("demo"))
                pricing_currency = call.get("currency") or pricing_currency
                st.output(
                    f"stop_reason={response.stop_reason}，tokens in/out={inp}/{out}，"
                    f"cost={call.get('cost') if call.get('cost') is not None else '未配置价格'}"
                )
            total_input += inp
            total_output += out
            total_cache_read += cache

            text_parts = [b.text for b in response.content if getattr(b, "type", "") == "text"]
            tool_use_blocks = [b for b in response.content if getattr(b, "type", "") == "tool_use"]
            tool_uses = [{"name": b.name, "input": b.input} for b in tool_use_blocks]

            if response.stop_reason != "tool_use":
                trace.record_node(
                    "conclusion",
                    input_summary=f"第 {step + 1} 轮模型输出",
                    output_summary="".join(text_parts),
                )
                steps.append(
                    {"step": step, "assistant_text": "".join(text_parts), "tool_uses": []}
                )
                break

            tool_results = []
            result_blocks = []
            for block in tool_use_blocks:
                sql = (block.input or {}).get("sql", "")
                trace.record_node("sql_generation", input_summary="LLM tool_use", output_summary=sql)

                # ---- 第一层/第二层/第三层：SQL 校验 ----
                validation = validate_sql(sql, question=question, metric_key=metric_key)
                reliability["sql_validations"].append({**validation.to_dict(), "sql": sql})
                if not validation.passed:
                    reliability["blocked_sql"] += 1
                    trace.record_node(
                        "sql_validation",
                        status="failed",
                        input_summary=sql,
                        output_summary=validation.error_message(),
                    )
                    trace.record_node(
                        "error_repair",
                        input_summary="SQL 未通过校验",
                        output_summary="已把失败原因回喂模型，要求修正后重试",
                    )
                    result_str = (
                        "SQL 校验未通过，查询未执行。请修正后重试："
                        f"{validation.error_message()}"
                    )
                    tool_results.append(
                        {"sql": sql, "result": result_str, "row_count": 0, "blocked": True}
                    )
                    result_blocks.append(
                        {"type": "tool_result", "tool_use_id": block.id, "content": result_str}
                    )
                    continue

                trace.record_node(
                    "sql_validation",
                    status="success",
                    input_summary=sql,
                    output_summary=(
                        f"通过；{len(validation.warnings)} 条范围建议"
                        + (
                            "；" + "；".join(w.message for w in validation.warnings)
                            if validation.warnings
                            else ""
                        )
                    ),
                )

                # ---- SQL 执行（唯一入口；Query Cache 命中则跳过执行）----
                row_count = 0
                block_rows: list[dict[str, Any]] | None = None
                cached = cache_manager.get_query(sql, ())
                try:
                    if cached is not None:
                        optimization["query_cache"]["hits"] += 1
                        block_rows = cached.get("rows") or []
                        last_sql = sql
                        last_rows = block_rows
                        last_truncated = bool(cached.get("truncated"))
                        executed_any = True
                        row_count = len(block_rows)
                        trace.record_node(
                            "sql_execution",
                            status="success",
                            input_summary=sql,
                            output_summary=f"查询缓存命中，{row_count} 行（未重复执行 SQL）",
                        )
                    else:
                        optimization["query_cache"]["misses"] += 1
                        with trace.stage("sql_execution", input_summary=sql) as st:
                            result = run_query(sql)
                            st.output(
                                f"{len(result.rows)} 行，{result.elapsed_ms:.1f}ms，"
                                f"truncated={result.truncated}"
                            )
                        last_sql = sql
                        block_rows = result.rows
                        last_rows = result.rows
                        last_truncated = result.truncated
                        executed_any = True
                        row_count = len(result.rows)
                        cache_manager.put_query(
                            sql,
                            (),
                            rows=result.rows,
                            truncated=result.truncated,
                            elapsed_ms=result.elapsed_ms,
                        )
                    # 回喂模型的结果做行数 / 字符预算裁剪；完整结果仍在 evidence 中
                    result_str, compact_meta = context_manager.tool_result_text(block_rows)
                    optimization["context"]["compacted_results"] += 1
                    optimization["context"]["omitted_rows"] += compact_meta["omitted_rows"]
                    if last_truncated:
                        result_str += (
                            f"\n（注意：结果超过 {DEFAULT_MAX_ROWS} 行已被截断，"
                            f"以上只是前 {DEFAULT_MAX_ROWS} 行。如需精确答案请改用聚合或 LIMIT。）"
                        )
                except UnsafeQueryError as e:
                    result_str = f"查询被拒绝（非只读）：{e}"
                except QueryTimeoutError as e:
                    result_str = f"查询超时被中断：{e}"
                except Exception as e:  # noqa: BLE001 - 把 SQL 错误回喂给 LLM 自我纠正
                    result_str = f"执行出错：{e}"

                # ---- 结果质量校验 ----
                rv = validate_rows(
                    block_rows or [],
                    metric_key=metric_key,
                    truncated=last_truncated if block_rows is not None else False,
                )
                reliability["result_validations"].append({**rv, "sql": sql})
                trace.record_node(
                    "result_validation",
                    status="success" if rv["passed"] else "failed",
                    input_summary=f"{row_count} 行结果",
                    output_summary=f"passed={rv['passed']}，errors={rv['error_count']}，warnings={rv['warning_count']}",
                )

                if row_count:
                    evidence_store.add(
                        query=sql,
                        rows=last_rows,
                        result_summary=f"返回 {row_count} 行",
                    )

                tool_results.append({"sql": sql, "result": result_str, "row_count": row_count})
                result_blocks.append(
                    {"type": "tool_result", "tool_use_id": block.id, "content": result_str}
                )

            steps.append(
                {
                    "step": step,
                    "assistant_text": "".join(text_parts),
                    "tool_uses": tool_uses,
                    "tool_results": tool_results,
                }
            )
            messages.append({"role": "assistant", "content": response.content})
            messages.append({"role": "user", "content": result_blocks})

        final_text = ""
        if response is not None:
            final_text = "".join(
                getattr(b, "text", "") for b in response.content if getattr(b, "type", "") == "text"
            )

        # ---- 证据校验 ----
        with trace.stage(
            "evidence_validation", input_summary=f"{len(evidence_store)} 条查询证据"
        ) as st:
            evidence_report = evidence_validator.claims_from_text(final_text, metric=metric_key)
            st.output(
                f"conclusion {evidence_report['total']} 条，"
                f"verified {evidence_report['verified']} 条，"
                f"unverified {evidence_report['unverified']} 条"
            )
        reliability["evidence"] = evidence_report
        reliability["evidence_items"] = evidence_store.to_dict()

        if not final_text:
            status = "failed"
        elif not executed_any:
            status = "needs_clarification"
        elif not last_rows:
            status = "insufficient_data"
        else:
            status = "ok"

        trace.finish("success" if status == "ok" else status)
        return AgentResponse(
            question=question,
            mode="llm",
            status=status,
            suggestions=(
                []
                if status == "ok"
                else ["补全时间范围与维度", "换一种问法", "切回规则模式 v1"]
            ),
            model=self.model,
            steps=steps,
            sql=last_sql,
            rows=last_rows,
            truncated=last_truncated,
            answer=final_text or "（agent 未给出文本回答）",
            usage={
                "input_tokens": total_input,
                "output_tokens": total_output,
                "cache_read_input_tokens": total_cache_read,
                "estimated_cost": round(total_cost, 6),
                "cost_currency": pricing_currency,
                "pricing_demo": pricing_demo,
                "unknown_price_calls": unknown_cost_calls,
            },
            reliability=self._finalize_reliability(reliability, status),
            trace=trace.to_dict(),
            claims=evidence_report["claims"],
            optimization=optimization,
        ).to_dict()

    @staticmethod
    def _finalize_reliability(reliability: dict[str, Any], status: str) -> dict[str, Any]:
        """把 SQL / 结果 / 证据三类校验汇总成一个可读结论。"""
        if status != "ok":
            reliability["overall"] = "not_applicable"
            return reliability
        evidence = reliability.get("evidence") or {}
        result_failed = any(
            not item.get("passed", True) for item in reliability.get("result_validations", [])
        )
        if (
            reliability.get("blocked_sql")
            or result_failed
            or evidence.get("unverified")
        ):
            reliability["overall"] = "needs_review"
        else:
            reliability["overall"] = "trusted"
        return reliability
```


## 4. Telemetry


### `backend/analysis/telemetry.py`

- 行数：275 ｜ 大小：9933 bytes ｜ 语言：python

```python
from __future__ import annotations

import json
from datetime import datetime, timedelta
from typing import Any

from backend.database.connection import get_connection

"""产品埋点与反馈：让「产品效果评估」不是一句口号。

记录两类数据：
- product_events：页面访问、任务开始/完成/失败、报告生成等行为事件
- product_feedback：用户对回答/分析/报告的评分与文字反馈

基于这些数据计算任务完成率、平均任务耗时、功能使用分布、报告成功率、
CSAT 等产品指标。演示环境数据量小，指标只用于验证口径与埋点链路，
不代表真实用户表现——这一点会同时写在 API 返回和前端看板里。
"""

_EVENTS = "product_events"
_FEEDBACK = "product_feedback"


def _ensure_tables(conn) -> None:
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {_EVENTS} (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id  TEXT,
            event       TEXT NOT NULL,
            module      TEXT,
            page        TEXT,
            status      TEXT,
            duration_ms REAL,
            meta_json   TEXT,
            created_at  TEXT NOT NULL
        )
        """
    )
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {_FEEDBACK} (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id  TEXT,
            target_type TEXT NOT NULL,
            target_id   TEXT,
            rating      INTEGER,
            helpful     INTEGER,
            comment     TEXT,
            created_at  TEXT NOT NULL
        )
        """
    )


def record_event(entry: dict[str, Any]) -> int:
    """写入一条产品事件。event 必填；duration_ms 会被限制为非负。"""
    event = (entry.get("event") or "").strip()
    if not event:
        raise ValueError("event 不能为空")
    duration = entry.get("duration_ms")
    if duration is not None:
        duration = max(0.0, float(duration))
    conn = get_connection()
    try:
        _ensure_tables(conn)
        cur = conn.execute(
            f"""
            INSERT INTO {_EVENTS}
                (session_id, event, module, page, status, duration_ms, meta_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                entry.get("session_id"),
                event,
                entry.get("module"),
                entry.get("page"),
                entry.get("status"),
                duration,
                json.dumps(entry.get("meta") or {}, ensure_ascii=False),
                datetime.now().isoformat(timespec="seconds"),
            ),
        )
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()


def record_feedback(entry: dict[str, Any]) -> int:
    """写入一条反馈。rating 为 1-5，helpful 为 0/1。"""
    target_type = (entry.get("target_type") or "answer").strip()
    rating = entry.get("rating")
    if rating is not None:
        rating = int(rating)
        if not 1 <= rating <= 5:
            raise ValueError("rating 必须在 1-5 之间")
    helpful = entry.get("helpful")
    if helpful is not None:
        helpful = 1 if bool(helpful) else 0
    if rating is None and helpful is None and not entry.get("comment"):
        raise ValueError("反馈至少需要 rating、helpful 或 comment 之一")
    conn = get_connection()
    try:
        _ensure_tables(conn)
        cur = conn.execute(
            f"""
            INSERT INTO {_FEEDBACK}
                (session_id, target_type, target_id, rating, helpful, comment, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                entry.get("session_id"),
                target_type,
                entry.get("target_id"),
                rating,
                helpful,
                entry.get("comment"),
                datetime.now().isoformat(timespec="seconds"),
            ),
        )
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()


def list_feedback(limit: int = 20) -> list[dict[str, Any]]:
    conn = get_connection()
    try:
        _ensure_tables(conn)
        rows = conn.execute(
            f"SELECT * FROM {_FEEDBACK} ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def product_metrics(days: int = 30) -> dict[str, Any]:
    """聚合产品指标：完成率、耗时、功能使用、报告成功率、满意度。"""
    days = max(1, min(365, int(days)))
    since = (datetime.now() - timedelta(days=days)).isoformat(timespec="seconds")
    conn = get_connection()
    try:
        _ensure_tables(conn)
        events = [
            dict(r)
            for r in conn.execute(
                f"SELECT * FROM {_EVENTS} WHERE created_at >= ? ORDER BY id", (since,)
            ).fetchall()
        ]
        feedback = [
            dict(r)
            for r in conn.execute(
                f"SELECT * FROM {_FEEDBACK} WHERE created_at >= ? ORDER BY id", (since,)
            ).fetchall()
        ]
    finally:
        conn.close()

    def count(event: str) -> int:
        return sum(1 for e in events if e["event"] == event)

    started = count("task_started")
    completed = count("task_completed")
    failed = count("task_failed")
    finished = completed + failed
    # 分母取「发起数」与「有结束状态的任务数」的较大值：
    # 埋点可能漏掉 task_started（例如旧版本页面或手工测试），
    # 若只用 started 作分母，完成率会超过 100%，反而不可信。
    denominator = max(started, finished, completed)
    completion_rate = min(1.0, completed / denominator) if denominator else 0.0
    durations = [
        float(e["duration_ms"])
        for e in events
        if e["event"] == "task_completed" and e.get("duration_ms") is not None
    ]
    avg_duration_ms = sum(durations) / len(durations) if durations else 0.0

    # 功能使用：按模块统计完成的任务数
    module_counts: dict[str, int] = {}
    for e in events:
        if e["event"] == "task_completed":
            module = e.get("module") or "unknown"
            module_counts[module] = module_counts.get(module, 0) + 1
    feature_usage = [
        {"module": k, "tasks": v}
        for k, v in sorted(module_counts.items(), key=lambda kv: kv[1], reverse=True)
    ]

    # SQL 执行成功率：只统计确实生成了 SQL / 返回了错误的请求
    sql_events = [e for e in events if e["event"] == "sql_executed"]
    sql_success = sum(1 for e in sql_events if e.get("status") == "success")
    sql_attempts = len(sql_events)
    sql_success_rate = sql_success / sql_attempts if sql_attempts else 0.0

    # 报告生成成功率
    report_events = [e for e in events if e["event"] == "report_generated"]
    report_success = sum(1 for e in report_events if e.get("status") == "success")
    report_attempts = len(report_events)
    report_success_rate = report_success / report_attempts if report_attempts else 0.0

    # 满意度
    ratings = [f["rating"] for f in feedback if f.get("rating") is not None]
    helpful_flags = [f["helpful"] for f in feedback if f.get("helpful") is not None]
    csat = sum(ratings) / len(ratings) if ratings else 0.0
    helpful_rate = (
        sum(1 for h in helpful_flags if h == 1) / len(helpful_flags)
        if helpful_flags
        else 0.0
    )

    # 每日任务量
    daily: dict[str, dict[str, int]] = {}
    for e in events:
        if e["event"] not in ("task_started", "task_completed", "task_failed"):
            continue
        day = (e.get("created_at") or "")[:10]
        row = daily.setdefault(day, {"started": 0, "completed": 0, "failed": 0})
        row[e["event"].replace("task_", "")] += 1
    daily_tasks = [
        {"date": d, **v} for d, v in sorted(daily.items())
    ]

    by_target: dict[str, list[dict[str, Any]]] = {}
    for f in feedback:
        by_target.setdefault(f["target_type"], []).append(f)
    feedback_by_target = [
        {
            "target_type": k,
            "count": len(v),
            "avg_rating": round(
                sum(x["rating"] for x in v if x.get("rating") is not None)
                / max(1, sum(1 for x in v if x.get("rating") is not None)),
                2,
            ),
        }
        for k, v in by_target.items()
    ]

    return {
        "window_days": days,
        "has_data": bool(events or feedback),
        "task_completion_rate": round(completion_rate, 4),
        "tasks": {
            "started": started,
            "completed": completed,
            "failed": failed,
            "finished": finished,
            "denominator": denominator,
        },
        "avg_task_duration_ms": round(avg_duration_ms, 1),
        "sql_execution_success_rate": round(sql_success_rate, 4),
        "sql_executions": {
            "attempts": sql_attempts,
            "success": sql_success,
            "failed": sql_attempts - sql_success,
        },
        "feature_usage": feature_usage,
        "report_success_rate": round(report_success_rate, 4),
        "report_attempts": report_attempts,
        "report_success": report_success,
        "feedback_count": len(feedback),
        "csat": round(csat, 2),
        "helpful_rate": round(helpful_rate, 4),
        "feedback_by_target": feedback_by_target,
        "daily_tasks": daily_tasks,
        "recent_feedback": feedback[-10:][::-1],
        "notes": [
            "演示环境事件量小，指标仅用于验证埋点链路与口径，不代表真实用户表现。",
            "任务完成率按 task_completed / task_started 计算；无 started 事件时退回 completed / (completed + failed)。",
            "CSAT 为 1-5 分均值；主动反馈存在选择偏差，需结合可用性测试解读。",
        ],
    }
```


## 5. 数据库建表与迁移


### `backend/database/schema.sql`

- 行数：15 ｜ 大小：728 bytes ｜ 语言：sql

```sql
-- 本地生活平台每日指标表
-- 数据源：data/raw/life_platform_daily.csv
CREATE TABLE IF NOT EXISTS daily_metrics (
    date         TEXT NOT NULL,   -- 日期 YYYY-MM-DD
    city         TEXT NOT NULL,    -- 城市，如 天津/北京/上海/广州
    category     TEXT NOT NULL,   -- 品类，如 餐饮/酒店/美业/娱乐
    impressions  INTEGER NOT NULL, -- 曝光
    clicks       INTEGER NOT NULL, -- 点击
    orders       INTEGER NOT NULL, -- 订单数
    gmv          REAL NOT NULL,    -- GMV（元）
    PRIMARY KEY (date, city, category)
);

CREATE INDEX IF NOT EXISTS idx_daily_metrics_city ON daily_metrics(city);
CREATE INDEX IF NOT EXISTS idx_daily_metrics_category ON daily_metrics(category);
```


### `backend/database/schema_core.sql`

- 行数：195 ｜ 大小：8395 bytes ｜ 语言：sql

```sql
-- ============================================================================
-- DataInsight Studio · 统一业务数据底座（V2 核心库）
--
-- 分层原则：三层事实互不替代
--   1) events   —— 客户端行为事实：用户「做了什么」。
--                  用户点了支付按钮（payment_click）只说明点了，不代表支付成功。
--   2) orders   —— 服务端订单事实：订单「是否存在」。
--   3) payments —— 资金流水事实：钱「是否到账」。
--                  「支付是否成功」的唯一判据是 payments.pay_status = 'success'，
--                  任何报表都不允许用 events 推导支付成功。
--
-- 维度表：users / shops / products / experiments
-- 桥接表：sessions / order_items / experiment_assignments / experiment_metrics
--
-- 约定：
--   * 全局主键 user_id 贯穿所有事实表，用户主数据只有 users 一处
--   * 业务时间字段（*_time / *_date）= 业务发生时间；
--     系统时间字段（created_at / received_at）= 落库时间
--   * 所有外键列声明 REFERENCES；连接层开启 PRAGMA foreign_keys=ON 后强制生效
-- ============================================================================

-- ---------- 维度：商家 ----------
CREATE TABLE IF NOT EXISTS shops (
    shop_id   TEXT PRIMARY KEY,
    shop_name TEXT NOT NULL,
    city      TEXT NOT NULL,
    category  TEXT NOT NULL
);

-- ---------- 维度：用户 ----------
-- experiment_group 为历史冗余字段（便于旧版分析直接取分组）；
-- 实验分组的唯一事实来源是 experiment_assignments。
CREATE TABLE IF NOT EXISTS users (
    user_id          TEXT PRIMARY KEY,
    city             TEXT NOT NULL,
    experiment_group TEXT NOT NULL DEFAULT 'control',
    register_time    TEXT NOT NULL DEFAULT '2026-08-16T00:00:00',
    channel          TEXT NOT NULL DEFAULT 'organic',
    user_level       TEXT NOT NULL DEFAULT 'normal',
    status           TEXT NOT NULL DEFAULT 'active',
    created_at       TEXT NOT NULL DEFAULT '2026-08-16T00:00:00'
);

-- ---------- 桥接：访问会话 ----------
CREATE TABLE IF NOT EXISTS sessions (
    session_id TEXT PRIMARY KEY,
    user_id    TEXT NOT NULL REFERENCES users(user_id),
    started_at TEXT NOT NULL,
    ended_at   TEXT,
    device     TEXT NOT NULL DEFAULT 'app',
    channel    TEXT NOT NULL DEFAULT 'organic',
    city       TEXT,
    created_at TEXT NOT NULL
);

-- ---------- 事实：行为事件（客户端上报，可能丢失 / 重复 / 越界）----------
CREATE TABLE IF NOT EXISTS events (
    event_id       TEXT PRIMARY KEY,
    user_id        TEXT NOT NULL REFERENCES users(user_id),
    session_id     TEXT NOT NULL REFERENCES sessions(session_id),
    event_name     TEXT NOT NULL,
    schema_version INTEGER NOT NULL DEFAULT 1,
    event_time     TEXT NOT NULL,
    received_at    TEXT NOT NULL,
    properties_json TEXT NOT NULL DEFAULT '{}',
    source         TEXT NOT NULL DEFAULT 'client',
    created_at     TEXT NOT NULL
);

-- ---------- 事实：错误事件（校验不通过时留痕，不进主表）----------
CREATE TABLE IF NOT EXISTS event_errors (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id      TEXT,
    user_id       TEXT,
    session_id    TEXT,
    event_name    TEXT,
    event_time    TEXT,
    error_code    TEXT NOT NULL,
    error_message TEXT NOT NULL,
    payload_json  TEXT NOT NULL,
    created_at    TEXT NOT NULL
);

-- ---------- 维度：商品（本地生活团购 / 到店服务 SKU）----------
CREATE TABLE IF NOT EXISTS products (
    product_id   TEXT PRIMARY KEY,
    shop_id      TEXT NOT NULL REFERENCES shops(shop_id),
    product_name TEXT NOT NULL,
    category     TEXT NOT NULL,
    city         TEXT NOT NULL,
    list_price   REAL NOT NULL,
    status       TEXT NOT NULL DEFAULT 'active',
    created_at   TEXT NOT NULL
);

-- ---------- 事实：订单（服务端）----------
-- city / category 是下单时刻的冗余快照，避免分析时每次 JOIN shops。
CREATE TABLE IF NOT EXISTS orders (
    order_id      TEXT PRIMARY KEY,
    user_id       TEXT NOT NULL REFERENCES users(user_id),
    shop_id       TEXT NOT NULL REFERENCES shops(shop_id),
    order_date    TEXT NOT NULL,
    order_time    TEXT NOT NULL,
    order_status  TEXT NOT NULL,
    pay_status    TEXT NOT NULL,
    total_amount  REAL NOT NULL,
    refund_amount REAL NOT NULL DEFAULT 0,
    city          TEXT NOT NULL,
    category      TEXT NOT NULL,
    channel       TEXT NOT NULL DEFAULT 'organic',
    created_at    TEXT NOT NULL
);

-- ---------- 事实：订单明细（一单多商品）----------
CREATE TABLE IF NOT EXISTS order_items (
    order_item_id TEXT PRIMARY KEY,
    order_id      TEXT NOT NULL REFERENCES orders(order_id),
    product_id    TEXT NOT NULL REFERENCES products(product_id),
    quantity      INTEGER NOT NULL,
    unit_price    REAL NOT NULL,
    amount        REAL NOT NULL,
    created_at    TEXT NOT NULL
);

-- ---------- 事实：支付流水（资金事实）----------
CREATE TABLE IF NOT EXISTS payments (
    payment_id     TEXT PRIMARY KEY,
    order_id       TEXT NOT NULL REFERENCES orders(order_id),
    user_id        TEXT NOT NULL REFERENCES users(user_id),
    pay_method     TEXT NOT NULL,
    pay_status     TEXT NOT NULL,
    pay_amount     REAL NOT NULL,
    paid_at        TEXT,
    failure_reason TEXT,
    created_at     TEXT NOT NULL
);

-- ---------- 维度：实验配置 ----------
CREATE TABLE IF NOT EXISTS experiments (
    experiment_id     TEXT PRIMARY KEY,
    name              TEXT NOT NULL,
    hypothesis        TEXT NOT NULL,
    status            TEXT NOT NULL,
    start_date        TEXT NOT NULL,
    end_date          TEXT,
    traffic_ratio     REAL NOT NULL DEFAULT 1.0,
    primary_metric    TEXT NOT NULL,
    guardrail_metrics TEXT NOT NULL DEFAULT '[]',
    alpha             REAL NOT NULL DEFAULT 0.05,
    power             REAL NOT NULL DEFAULT 0.8,
    mde               REAL,
    variants_json     TEXT NOT NULL,
    owner             TEXT NOT NULL DEFAULT '增长实验组',
    created_at        TEXT NOT NULL
);

-- ---------- 事实：实验分组（随机分流落地）----------
CREATE TABLE IF NOT EXISTS experiment_assignments (
    experiment_id TEXT NOT NULL REFERENCES experiments(experiment_id),
    user_id       TEXT NOT NULL REFERENCES users(user_id),
    variant       TEXT NOT NULL,
    assigned_at   TEXT NOT NULL,
    PRIMARY KEY (experiment_id, user_id)
);

-- ---------- 事实：实验指标结果（每个变体每个指标的落库结果）----------
CREATE TABLE IF NOT EXISTS experiment_metrics (
    metric_id     TEXT PRIMARY KEY,
    experiment_id TEXT NOT NULL REFERENCES experiments(experiment_id),
    variant       TEXT NOT NULL,
    metric_name   TEXT NOT NULL,
    metric_value  REAL NOT NULL,
    sample_size   INTEGER NOT NULL,
    computed_at   TEXT NOT NULL,
    UNIQUE (experiment_id, variant, metric_name)
);

-- ============================================================================
-- 索引
-- ============================================================================
CREATE INDEX IF NOT EXISTS idx_events_user_time   ON events(user_id, event_time);
CREATE INDEX IF NOT EXISTS idx_events_session     ON events(session_id);
CREATE INDEX IF NOT EXISTS idx_events_name_time   ON events(event_name, event_time);
CREATE INDEX IF NOT EXISTS idx_events_time        ON events(event_time);
CREATE INDEX IF NOT EXISTS idx_sessions_user      ON sessions(user_id, started_at);
CREATE INDEX IF NOT EXISTS idx_sessions_started   ON sessions(started_at);
CREATE INDEX IF NOT EXISTS idx_orders_user        ON orders(user_id, order_date);
CREATE INDEX IF NOT EXISTS idx_orders_date        ON orders(order_date);
CREATE INDEX IF NOT EXISTS idx_orders_pay_status  ON orders(pay_status, order_date);
CREATE INDEX IF NOT EXISTS idx_order_items_order  ON order_items(order_id);
CREATE INDEX IF NOT EXISTS idx_order_items_product ON order_items(product_id);
CREATE INDEX IF NOT EXISTS idx_payments_order     ON payments(order_id);
CREATE INDEX IF NOT EXISTS idx_payments_status    ON payments(pay_status, paid_at);
CREATE INDEX IF NOT EXISTS idx_assignments_user   ON experiment_assignments(user_id);
CREATE INDEX IF NOT EXISTS idx_event_errors_code  ON event_errors(error_code, created_at);
```


### `backend/database/migrate.py`

- 行数：163 ｜ 大小：6332 bytes ｜ 语言：python

```python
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
```


### `backend/database/seed.py`

- 行数：38 ｜ 大小：1078 bytes ｜ 语言：python

```python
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
```


### `backend/database/seed_core.py`

- 行数：749 ｜ 大小：28716 bytes ｜ 语言：python

```python
from __future__ import annotations

import json
import random
import sqlite3
from datetime import date, datetime, timedelta

from backend.database.connection import get_connection
from backend.experiments.randomization import assign_variant

"""统一业务底座的确定性演示数据（90 天行为 + 交易事实）。

设计要点——三层事实必须**真的**是三层，否则「点击支付 ≠ 支付成功」只是口号：

- `events`   客户端行为事实。用户在 App 里的每一次动作，包括 add_cart、
              order_submit、pay_click、pay_success。
- `orders`   服务端订单事实。只有真正落库的订单才有行。
- `payments` 资金流水事实。支付成功与否只由 payments.pay_status 说了算。

数据里刻意埋了三种「不一致」，用来验证上层分析有没有偷懒：

1. **支付失败**：12 位买家各有一笔支付失败的订单（订单存在、pay_click 事件存在、
   但没有成功支付流水）。→ 漏斗的「支付成功」环节必须读 payments，
   读 events 会多算；GMV 口径只算成功支付，读 orders 的全部金额会多算。
2. **客户端误报**：其中 2 笔失败支付还上报了 pay_success 事件。→ 事件不是真相，
   数据质量检查必须能把它揪出来。
3. **未成单**：480 位只逛不买的用户会走到 add_cart 但不 order_submit，
   → 漏斗在 add_cart → order_submit 处有真实损耗。

窗口：2026-07-17 ~ 2026-09-14（90 天），末日与 daily_metrics 的最后一天对齐，
保证「最近 7 天」在两层数据里指的是同一段时间。

所有随机数都走固定种子，任何人重跑得到同一份数据。
"""

SEED = 20260901
WINDOW_DAYS = 90
END_DATE = date(2026, 9, 14)
START_DATE = END_DATE - timedelta(days=WINDOW_DAYS - 1)

CITIES = ("天津", "北京", "上海", "广州")
CATEGORIES = ("餐饮", "酒店", "美业", "娱乐")
BASE_PRICE = {"餐饮": 80.0, "酒店": 250.0, "美业": 150.0, "娱乐": 120.0}
CHANNELS = ("organic", "ads", "search", "social", "referral")
DEVICES = ("iOS", "Android", "H5", "mini_program")
USER_LEVELS = ("normal", "silver", "gold")

# 买家（老库口径：120 位，各 10 笔成交）+ 浏览型用户（只逛不买）
BUYER_COUNT = 120
BROWSER_COUNT = 480
TOTAL_USERS = BUYER_COUNT + BROWSER_COUNT

# 买家除老库的 10 笔之外，再补 4 笔更早的历史订单，让 cohort 有回看空间
HISTORY_ORDERS_PER_BUYER = 4

# 支付失败订单：每组 6 位买家各 1 笔，保证两组「成功订单数」完全一致
FAILED_PAYMENT_USERS_PER_GROUP = 6
# 其中 2 笔额外上报 pay_success 事件（客户端误报），用于数据质量检查
MISREPORT_PAYMENT_COUNT = 2

BUSINESS_EXPERIMENT_ID = "exp_checkout_uplift_2026_09"
EXPERIMENT_SALT = "di-biz-v1"
VARIANTS = (("control", 0.5), ("treatment", 0.5))
TREATMENT_LIFT = 1.08  # treatment 组客单价高约 8%，用于演示显著差异


# --------------------------------------------------------------------------
# 时间与工具
# --------------------------------------------------------------------------

def date_of(index: int) -> date:
    return START_DATE + timedelta(days=index)


def iso(day: date, hour: int, minute: int, second: int = 0) -> str:
    return f"{day.isoformat()}T{hour:02d}:{minute:02d}:{second:02d}"


def _daily(date_str: str) -> str:
    return f"{date_str}T00:00:00"


# --------------------------------------------------------------------------
# 维度数据
# --------------------------------------------------------------------------

def _shops() -> list[tuple]:
    """24 家商家：每城市 6 家，品类轮转。沿用老库 id 与命名。"""
    shops = []
    idx = 0
    for city in CITIES:
        for i in range(6):
            idx += 1
            category = CATEGORIES[i % len(CATEGORIES)]
            shops.append((f"s{idx:03d}", f"{city}{category}{i + 1}店", city, category))
    return shops


def _products(shops: list[tuple]) -> list[tuple]:
    """每个商家 3 个团购/到店 SKU，标价围绕品类基准价浮动。"""
    rng = random.Random(SEED + 1)
    products = []
    for shop_id, shop_name, city, category in shops:
        for k in range(3):
            product_id = f"P{shop_id[1:]}{k + 1:02d}"
            list_price = round(BASE_PRICE[category] * rng.uniform(0.8, 1.2), 2)
            products.append(
                (
                    product_id,
                    shop_id,
                    f"{shop_name}·套餐{k + 1}",
                    category,
                    city,
                    list_price,
                    "active",
                    _daily(START_DATE.isoformat()),
                )
            )
    return products


def _users() -> list[dict]:
    """600 位用户：120 位买家（含老库 1200 笔成交口径）+ 480 位只逛不买。"""
    rng = random.Random(SEED + 2)
    users: list[dict] = []
    for i in range(TOTAL_USERS):
        user_id = f"u{i + 1:04d}"
        city = CITIES[i % len(CITIES)]
        # 买家集中在窗口早期注册（与老库 7 天成交窗口衔接），
        # 浏览型用户注册更晚 —— cohort 才有层次，活跃/留存曲线才有形状
        register_idx = rng.randint(0, 12) if i < BUYER_COUNT else rng.randint(0, 60)
        kind = "buyer" if i < BUYER_COUNT else "browser"
        group = assign_variant(
            user_id, BUSINESS_EXPERIMENT_ID, dict(VARIANTS), salt=EXPERIMENT_SALT
        )
        users.append(
            {
                "user_id": user_id,
                "city": city,
                "experiment_group": group,
                "register_time": iso(
                    date_of(register_idx), rng.randint(8, 22), rng.randint(0, 59)
                ),
                "channel": CHANNELS[rng.randrange(len(CHANNELS))],
                "user_level": USER_LEVELS[rng.randrange(len(USER_LEVELS))],
                "status": "active",
                "kind": kind,
                "register_idx": register_idx,
            }
        )
    return users


# --------------------------------------------------------------------------
# 交易事实：订单 → 明细 → 支付
# --------------------------------------------------------------------------

def _make_order(
    order_id: str,
    user: dict,
    shop_id: str,
    category: str,
    order_date: date,
    hour: int,
    minute: int,
    amount: float,
    pay_status: str,
    source: str,
) -> dict:
    return {
        "order_id": order_id,
        "user_id": user["user_id"],
        "shop_id": shop_id,
        "order_date": order_date.isoformat(),
        "order_time": iso(order_date, hour, minute),
        "order_status": "completed" if pay_status == "success" else "cancelled",
        "pay_status": pay_status,
        "total_amount": amount,
        "refund_amount": 0.0,
        "city": user["city"],
        "category": category,
        "channel": user["channel"],
        "source": source,
        "variant": user["experiment_group"],
    }


class _OrderIdSeq:
    """共享订单号计数器：三类订单（老库 / 历史 / 失败）共用一个序列，
    避免各自从 1 起号导致 ID 冲突、INSERT OR REPLACE 互相覆盖。"""

    def __init__(self) -> None:
        self.n = 0

    def next(self) -> str:
        self.n += 1
        return f"ORD{self.n:06d}"


def _legacy_orders(
    users: list[dict], shops: list[tuple], seq: _OrderIdSeq
) -> list[dict]:
    """老库口径的成交：120 位买家 × 10 笔，集中在最近 7 天。

    数值口径与老 seed_business 一致（品类基准价 × 0.7~1.3，treatment ×1.08），
    保证经营分析与 A/B 实验的结论保持稳定。
    """
    rng = random.Random(SEED + 3)
    city_shops: dict[str, list[tuple[str, str]]] = {}
    for sid, _, scity, scat in shops:
        city_shops.setdefault(scity, []).append((sid, scat))

    dates = [f"2026-09-{d:02d}" for d in range(8, 15)]
    orders: list[dict] = []
    for user in users:
        if user["kind"] != "buyer":
            continue
        for _ in range(10):
            shop_id, category = rng.choice(city_shops[user["city"]])
            amount = round(
                BASE_PRICE[category]
                * rng.uniform(0.7, 1.3)
                * (TREATMENT_LIFT if user["experiment_group"] == "treatment" else 1.0),
                2,
            )
            order_date = date.fromisoformat(rng.choice(dates))
            orders.append(
                _make_order(
                    seq.next(),
                    user,
                    shop_id,
                    category,
                    order_date,
                    rng.randint(8, 23),
                    rng.randint(0, 59),
                    amount,
                    "success",
                    "legacy",
                )
            )
    return orders


def _history_orders(
    users: list[dict], shops: list[tuple], seq: _OrderIdSeq
) -> list[dict]:
    """买家更早的历史订单：让 90 天窗口内的订单与 cohort 都能回看。"""
    rng = random.Random(SEED + 4)
    city_shops: dict[str, list[tuple[str, str]]] = {}
    for sid, _, scity, scat in shops:
        city_shops.setdefault(scity, []).append((sid, scat))

    orders: list[dict] = []
    for user in users:
        if user["kind"] != "buyer":
            continue
        used_days: set[int] = set()
        for _ in range(HISTORY_ORDERS_PER_BUYER):
            idx = rng.randint(user["register_idx"], WINDOW_DAYS - 8)
            while idx in used_days:
                idx = rng.randint(user["register_idx"], WINDOW_DAYS - 8)
            used_days.add(idx)
            shop_id, category = rng.choice(city_shops[user["city"]])
            amount = round(
                BASE_PRICE[category]
                * rng.uniform(0.7, 1.3)
                * (TREATMENT_LIFT if user["experiment_group"] == "treatment" else 1.0),
                2,
            )
            orders.append(
                _make_order(
                    seq.next(),
                    user,
                    shop_id,
                    category,
                    date_of(idx),
                    rng.randint(8, 23),
                    rng.randint(0, 59),
                    amount,
                    "success",
                    "app",
                )
            )
    return orders


def _failed_payment_orders(
    users: list[dict], shops: list[tuple], seq: _OrderIdSeq
) -> list[dict]:
    """每组 6 位买家各加一笔「支付失败」订单。

    两组人数相同 → 两组的成功订单数完全一致，A/B 的人均订单数护栏不会被污染。
    其中 2 笔额外标记为「客户端误报成功」，供数据质量检查演示。
    """
    rng = random.Random(SEED + 6)
    by_group: dict[str, list[dict]] = {}
    for user in users:
        if user["kind"] == "buyer":
            by_group.setdefault(user["experiment_group"], []).append(user)

    city_shops: dict[str, list[tuple[str, str]]] = {}
    for sid, _, scity, scat in shops:
        city_shops.setdefault(scity, []).append((sid, scat))

    failed: list[dict] = []
    for group, members in sorted(by_group.items()):
        for user in rng.sample(members, FAILED_PAYMENT_USERS_PER_GROUP):
            shop_id, category = rng.choice(city_shops[user["city"]])
            amount = round(BASE_PRICE[category] * rng.uniform(0.7, 1.3), 2)
            order = _make_order(
                seq.next(),
                user,
                shop_id,
                category,
                date_of(rng.randint(WINDOW_DAYS - 7, WINDOW_DAYS - 1)),
                rng.randint(8, 23),
                rng.randint(0, 59),
                amount,
                "failed",
                "app",
            )
            failed.append(order)

    # 挑 2 笔失败订单，模拟「客户端误报支付成功」
    rng.shuffle(failed)
    for order in failed[:MISREPORT_PAYMENT_COUNT]:
        order["misreport_pay_success"] = True
    return failed


def _order_items(orders: list[dict], products: list[tuple]) -> list[tuple]:
    """订单明细：明细金额之和恒等于订单金额（可校验的硬约束）。"""
    rng = random.Random(SEED + 5)
    by_shop: dict[str, list[tuple]] = {}
    for p in products:
        by_shop.setdefault(p[1], []).append(p)

    items: list[tuple] = []
    for order in orders:
        candidates = by_shop.get(order["shop_id"], [])
        if not candidates:
            continue
        if order["source"] == "legacy":
            # 老库只有「一单一个品类」的扁平数据：明细金额取订单实际成交额
            items.append(
                (
                    f"ITM{order['order_id'][3:]}-1",
                    order["order_id"],
                    candidates[0][0],
                    1,
                    order["total_amount"],
                    order["total_amount"],
                    order["order_time"],
                )
            )
            continue
        n = rng.randint(1, 3)
        chosen = rng.sample(candidates, min(n, len(candidates)))
        remaining = order["total_amount"]
        for i, p in enumerate(chosen):
            if i == len(chosen) - 1:
                amount = round(remaining, 2)
            else:
                amount = round(order["total_amount"] * rng.uniform(0.3, 0.6), 2)
                remaining = round(remaining - amount, 2)
            items.append(
                (
                    f"ITM{order['order_id'][3:]}-{i + 1}",
                    order["order_id"],
                    p[0],
                    1,
                    amount,
                    amount,
                    order["order_time"],
                )
            )
    return items


def _payments(orders: list[dict]) -> list[tuple]:
    """支付流水：订单成功 → success；失败订单 → failed 且没有 paid_at。"""
    rows = []
    for order in orders:
        success = order["pay_status"] == "success"
        rows.append(
            (
                f"PAY{order['order_id'][3:]}",
                order["order_id"],
                order["user_id"],
                "wechat" if success else "alipay",
                "success" if success else "failed",
                order["total_amount"],
                order["order_time"] if success else None,
                None if success else "用户支付超时",
                order["order_time"],
            )
        )
    return rows


# --------------------------------------------------------------------------
# 行为事实：会话 + 事件
# --------------------------------------------------------------------------

def _sessions_and_events(
    users: list[dict], orders: list[dict], rng: random.Random
) -> tuple[list[tuple], list[tuple]]:
    """生成 90 天的会话与事件。

    事件流必须与订单事实对得上：
    - 有订单的当天，对应会话里出现 order_submit / pay_click / pay_success
    - 只逛不买的用户，最多走到 add_cart
    - 支付失败订单也有 pay_click 事件（点了但没付成功）
    - 少数失败订单还上报 pay_success（客户端误报）
    """
    orders_by_user_day: dict[tuple[str, str], list[dict]] = {}
    for order in orders:
        orders_by_user_day.setdefault((order["user_id"], order["order_date"]), []).append(order)

    sessions: list[tuple] = []
    events: list[tuple] = []
    session_seq = 0
    event_seq = 0

    for user in users:
        # 活跃画像：重度/中度/轻度，叠加随窗口推进的轻微衰减
        profile = rng.random()
        if profile < 0.3:
            base_active, sessions_per_day = 0.78, 2
        elif profile < 0.75:
            base_active, sessions_per_day = 0.46, 1
        else:
            base_active, sessions_per_day = 0.18, 1
        if user["kind"] == "buyer":
            base_active = min(0.95, base_active + 0.12)

        for idx in range(user["register_idx"], WINDOW_DAYS):
            day = date_of(idx)
            decay = 1.0 - 0.25 * (idx / WINDOW_DAYS)
            if rng.random() > base_active * decay:
                continue

            day_orders = orders_by_user_day.get((user["user_id"], day.isoformat()), [])
            n_sessions = max(sessions_per_day if rng.random() < 0.35 else 1, len(day_orders))
            for s in range(n_sessions):
                session_seq += 1
                session_id = f"ses{session_seq:07d}"
                started = iso(day, rng.randint(7, 22), rng.randint(0, 59))
                ended_dt = datetime.fromisoformat(started) + timedelta(
                    seconds=rng.randint(30, 900)
                )
                sessions.append(
                    (
                        session_id,
                        user["user_id"],
                        started,
                        ended_dt.isoformat(timespec="seconds"),
                        DEVICES[rng.randrange(len(DEVICES))],
                        user["channel"],
                        user["city"],
                        started,
                    )
                )

                order = day_orders[s] if s < len(day_orders) else None
                cursor = datetime.fromisoformat(started)

                def emit(name: str, props: dict, offset: int) -> None:
                    nonlocal event_seq
                    event_seq += 1
                    t = cursor + timedelta(seconds=offset)
                    events.append(
                        (
                            f"evt_{event_seq:08d}",
                            user["user_id"],
                            session_id,
                            name,
                            1,
                            t.isoformat(timespec="seconds"),
                            t.isoformat(timespec="seconds"),
                            json.dumps(props, ensure_ascii=False),
                            "client",
                            t.isoformat(timespec="seconds"),
                        )
                    )

                emit("app_launch", {"source": user["channel"], "device": "app"}, 0)
                offset = rng.randint(3, 25)
                if rng.random() < 0.86:
                    emit(
                        "page_view",
                        {"page": rng.choice(("home", "feed", "search")), "module": "main"},
                        offset,
                    )
                    offset += rng.randint(3, 20)
                if rng.random() < 0.62:
                    emit("category_view", {"category": rng.choice(CATEGORIES)}, offset)
                    offset += rng.randint(3, 20)

                if order is not None:
                    # 有订单：走到下单 → 点支付 → （成功才报 pay_success）
                    product_id = f"P{order['shop_id'][1:]}01"
                    emit(
                        "product_view",
                        {
                            "product_id": product_id,
                            "category": order["category"],
                            "position": rng.randint(1, 20),
                            "source": "category",
                        },
                        offset,
                    )
                    offset += rng.randint(4, 30)
                    emit("add_cart", {"product_id": product_id, "quantity": 1}, offset)
                    offset += rng.randint(4, 30)
                    emit(
                        "order_submit",
                        {
                            "order_id": order["order_id"],
                            "amount": order["total_amount"],
                            "item_count": 1,
                        },
                        offset,
                    )
                    offset += rng.randint(3, 25)
                    emit(
                        "pay_click",
                        {
                            "order_id": order["order_id"],
                            "amount": order["total_amount"],
                            "pay_method": "wechat",
                        },
                        offset,
                    )
                    offset += rng.randint(3, 20)
                    if order["pay_status"] == "success" or order.get("misreport_pay_success"):
                        emit(
                            "pay_success",
                            {"order_id": order["order_id"], "amount": order["total_amount"]},
                            offset,
                        )
                    continue

                # 无订单：最多走到加购，之后流失
                if rng.random() < 0.58:
                    product_id = f"P{rng.randint(1, 24):03d}{rng.randint(1, 3):02d}"
                    emit(
                        "product_view",
                        {
                            "product_id": product_id,
                            "category": rng.choice(CATEGORIES),
                            "position": rng.randint(1, 20),
                            "source": rng.choice(("category", "search", "feed")),
                        },
                        offset,
                    )
                    offset += rng.randint(4, 30)
                    if rng.random() < 0.34:
                        emit(
                            "add_cart",
                            {"product_id": product_id, "quantity": rng.randint(1, 2)},
                            offset,
                        )

    return sessions, events


# --------------------------------------------------------------------------
# 实验层
# --------------------------------------------------------------------------

def _experiments() -> list[tuple]:
    return [
        (
            BUSINESS_EXPERIMENT_ID,
            "结算页改版实验",
            "简化结算路径可降低下单摩擦，从而提升人均 GMV。",
            "completed",
            (START_DATE + timedelta(days=30)).isoformat(),
            END_DATE.isoformat(),
            1.0,
            "人均 GMV",
            json.dumps(["人均订单数", "客单价", "支付成功率"], ensure_ascii=False),
            0.05,
            0.8,
            0.08,
            json.dumps([{"name": n, "weight": w} for n, w in VARIANTS], ensure_ascii=False),
            "增长实验组",
            _daily(START_DATE.isoformat()),
        )
    ]


def _assignments(users: list[dict]) -> list[tuple]:
    return [
        (
            BUSINESS_EXPERIMENT_ID,
            user["user_id"],
            user["experiment_group"],
            _daily(user["register_time"][:10]),
        )
        for user in users
    ]


def _experiment_metrics(orders: list[dict]) -> list[tuple]:
    """每个变体的主指标与护栏指标落库结果（实验结束后 T+1 写入）。"""
    from backend.experiments.metric_analysis import variant_metric_summary

    summary = variant_metric_summary(orders)
    rows = []
    for group, metrics in summary.items():
        for metric_name, (value, sample) in metrics.items():
            rows.append(
                (
                    f"METRIC-{BUSINESS_EXPERIMENT_ID}-{group}-{metric_name}",
                    BUSINESS_EXPERIMENT_ID,
                    group,
                    metric_name,
                    round(float(value), 4),
                    int(sample),
                    _daily(END_DATE.isoformat()),
                )
            )
    return rows


# --------------------------------------------------------------------------
# 落库
# --------------------------------------------------------------------------

def _has_data(conn: sqlite3.Connection, table: str) -> bool:
    try:
        return conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] > 0
    except sqlite3.OperationalError:
        return False


def ensure_core_data() -> dict[str, int]:
    """幂等生成统一业务底座的演示数据。返回各表行数。"""
    conn = get_connection()
    try:
        if _has_data(conn, "orders") and _has_data(conn, "events"):
            return _counts(conn)

        rng = random.Random(SEED)
        shops = _shops()
        products = _products(shops)
        users = _users()

        seq = _OrderIdSeq()
        legacy = _legacy_orders(users, shops, seq)
        history = _history_orders(users, shops, seq)
        failed = _failed_payment_orders(users, shops, seq)
        orders = legacy + history + failed
        items = _order_items(orders, products)
        payments = _payments(orders)
        sessions, events = _sessions_and_events(users, orders, rng)

        conn.executemany(
            "INSERT OR REPLACE INTO shops (shop_id, shop_name, city, category) VALUES (?, ?, ?, ?)",
            shops,
        )
        conn.executemany(
            "INSERT OR REPLACE INTO products (product_id, shop_id, product_name, category, city, "
            "list_price, status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            products,
        )
        conn.executemany(
            "INSERT OR REPLACE INTO users (user_id, city, experiment_group, register_time, channel, "
            "user_level, status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            [
                (
                    u["user_id"], u["city"], u["experiment_group"], u["register_time"],
                    u["channel"], u["user_level"], u["status"], u["register_time"],
                )
                for u in users
            ],
        )
        conn.executemany(
            "INSERT OR REPLACE INTO orders (order_id, user_id, shop_id, order_date, order_time, "
            "order_status, pay_status, total_amount, refund_amount, city, category, channel, "
            "created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [
                (
                    o["order_id"], o["user_id"], o["shop_id"], o["order_date"], o["order_time"],
                    o["order_status"], o["pay_status"], o["total_amount"], o["refund_amount"],
                    o["city"], o["category"], o["channel"], o["order_time"],
                )
                for o in orders
            ],
        )
        conn.executemany(
            "INSERT OR REPLACE INTO order_items (order_item_id, order_id, product_id, quantity, "
            "unit_price, amount, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            items,
        )
        conn.executemany(
            "INSERT OR REPLACE INTO payments (payment_id, order_id, user_id, pay_method, pay_status, "
            "pay_amount, paid_at, failure_reason, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            payments,
        )
        conn.executemany(
            "INSERT OR REPLACE INTO sessions (session_id, user_id, started_at, ended_at, device, "
            "channel, city, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            sessions,
        )
        conn.executemany(
            "INSERT OR REPLACE INTO events (event_id, user_id, session_id, event_name, schema_version, "
            "event_time, received_at, properties_json, source, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            events,
        )
        conn.executemany(
            "INSERT OR REPLACE INTO experiments (experiment_id, name, hypothesis, status, start_date, "
            "end_date, traffic_ratio, primary_metric, guardrail_metrics, alpha, power, mde, "
            "variants_json, owner, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            _experiments(),
        )
        conn.executemany(
            "INSERT OR REPLACE INTO experiment_assignments (experiment_id, user_id, variant, "
            "assigned_at) VALUES (?, ?, ?, ?)",
            _assignments(users),
        )
        conn.executemany(
            "INSERT OR REPLACE INTO experiment_metrics (metric_id, experiment_id, variant, metric_name, "
            "metric_value, sample_size, computed_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            _experiment_metrics(orders),
        )
        conn.commit()
        return _counts(conn)
    finally:
        conn.close()


def _counts(conn: sqlite3.Connection) -> dict[str, int]:
    out: dict[str, int] = {}
    for table in (
        "shops", "products", "users", "sessions", "events",
        "orders", "order_items", "payments",
        "experiments", "experiment_assignments", "experiment_metrics",
    ):
        out[table] = int(conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])
    return out


def data_window() -> dict[str, str]:
    """演示数据覆盖的时间窗口（供 API 与文档引用）。"""
    return {"start": START_DATE.isoformat(), "end": END_DATE.isoformat()}
```


### `backend/database/seed_business.py`

- 行数：132 ｜ 大小：4942 bytes ｜ 语言：python

```python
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
```


### `backend/database/seed_ecommerce.py`

- 行数：95 ｜ 大小：3603 bytes ｜ 语言：python

```python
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

**表名带 ec_ 前缀**：这套数据是数码商品电商，和本地生活平台的商品/订单是两条
业务线。同名不同义的表是指标口径混乱最常见的来源——LLM 看到 `orders` 时无法判断
该查哪张表，人写 SQL 时同样会踩。因此电商演示表统一改名 ec_products /
ec_orders / ec_traffic / ec_ads / ec_reviews，把干净的 products / orders
留给本地生活平台的统一业务底座。改名由 migrate.py 完成，数据不丢。
"""

ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT_DIR / "data" / "raw"

# CSV 文件名 → 库内表名
ECOMMERCE_TABLES: dict[str, str] = {
    "products": "ec_products",
    "orders": "ec_orders",
    "traffic": "ec_traffic",
    "ads": "ec_ads",
    "reviews": "ec_reviews",
}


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
    """幂等灌入电商表。返回 {表名: 行数}。"""
    conn = get_connection()
    try:
        counts: dict[str, int] = {}
        for csv_name, table_name in ECOMMERCE_TABLES.items():
            path = DATA_DIR / f"{csv_name}.csv"
            if not path.exists():
                continue
            with path.open("r", encoding="utf-8-sig", newline="") as f:
                rows = list(csv.DictReader(f))
            if not rows:
                continue

            # 幂等：表已有数据则跳过（与 daily_metrics 一致）
            try:
                existing = conn.execute(f'SELECT COUNT(*) FROM "{table_name}"').fetchone()[0]
            except sqlite3.OperationalError:
                existing = 0
            if existing > 0:
                counts[table_name] = existing
                continue

            columns = infer_column_types(rows)
            col_defs = ", ".join(f'"{c["name"]}" {c["type"]}' for c in columns)
            conn.execute(f'CREATE TABLE IF NOT EXISTS "{table_name}" ({col_defs})')

            col_names = [c["name"] for c in columns]
            placeholders = ", ".join("?" * len(col_names))
            insert_sql = (
                f'INSERT OR REPLACE INTO "{table_name}" ({", ".join(f"""\"{n}\"""" for n in col_names)}) '
                f"VALUES ({placeholders})"
            )
            typed = [
                tuple(_coerce(r.get(c, ""), t) for c, t in [(c["name"], c["type"]) for c in columns])
                for r in rows
            ]
            conn.executemany(insert_sql, typed)
            counts[table_name] = len(rows)
        conn.commit()
        return counts
    finally:
        conn.close()
```


## 6. 依赖与入口


### `requirements.txt`

- 行数：5 ｜ 大小：82 bytes ｜ 语言：text

```text
fastapi>=0.110
uvicorn[standard]>=0.27
anthropic>=1.5
mcp>=2.0
python-dotenv>=1.0
```


### `main.py`

- 行数：13 ｜ 大小：249 bytes ｜ 语言：python

```python
"""DataInsight Studio 入口。

等价于：uvicorn backend.api.main:app --port 8020
"""
import uvicorn


def main() -> None:
    uvicorn.run("backend.api.main:app", host="127.0.0.1", port=8020, reload=True)


if __name__ == "__main__":
    main()
```


### `.env.example`

- 行数：12 ｜ 大小：628 bytes ｜ 语言：text

```text
# 第二版 LLM SQL Agent 需要的配置
# 必填：Anthropic API key（不填则 /api/sql-agent/llm 不可用，v1 手写 SQL 仍可运行）
# 官方 key 形如 sk-ant-api03-...；若用第三方兼容中转，填中转给你的 key，并设 ANTHROPIC_BASE_URL
ANTHROPIC_API_KEY=

# 可选：第三方 Anthropic 兼容中转地址（直连官方则留空）
# 例：ANTHROPIC_BASE_URL=https://aicoding.wenge.com
ANTHROPIC_BASE_URL=

# 可选：覆盖默认模型（默认 claude-opus-5；评测想省钱可设 claude-haiku-4-5）
# 注意：中转可能不支持所有模型名，按中转文档填
# LLM_MODEL=claude-opus-5
```


### `config/model_pricing.json`

- 行数：29 ｜ 大小：737 bytes ｜ 语言：json

```json
{
  "currency": "USD",
  "unit": "per_1m_tokens",
  "effective_date": "2026-12-01",
  "note": "演示价格配置：仅用于验证成本计算与展示链路，不代表任何供应商的实际报价。生产使用前请替换为采购合同价格，并保留 source 与 effective_date。",
  "models": {
    "claude-opus-5": {
      "input": 1.0,
      "output": 5.0,
      "cache_read": 0.1,
      "source": "demo-config",
      "demo": true
    },
    "deepreasoning-gl-5.2": {
      "input": 1.0,
      "output": 5.0,
      "cache_read": 0.1,
      "source": "demo-config",
      "demo": true
    }
  },
  "default": {
    "input": 1.0,
    "output": 5.0,
    "cache_read": 0.1,
    "source": "demo-default",
    "demo": true
  }
}
```


## 7. 可选：V2 设计与评测文档


### `docs/technical/agent_reliability.md`

- 行数：133 ｜ 大小：5421 bytes ｜ 语言：markdown

````markdown
# Agent 可靠性与可信度

> 代码：`backend/validators/`、`backend/agents/pipeline.py`、`backend/agents/llm_sql_agent.py`
> 测试：`tests/test_agent_reliability.py`

## 1. 要解决的问题

用户问「为什么本月 GMV 下降」，Agent 可能：

1. 理解错 GMV 口径（用电商 `revenue` 字段冒充 GMV）；
2. 生成错误 SQL；
3. 查询成功，但结果本身异常（负 GMV、比率 > 100%、漏斗倒挂）；
4. 结论没有数据证据，数字是模型编的；
5. 结论与证据方向相反（数据是 +3%，回答写「下降」）。

只读执行器只能解决第 2 类问题中的一部分。V2 把可靠性拆成三层，
每层都产出**结构化 issue**，既能阻断，也能回喂模型修正、写入 Trace。

## 2. 三层校验

### 第一层：语法与结构（`sql_validator.py`）

| 检查 | 行为 |
|---|---|
| 只允许 `SELECT` / `WITH` | error，拒绝执行 |
| 写操作 / DDL（INSERT/UPDATE/DELETE/DROP/ALTER/CREATE/PRAGMA…） | error |
| 多语句（`SELECT 1; DROP …`） | error |
| 未授权表 | error，表清单来自 `sqlite_master`，上传表自动授权 |
| 内部表 `_meta_tables` | error |
| 字符串字面量 / 注释 | 先掩码再分析，避免把 `'DELETE'` 误判成写操作 |

### 第二层：查询范围

| 检查 | 行为 |
|---|---|
| `SELECT *` | warning |
| 大表缺少时间过滤或 LIMIT | warning |
| 明细查询无聚合且无 LIMIT | warning |
| 行数上限 / 超时 | 仍由 `run_query` 强制（200 行 / 5s） |

warning 不阻断，但会进入 `reliability` 与 `Trace`。

### 第三层：业务语义

`backend/validators/metric_bindings.py` 把指标中心的定义映射成 SQL 字段规则：

```text
GMV   → 必须出现 gmv 或 total_amount
CTR   → 必须同时出现 clicks 与 impressions
订单量 → 必须出现 orders 或 order_id
```

用户问 GMV 而 SQL 只查 `revenue` 时，执行前就会被拦下，失败原因原样回喂
给模型要求修正。规则允许多种等价写法，也允许派生指标（如 GMV 用
`orders.total_amount`）。

## 3. 结果质量校验（`result_validator.py`）

SQL 执行成功不代表结论成立。校验项：

- 空结果 / NULL 占比过高；
- 非负指标出现负值（GMV、订单、曝光、点击、用户数）；
- 比率越界（< 0 或 > 1；百分数字段允许 0–100）；
- 漏斗下一层人数不能多于上一层；
- 贡献度守恒：各维度贡献之和 = 总变化；
- 分群占比加总 = 1；
- 实验 p 值在 [0,1]；
- 结果被行数上限截断时提示需改用聚合。

API 层把校验结果附加到每个分析的 `reliability.result_validation`，
不通过时 `overall` 变为 `needs_review`。

## 4. 结论证据校验（`evidence_validator.py`）

```text
Evidence（一次真实查询：SQL、结果摘要、观测值、基线值）
    ▲ evidence_ids
Claim（一条结论：文本、指标、观测/基线、计算式）
```

校验规则：

1. claim 必须绑定至少一个证据；
2. 引用的证据必须真实存在；
3. 结论声称的变化百分比必须能用 `(observed - baseline) / baseline` 复现；
4. 方向必须一致：「下降」不能配正增长；
5. 证据里的观测值必须与 claim 引用值一致；
6. 没有数值的 claim，至少要求存在证据；有数值时数字必须能在证据结果中找到。

**没有通过的 claim 不会被删除或改写**，而是 `verified=false` 并给出原因。
报告 Markdown 会追加「证据校验」章节，逐条列出 ✅ / ⚠️ 与证据编号。

当前内置报告 10/10 条结论通过证据校验，测试锁定 `unverified == 0`。

## 5. 执行状态机（`pipeline.py`）

节点：

```text
intent → schema_retrieval → plan → llm_call → sql_generation
      → sql_validation → sql_execution → error_repair
      → result_validation → conclusion → evidence_validation
```

每个节点记录：状态、输入/输出摘要（≤180 字）、耗时、失败原因、重试次数。
摘要而不是原始数据，避免 Trace 变成第二个数据仓库。

## 6. 接入点

| 入口 | 行为 |
|---|---|
| `run_query` | 第一层校验作为执行器底座，任何调用方都无法绕过 |
| v1 规则 Agent | SQL 模板校验 + 结果 + 回答证据校验 + Trace |
| v2 LLM Agent | 每次 tool call 先校验；不通过不执行，把原因回喂模型；结果/证据校验同 v1 |
| 经营分析 API | `_run_tracked` 对 funnel / anomaly / experiment 等做业务约束校验 |
| 智能报告 | 每条结论绑定证据并复核，结果写入 `meta.evidence_validation` |

## 7. 验收与边界

已覆盖测试：

- 写操作、DDL、多语句、未授权表、PRAGMA 全部拒绝；
- 字符串 / 注释不误杀，递归 CTE 可用；
- 「问 GMV 查 revenue」被识别为口径错误；
- 空结果、负 GMV、比率越界、漏斗倒挂、贡献不守恒被识别；
- 无证据 / 引用不存在证据 / 百分比不符的结论均为未验证；
- 60 条合法期望 SQL 在可靠性层全部通过，误报 0。

边界：

- 业务语义校验是**规则绑定**，不是 SQL AST 级语义分析；同义但未登记的写法可能被误判为不匹配。
- 证据校验检查「结论与查询结果一致」，不证明结论在业务上正确。
- LLM 自由文本结论采用启发式抽取，未按结构化格式提交的结论可能漏检。
````


### `docs/technical/agent_trace.md`

- 行数：108 ｜ 大小：4108 bytes ｜ 语言：markdown

````markdown
# Agent 执行链路可追溯

> 代码：`backend/tracing/trace_repository.py`、`backend/agents/pipeline.py`
> 前端：`frontend/product/app.js` → 「执行 Trace」页
> 测试：`tests/test_tracing.py`

## 1. 目标

把黑盒的 Agent 推理改造成可审计的执行事实，而不是展示模型隐藏思维链：

- 做了什么（节点、工具调用）
- 花了多久（节点耗时、总耗时）
- 在哪失败（失败节点、错误原因、是否重试）
- 结论绑定哪次查询（证据 → claim）
- 与哪个统一任务号关联（task_id）

## 2. 数据模型

### agent_traces

一次分析的整体信息：`trace_id`、`task_id`、`user_query`、`status`、
`model`、起止时间、总耗时、总 token、估算成本、证据总数/已验证数、
最终回答、错误、`meta_json`（含结论 claims）。

### agent_trace_steps

每个节点一行：`step_index`、`step_name`、`status`、输入/输出摘要、
`duration_ms`、`token_usage`、`retry_count`、`error_message`。

### agent_evidence

`(trace_id, evidence_id)` 联合主键：来源 SQL、结果摘要、观测/基线值、
`verification_status`（verified / unverified / unreferenced）、关联 step。

> 证据 ID 如 `EV-001` 只在单次任务内唯一，跨任务用
> `trace_id + evidence_id` 定位。

## 3. 关联关系

```text
analysis_tasks.task_id
   ├── trace_id  ──►  agent_traces
   │                    ├── agent_trace_steps
   │                    └── agent_evidence
   ├── history_id ──►  analysis_history
   └── report_id  ──►  reports
```

`analysis_tasks` 增加 `trace_id` 列（老库自动 ALTER 补列）。
任何分析完成后，任务详情同时返回 `trace`。

## 4. 失败追踪

以下情况都会留下可解释记录：

| 场景 | 记录位置 |
|---|---|
| SQL 语义 / 安全校验失败 | `sql_validation` 节点 failed + 模型修正轮次 |
| SQL 执行报错 / 超时 | `sql_execution` 节点 failed + error_message |
| 模型调用超时 / 网络错误 | `llm_call` 节点 failed，整条 trace failed |
| 结果违反业务约束 | `result_validation` 节点 failed + 具体 check |
| 报告生成失败 | 报告 Trace 的 `analysis_execution` 节点 failed |
| 请求参数非法（如漏斗维度） | `_run_tracked` 记录 failed trace 后再抛错 |

## 5. API

```text
GET    /api/traces?limit=50&status=&days=7   # 列表 + 近 7 天摘要
GET    /api/traces/{trace_id}                # 节点 + 证据 + 任务
DELETE /api/traces/{trace_id}
GET    /api/tasks/{task_id}                  # 含关联 trace
```

摘要包括：总数、成功率、平均耗时、总 token、失败节点分布。

## 6. 前端页面

「执行 Trace」页：

- 左侧最近执行列表（状态、问题、耗时、证据数）；
- 右侧详情：任务号、总耗时、节点数、tokens、证据校验通过数；
- 瀑布图：按实际发生顺序，条形长度 = 节点耗时占比；
- 每个节点下展示输入/输出摘要、失败原因、重试次数；
- 结论与证据表：claim → evidence_ids → 已复核/待复核；
- 查询证据表：来源 SQL、结果摘要、观测/基线、复核状态。

## 7. 隐私与体积

- 只保存摘要（≤180 字），不保存完整结果集；
- 不保存模型思维链，只保存工具调用与可观测输出；
- 证据表保存结果摘要与数值，不复制原始行；
- Trace 写入失败不影响分析结果（观测能力不能反向阻断业务）。

## 8. 验收

测试覆盖：

- 成功 trace 的 steps / evidence 落库与读取；
- 失败节点保留 error_message；
- 任务详情能通过 `trace_id` 找到整条链路；
- v1 查询包含 intent / sql_validation / sql_execution / conclusion；
- 业务参数错误会产生 failed trace；
- 报告 trace 包含 `evidence_validation` 节点，证据状态与 claim 一致。

边界：

- 随机抽取 20 次任务还原链路是人工验收口径，仓库内以自动化测试覆盖同类断言；
- 跨进程 / 分布式链路未实现（单机 SQLite 场景）。
````


### `docs/technical/cost_optimization.md`

- 行数：138 ｜ 大小：5248 bytes ｜ 语言：markdown

````markdown
# Token 成本优化

> 代码：`backend/optimization/`、`config/model_pricing.json`
> 实验：`python -m evaluation.experiment_runner --suite optimization`
> 结果：`evals/results/optimization.json`
> 测试：`tests/test_optimization.py`

## 1. 成本可追溯

每次模型调用写入 `model_calls`：

```text
trace_id / task_id / model / input_tokens / output_tokens
cache_read_tokens / latency_ms / estimated_cost
currency / price_source / is_demo_price / created_at
```

价格来自 `config/model_pricing.json`，而不是代码常量：

```json
{
  "currency": "USD",
  "unit": "per_1m_tokens",
  "effective_date": "2026-12-01",
  "note": "演示价格配置，不代表供应商实际报价",
  "models": { "claude-opus-5": { "input": 1.0, "output": 5.0, ... } },
  "default": { ... }
}
```

原则：

- 每条价格带 `source`、`effective_date`、`demo` 标记；
- 找不到价格时 `estimated_cost = null`，报告单列 `unknown_price_calls`，
  不用 0 或默认价掩盖未知成本；
- 成本在调用时计算并冻结，改价不追溯历史；
- 汇总口径：按 `trace_id` 去重计算「平均每次分析」，缓存命中 token 单独展示。

## 2. 四项优化

### 优化一：Prompt 压缩（`prompt_compressor.py`）

- 用指标中心匹配问题涉及的指标，得到数据源表；
- 对 schema 按「表名 / 字段 / 显示名是否出现在问题中」打分，只保留相关表；
- 未选中的表保留一行表名清单，不让模型误以为不存在；
- 术语与指标口径本来就只注入命中条目；
- 超预算时先丢低分表，再截断并说明。

返回可解释元信息：保留/丢弃了哪些表、压缩前后字符数、估算 token。

### 优化二：上下文裁剪（`context_manager.py`）

- 工具结果最多回喂 20 行 / 4000 字符，超出明确说明「原始 N 行，只回传前 M 行」；
- 多轮工具调用只保留最近 3 轮，首轮用户问题始终保留；
- 裁剪只影响喂给模型的内容，落库结果与 Trace 完整保留。

### 优化三：两级缓存（`cache_manager.py`）

- **Schema Cache**：问题 → RAG 上下文，TTL 600s + 数据版本校验；
- **Query Cache**：SQL + 参数 + 数据版本 → 结果，TTL 300s；
- 数据版本 = 表结构 SQL + 行数 + 时间列最大值 的指纹；
  append / delete / 结构变化 / 时间列更新都会失效；
- 原地 UPDATE 且无时间列的场景无法由指纹发现，需要 `invalidate_all()`；
- 命中 / 未命中 / 失效分别写入 `cache_events`，**不把缓存节省混进模型 token 节省**。

### 优化四：模型调用策略（`router.py`）

```text
规则模板可覆盖 → v1，零 token
规则覆盖不了 → LLM Agent
```

`/api/sql-agent/auto` 返回路由原因；响应中 `optimization.routing` 可审计。

## 3. 对照实验（真实运行结果）

同一组 60 条 Benchmark，离线测量上下文长度与缓存命中（不调用模型）。
分阶段结果：

| 阶段 | 估算 tokens / 60 条 | 相对基线 |
|---|---:|---:|
| Baseline（完整 system + 完整工具结果） | 59,686 | — |
| V1 Prompt 压缩 | 26,465 | −55.66% |
| V2 V1 + 上下文裁剪 | 26,465 | 与 V1 相同 |
| 仅 system prompt（参考） | 57,345 → 24,124 | −57.93% |

说明：60 条 benchmark 以聚合查询为主，工具结果都 ≤20 行，**上下文裁剪在这些
用例上没有触发**（节省 0）。为验证机制本身，额外跑一条 200 行明细查询：

| 明细查询 | 结果 |
|---|---:|
| 原始 200 行 JSON | 19,653 tokens（估算） |
| 裁剪为 20 行 | 1,994 tokens（估算） |
| 节省 | 89.85% |

缓存与路由：

| 指标 | 结果 |
|---|---:|
| Schema Cache 第二轮命中 | 60 / 60（100%） |
| Query Cache 第二轮命中 | 60 / 60（100%） |
| Query Cache 第一轮未命中 | 57 / 60（3 条重复 SQL 首轮即命中） |
| 规则路由（无需模型） | 6 / 60 |
| 路由避免的上下文（估算） | 2,961 tokens |

重要口径：

- token 是「字符数 / 2」的**估算值**，不是 tokenizer 实测；
- 实验不调用模型，所以节省的是上下文长度，不是供应商账单；
- 缓存命中、压缩节省、路由避免的调用分开统计，不能相加成「模型 token 下降」；
- 规则路由统计的是 skill 命中数，不等于回答一定正确；
- 压缩可能丢掉问题未提及但实际需要的表。压缩器会列出 `dropped_tables`，
  `/api/optimization/prompt` 可人工检查。

## 4. 复现

```bash
python -m evaluation.experiment_runner --suite optimization
python -m evaluation.experiment_runner --suite all
```

API：

```text
GET  /api/cost/report?days=30
GET  /api/cost/pricing
GET  /api/cache/stats?days=7
POST /api/cache/clear
GET  /api/optimization/prompt?question=...
GET  /api/sql-agent/auto?question=...
```

## 5. 局限

- 没有真实供应商账单，无法证明「同样的分析质量下账单下降」；
  需要配置真实价格并跑 `--suite llm` 才能得到付费成本对照。
- 当前实验只测 60 条合成数据问题的 prompt 长度，不代表任意上传表的分布。
- 缓存对「内容相同但 SQL 文本不同」的查询不命中（按 SQL 文本 + 参数做键）。
````


### `docs/technical/evaluation_report_v2.md`

- 行数：138 ｜ 大小：5134 bytes ｜ 语言：markdown

````markdown
# Agent 效果评测报告（V2）

> Benchmark：`evals/benchmark_60.json`（由 `evals/build_benchmark.py` 生成）
> 运行器：`evaluation/benchmark.py`、`evaluation/experiment_runner.py`
> 原始结果：`evals/results/`
> 测试：`tests/test_benchmark_and_experiments.py`

## 1. Benchmark 设计

6 类场景 × 10 条，共 60 条：

| 场景 | 数量 | 测试目标 |
|---|---:|---|
| 基础指标查询 | 10 | GMV、订单、客单、CTR、CVR、曝光、点击 |
| 多表关联分析 | 10 | orders / shops / users / payments / order_items |
| 时间趋势分析 | 10 | 日趋势、峰谷、累计、两期对比 |
| 异常归因 | 10 | 相对变化、城市/品类/交叉贡献、守恒 |
| 用户行为分析 | 10 | 漏斗、复购、分层、DAU、商家集中度 |
| 复杂业务问题 | 10 | 实验 lift / SRM / 护栏、多指标对比、占比 |

每条 case 带一条**可执行期望 SQL**。评测用结果集比对（execution accuracy），
不比对 SQL 文本；种子数据变化后 benchmark 依然成立。

评测维度：

| 维度 | 判定 |
|---|---|
| Requirement Understanding | Agent 是否进入 ok 状态（离线语义判断不可得时为 None） |
| SQL Correctness | 实际结果集是否包含期望结果集 |
| Factual Accuracy | 结论 claims 是否全部通过证据校验 |
| Completeness | 是否有结果与回答 |
| Traceability | 是否有 trace_id + ≥3 个节点 |
| 工程指标 | 成功率、幻觉率、平均延迟、token、重试 |

## 2. 运行结果（2026-12-02，合成演示数据）

### 2.1 可靠性层（期望 SQL）

| 指标 | 结果 |
|---|---:|
| case | 60 |
| 通过 | 60 / 60 |
| SQL 校验通过 | 100% |
| 结果质量通过 | 100% |
| 证据校验通过 | 100% |
| 误报 | 0 |

说明：这一组不调用模型，不代表 NL2SQL 正确率；它证明质量保障层不会
误杀合法分析。

### 2.2 规则 Agent v1

| 指标 | 结果 |
|---|---:|
| case | 60 |
| 通过 | 1 / 60 |
| Requirement Understanding | 8.33% |
| SQL Correctness | 1.67% |
| Completeness | 8.33% |
| Traceability | 10% |

解释：规则模式只覆盖 2 个固定意图，60 条 benchmark 中绝大多数返回
`unsupported` / `needs_clarification`。这是**能力边界**，不是评测 bug；
项目原有的 16 条 v1 专用 case 仍是 16/16。60 条 benchmark 的主要服务对象
是 LLM 模式与可靠性层。

### 2.3 LLM Agent

未在本仓库默认运行完整 60 条：LLM 按条计费，且会消耗真实额度。
支持抽样运行：

```bash
python -m evaluation.experiment_runner --suite llm --limit 5
```

API：`POST /api/benchmark/run?mode=llm&limit=5`（需 `ANTHROPIC_API_KEY`）。
结果写入 `evals/results/benchmark_llm.json`，并标注「抽样，不可外推」。

### 2.4 基线 vs 增强：故障检出 A/B

注入 14 个故障：

| 故障类型 | 基线检出 | 增强检出 |
|---|---:|---:|
| 指标口径错误（3） | 0% | 100% |
| 结果异常（负值/越界/空/NULL，4） | 0% | 100% |
| 结论无证据 / 百分比不符（2） | 0% | 100% |
| 安全拦截（写操作/多语句/未授权表，5） | 100% | 100% |

合法用例误报：**0 / 60**。

解释：

- 基线只做只读正则 + 执行，语义 / 结果 / 证据层不存在；
- 安全类故障在基线中已有正则拦截，A/B 不把已有的安全能力说成新增；
- 增强组在 60 条合法 SQL 上拒绝数为 0，说明新增校验没有牺牲正常分析。

## 3. 工程指标（来自埋点 / 模型调用）

- 任务完成率、SQL 执行成功率、报告成功率、CSAT：见「评测与质量」页面；
- 每次模型调用 token / 延迟 / 估算成本：见 `/api/cost/report`；
- Trace 成功率、失败节点分布：见 `/api/traces`；
- 缓存命中 / 未命中：见 `/api/cache/stats`，与 token 节省分开统计。

## 4. 如何复现

```bash
# 重新生成 benchmark
python evals/build_benchmark.py

# 全部实验（可靠性层 / v1 / 优化对照 / 故障 A/B）
python -m evaluation.experiment_runner --suite all

# 单项
python -m evaluation.experiment_runner --suite oracle
python -m evaluation.experiment_runner --suite v1
python -m evaluation.experiment_runner --suite optimization
python -m evaluation.experiment_runner --suite guardrail
```

结果文件包含逐 case 原始记录、失败原因与运行时间。

## 5. 能证明 / 不能证明

能证明：

- 三层校验能接受 60/60 合法分析，且能拦截注入的语义 / 结果 / 证据故障；
- 报告结论可以逐条绑定到查询证据并通过数值复核；
- Prompt 压缩在 60 条问题上把估算上下文从 59,686 降到 26,465 tokens（−55.66%）；
- 200 行明细查询的上下文裁剪估算节省 89.85%；60 条聚合查询本身未触发裁剪；
- 缓存第二轮命中可稳定复现，且与 token 节省分开统计。

不能证明：

- 不能证明真实业务提升或真实用户满意度；
- 不能证明任意问题上的 NL2SQL 正确率；
- 不能证明 LLM 在全部 60 条上的表现（未默认运行）；
- 证据校验只证明「结论与查询结果一致」，不证明业务因果。
````
