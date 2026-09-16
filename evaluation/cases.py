from __future__ import annotations

from typing import Any

"""评测集：问题 → 期望结果（断言）。

每个 case 声明它适用于哪些模式（v1 手写规则 / llm 自动生成），
以及回答里必须包含的关键词、SQL 里必须包含的片段。run_eval.py 据此打分。
"""

CASES: list[dict[str, Any]] = [
    {
        "id": "c1",
        "question": "最近天津哪个品类的 GMV 最高？",
        "modes": ["v1", "llm"],
        "answer_contains": ["天津", "酒店"],
        # v1 用参数化 SQL，城市在 params 而非 SQL 文本，只校验 SQL 结构
        "sql_contains": ["WHERE city", "GROUP BY"],
    },
    {
        "id": "c2",
        "question": "最近北京哪个品类 GMV 最高？",
        "modes": ["v1", "llm"],
        "answer_contains": ["北京", "酒店"],
        "sql_contains": ["GROUP BY"],
    },
    {
        "id": "c3",
        "question": "最近上海哪个品类 GMV 最高？",
        "modes": ["v1", "llm"],
        "answer_contains": ["上海", "酒店"],
        # v1 用聚合(GROUP BY)；LLM 可能选"最近一天 ORDER BY"，两种都对，只校验答案语义
        "sql_contains": [],
    },
    # v1 规则不支持「哪个城市最高」，只评 LLM 是否能生成正确 SQL
    {
        "id": "c4",
        "question": "哪个城市的 GMV 最高？",
        "modes": ["llm"],
        "answer_contains": ["上海"],
        "sql_contains": ["GROUP BY", "city"],
    },
]
