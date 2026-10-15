from __future__ import annotations

from typing import Any

"""评测集：问题 → 期望 SQL（ground truth）。

每条 case 声明：
- modes：适用于哪些模式（v1 手写规则 / llm 自动生成）
- expected_sql：人工校对过的「标准答案 SQL」，运行时执行它拿期望结果集，
  与 agent 实际查到的 rows 做结果集比对（execution accuracy，见 scoring.py）
- answer_contains（可选）：回答里必须额外出现的静态关键词；
  期望结果中的文本实体（品类名/城市名）会自动校验，不必写在这里

期望 SQL 约定写成「只返回关键实体/关键数值」的形态（top-1、单聚合值），
宽松包含比对下同时兼容 v1 全量排序与 LLM 的 LIMIT 1 两种形态。
"""

CASES: list[dict[str, Any]] = [
    # ---- v1 + llm：品类 GMV top1（覆盖全部 4 城市）----
    {
        "id": "c01",
        "question": "最近天津哪个品类的 GMV 最高？",
        "modes": ["v1", "llm"],
        "expected_sql": (
            "SELECT category FROM daily_metrics WHERE city='天津' "
            "GROUP BY category ORDER BY SUM(gmv) DESC LIMIT 1"
        ),
        "answer_contains": ["天津"],
    },
    {
        "id": "c02",
        "question": "最近北京哪个品类 GMV 最高？",
        "modes": ["v1", "llm"],
        "expected_sql": (
            "SELECT category FROM daily_metrics WHERE city='北京' "
            "GROUP BY category ORDER BY SUM(gmv) DESC LIMIT 1"
        ),
        "answer_contains": ["北京"],
    },
    {
        "id": "c03",
        "question": "最近上海哪个品类 GMV 最高？",
        "modes": ["v1", "llm"],
        "expected_sql": (
            "SELECT category FROM daily_metrics WHERE city='上海' "
            "GROUP BY category ORDER BY SUM(gmv) DESC LIMIT 1"
        ),
        "answer_contains": ["上海"],
    },
    {
        "id": "c04",
        "question": "最近广州哪个品类的 GMV 最高？",
        "modes": ["v1", "llm"],
        "expected_sql": (
            "SELECT category FROM daily_metrics WHERE city='广州' "
            "GROUP BY category ORDER BY SUM(gmv) DESC LIMIT 1"
        ),
        "answer_contains": ["广州"],
    },
    # ---- v1 + llm：城市 GMV ----
    {
        "id": "c05",
        "question": "哪个城市的 GMV 最高？",
        "modes": ["v1", "llm"],
        "expected_sql": (
            "SELECT city FROM daily_metrics GROUP BY city ORDER BY SUM(gmv) DESC LIMIT 1"
        ),
    },
    {
        "id": "c06",
        "question": "各城市 GMV 排名怎么样？",
        "modes": ["v1", "llm"],
        "expected_sql": (
            "SELECT city FROM daily_metrics GROUP BY city ORDER BY SUM(gmv) DESC LIMIT 1"
        ),
    },
    # ---- 仅 llm：聚合数值 ----
    {
        "id": "c07",
        "question": "全平台总 GMV 是多少？",
        "modes": ["llm"],
        "expected_sql": "SELECT SUM(gmv) AS total_gmv FROM daily_metrics",
    },
    {
        "id": "c08",
        "question": "天津餐饮品类的总订单量是多少？",
        "modes": ["llm"],
        "expected_sql": (
            "SELECT SUM(orders) AS total_orders FROM daily_metrics "
            "WHERE city='天津' AND category='餐饮'"
        ),
    },
    {
        "id": "c09",
        "question": "北京的总曝光量是多少？",
        "modes": ["llm"],
        "expected_sql": (
            "SELECT SUM(impressions) AS total_impressions FROM daily_metrics WHERE city='北京'"
        ),
    },
    {
        "id": "c10",
        "question": "最近一天全平台的 GMV 是多少？",
        "modes": ["llm"],
        "expected_sql": (
            "SELECT SUM(gmv) AS total_gmv FROM daily_metrics "
            "WHERE date=(SELECT MAX(date) FROM daily_metrics)"
        ),
    },
    # ---- 仅 llm：排序 / 极值 / 派生指标 ----
    {
        "id": "c11",
        "question": "哪个品类的总点击量最多？",
        "modes": ["llm"],
        "expected_sql": (
            "SELECT category FROM daily_metrics GROUP BY category "
            "ORDER BY SUM(clicks) DESC LIMIT 1"
        ),
    },
    {
        "id": "c12",
        "question": "上海订单量最高的品类是什么？",
        "modes": ["llm"],
        "expected_sql": (
            "SELECT category FROM daily_metrics WHERE city='上海' "
            "GROUP BY category ORDER BY SUM(orders) DESC LIMIT 1"
        ),
    },
    {
        "id": "c13",
        "question": "天津 GMV 最低的品类是什么？",
        "modes": ["llm"],
        "expected_sql": (
            "SELECT category FROM daily_metrics WHERE city='天津' "
            "GROUP BY category ORDER BY SUM(gmv) ASC LIMIT 1"
        ),
    },
    {
        "id": "c14",
        "question": "全平台 GMV 排名第二的品类是哪个？",
        "modes": ["llm"],
        "expected_sql": (
            "SELECT category FROM daily_metrics GROUP BY category "
            "ORDER BY SUM(gmv) DESC LIMIT 1 OFFSET 1"
        ),
    },
    {
        "id": "c15",
        "question": "整体点击率（点击除以曝光）最高的城市是哪个？",
        "modes": ["llm"],
        "expected_sql": (
            "SELECT city FROM daily_metrics GROUP BY city "
            "ORDER BY SUM(clicks)*1.0/SUM(impressions) DESC LIMIT 1"
        ),
    },
    {
        "id": "c16",
        "question": "平均客单价（GMV 除以订单数）最高的品类是哪个？",
        "modes": ["llm"],
        "expected_sql": (
            "SELECT category FROM daily_metrics GROUP BY category "
            "ORDER BY SUM(gmv)*1.0/SUM(orders) DESC LIMIT 1"
        ),
    },
]
