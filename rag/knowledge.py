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
      - schema：表结构文档（总是带上，单表必备）
      - glossary：命中的术语条目列表
    """
    matched = []
    q = question or ""
    for entry in GLOSSARY:
        if any(kw in q for kw in entry["keywords"]):
            matched.append(entry)
    return {"schema": SCHEMA_DOC, "glossary": matched}


def build_prompt_context(question: str) -> str:
    """把检索结果拼成一段提示词上下文文本。"""
    ctx = retrieve_context(question)
    lines = ["【数据库结构】", ctx["schema"]]
    if ctx["glossary"]:
        lines.append("")
        lines.append("【业务术语】")
        for entry in ctx["glossary"]:
            lines.append(f"- {entry['term']}：{entry['definition']}")
    return "\n".join(lines)
