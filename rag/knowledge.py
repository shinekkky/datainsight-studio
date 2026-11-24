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
