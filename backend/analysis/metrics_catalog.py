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


def _split_formula(formula: str) -> tuple[str, str]:
    """从公式拆出分子/分母；无法拆分时分子为公式、分母为空。"""
    if "/" in formula:
        numerator, denominator = formula.split("/", 1)
        return numerator.strip(), denominator.strip()
    return formula.strip(), ""


def _enrich_metric(metric: dict[str, Any]) -> dict[str, Any]:
    """在原始口径上补齐治理字段；不改变任何计算公式。"""
    numerator, denominator = _split_formula(metric["formula"])
    return {
        **metric,
        "metric_type": _metric_type(metric),
        "period": _CATEGORY_PERIODS.get(metric["category"], "日"),
        "numerator": metric.get("numerator") or numerator,
        "denominator": metric.get("denominator") or denominator,
        "time_window": metric.get("time_window") or _CATEGORY_PERIODS.get(metric["category"], "日"),
        "unit_note": metric.get("unit_note") or metric["unit"],
        "version": CATALOG_VERSION,
        "updated_at": CATALOG_UPDATED_AT,
        "scenarios": list(_CATEGORY_SCENARIOS.get(metric["category"], [])),
        # 这是指标纳入目录时的静态登记记录，不是从版本库生成的真实变更历史。
        "change_history": [
            {
                "version": CATALOG_VERSION,
                "date": CATALOG_UPDATED_AT,
                "change": "纳入指标中心：统一名称、公式、数据源与口径注意事项，并接入问答 RAG、报告与评测。",
                "owner": metric["owner"],
                "type": "static_registration",
            }
        ],
        "change_history_note": "静态登记记录，不代表真实的指标版本变更历史。",
    }

METRIC_CATALOG: list[dict[str, Any]] = [
    {
        "key": "gmv",
        "name": "GMV",
        # 「营收」不是 GMV 的同义词：营收应按支付成功流水口径统计，见 revenue。
        "aliases": ("成交总额", "交易额", "销售额"),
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
        "definition": (
            "统计周期内 GMV 除以实验分流的全部用户数，是 A/B 实验的核心主指标。"
            "未下单用户必须留在分母中（GMV 记 0），否则会产生选择偏差。"
        ),
        "formula": (
            "SUM(orders.total_amount WHERE pay_status='success') / "
            "COUNT(DISTINCT experiment_assignments.user_id)"
        ),
        "source": "experiment_assignments / orders",
        "grain": "用户 × 实验分组",
        "unit": "元/人",
        "dimensions": ("experiment_group", "city", "category"),
        "owner": "增长实验组",
        "freshness": "T+1",
        "status": "certified",
        "caveats": (
            "实验口径的分母是全部随机分流用户（含未下单）；"
            "业务看板若按下单用户计算 ARPU，必须明确标注为「下单用户 ARPU」，两者不可混用。"
        ),
        "related": ("gmv", "ab_lift", "aov"),
    },
    {
        "key": "repurchase_rate",
        "name": "复购率",
        # 「留存率」不是复购率：留存看回访，复购看重复成交，不能互为别名。
        "aliases": ("复购", "重复购买率"),
        "category": "用户价值",
        "definition": "统计周期内下单次数 ≥ 2 的用户占全部下单用户的比例。演示数据用 7 天窗口。",
        "formula": "COUNT(user_id WHERE order_count >= 2) / COUNT(DISTINCT user_id)",
        "source": "user_orders（order_id / order_count）",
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
        "name": "活跃用户（下单口径）",
        "aliases": ("活跃用户", "下单用户数", "成交用户数"),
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
        "caveats": "本指标是「成交活跃」口径，不是 App 启动 DAU；不要把 DAU 当作同义词使用。",
        "related": ("arpu", "repurchase_rate"),
    },
    {
        "key": "revenue",
        "name": "营收",
        "aliases": ("收入", "营收", "支付金额"),
        "category": "核心规模",
        "definition": "统计周期内支付成功的资金流水金额，按 payments.pay_status='success' 统计。",
        "formula": "SUM(payments.pay_amount WHERE pay_status='success')",
        "source": "payments",
        "grain": "日期 × 支付流水",
        "unit": "元",
        "dimensions": ("date", "pay_method", "city"),
        "owner": "财务数据组",
        "freshness": "T+1",
        "status": "certified",
        "caveats": (
            "营收与 GMV 不是同义词：GMV 是成交总额，营收以资金到账为准；"
            "本口径未扣除退款，净营收需再减 refund_amount。"
        ),
        "related": ("gmv", "orders"),
    },
    {
        "key": "retention",
        "name": "留存率",
        "aliases": ("留存", "回访率", "D1 留存"),
        "category": "用户价值",
        "definition": "按首次活跃/首单日期分 cohort，统计第 N 天仍有行为的用户占该 cohort 的比例。",
        "formula": "COUNT(DISTINCT retained.user_id) / COUNT(DISTINCT cohort.user_id)",
        "source": "user_orders（order_date）/ events（event_time）",
        "grain": "cohort × 留存天数",
        "unit": "%",
        "dimensions": ("date", "city"),
        "owner": "用户运营组",
        "freshness": "T+1",
        "status": "watch",
        "caveats": (
            "演示数据用 user_orders 近似回访行为，每位用户固定 10 单，留存率会偏高；"
            "真实留存应基于 sessions / events 的去重活跃用户。"
        ),
        "related": ("active_users", "repurchase_rate"),
    },
    {
        "key": "ab_lift",
        "name": "实验提升幅度",
        "aliases": ("提升幅度", "lift", "实验增益"),
        "category": "实验评估",
        "definition": "实验组主指标相对对照组的相对变化：(treatment - control) / control。",
        "formula": (
            "(mean(treatment_gmv) - mean(control_gmv)) / mean(control_gmv)，"
            "均值按 experiment_assignments 的全部用户计算"
        ),
        "source": "experiment_assignments / orders",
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
