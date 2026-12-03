from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

"""指标口径 ↔ SQL 字段的绑定表。

SQL 校验的第三层（业务语义）回答一个问题：用户问 GMV 时，这条 SQL
到底有没有按 GMV 的口径取数？

关键约束：**不能只看 SELECT ... AS 后的别名**。`SELECT SUM(revenue) AS gmv`
里 gmv 只是输出别名，真实读取的字段是 revenue，必须判为口径不符。
因此匹配对象不是 SQL 文本，而是 SQLite 实际编译出的「读取表 + 读取列」
（由 sql_validator.analyze_sql_references 通过 authorizer 收集）。

规则里每个指标有两种约束：
- any_of：至少出现一个字段/表名
- all_of：每个分组至少出现一个（用于比率类指标，如 CTR 必须同时有分子分母）
- direct_columns：如果表里本身就有同名派生列（如上传表已预计算 ctr），
  读取该真实列也视为可接受——注意这与「别名伪装」有本质区别：
  别名不会出现在 SQLite 的 READ 动作里，真实列会。

未登记的指标不强行判通过，而是返回 unknown，让上层标记为待复核。
"""

# 字段名 / 表名 → 指标绑定。比率为「列引用」而非文本子串。
METRIC_SQL_RULES: dict[str, dict[str, tuple[tuple[str, ...], ...]]] = {
    "gmv": {"any_of": (("gmv", "total_amount", "pay_amount", "amount"),)},
    "orders": {"any_of": (("orders", "order_id"),)},
    "impressions": {"any_of": (("impressions",),)},
    "clicks": {"any_of": (("clicks",),)},
    "ctr": {"all_of": (("clicks",), ("impressions",))},
    "order_cvr": {"all_of": (("orders", "order_id"), ("clicks",))},
    "aov": {"all_of": (("gmv", "total_amount", "pay_amount", "amount"), ("orders", "order_id"))},
    "arpu": {
        "all_of": (
            ("gmv", "total_amount", "pay_amount", "amount"),
            ("user_id",),
        )
    },
    # 复购必须同时有用户标识和订单事实，不能只看 user_id 列表。
    "repurchase_rate": {
        "all_of": (("user_id",), ("order_id", "orders", "order_count"))
    },
    "active_users": {"any_of": (("user_id",),)},
    # 留存必须有用户标识 + 时间维度（首访/回访日期）。
    "retention": {
        "all_of": (("user_id",), ("order_date", "date", "event_time", "started_at"))
    },
    # 营收以支付流水为准；不能拿 daily_metrics.gmv 冒充营收。
    "revenue": {"any_of": (("pay_amount", "total_amount"),)},
    "ab_lift": {
        "any_of": (("experiment_group", "variant", "experiment_assignments"),)
    },
    "shop_pareto": {"any_of": (("shop_id", "shops"),)},
    "task_completion_rate": {"any_of": (("product_events",),)},
    "sql_execution_success_rate": {"any_of": (("product_events",),)},
    "feedback_csat": {"any_of": (("product_feedback",),)},
    "report_success_rate": {"any_of": (("product_events", "reports"),)},
}

# 表里可能直接存在同名派生列（比如上传的宽表）；读取真实列可接受，
# 但 aliases 不会进入 READ 动作，因此不会成为绕过通道。
DIRECT_COLUMN_FALLBACK: dict[str, tuple[str, ...]] = {
    "gmv": ("gmv",),
    "ctr": ("ctr",),
    "order_cvr": ("order_cvr", "cvr"),
    "aov": ("aov",),
    "arpu": ("arpu",),
    "repurchase_rate": ("repurchase_rate",),
    "active_users": ("active_users",),
    "ab_lift": ("ab_lift", "lift"),
    "revenue": ("revenue",),
}

# 这些表数据量大，缺少时间过滤或 LIMIT 时给出查询范围预警（不阻断执行）。
SLOW_TABLES = frozenset(
    {
        "daily_metrics",
        "events",
        "sessions",
        "orders",
        "payments",
        "user_orders",
        "legacy_user_orders",
        "ec_orders",
        "ec_traffic",
    }
)

# 指标文字 → 允许出现在 SQL 中的字段/表。用于「问 A 却查 B」的拦截。
_METRIC_HINTS: dict[str, tuple[str, ...]] = {
    "gmv": ("gmv",),
    "orders": ("orders", "order_id"),
    "impressions": ("impressions",),
    "clicks": ("clicks",),
    "ctr": ("clicks", "impressions"),
    "order_cvr": ("orders", "clicks"),
    "aov": ("gmv", "total_amount", "orders"),
    "arpu": ("gmv", "total_amount", "user_id"),
    "active_users": ("user_id",),
    "repurchase_rate": ("user_id", "order_id"),
    "retention": ("user_id", "order_date"),
    "revenue": ("pay_amount", "total_amount"),
}


@dataclass
class BindingResult:
    """一次指标语义校验的结果（结构化，供 Agent / Trace 使用）。"""

    status: str  # verified | mismatch | unknown
    metric: str | None = None
    matched_tables: list[str] = field(default_factory=list)
    matched_columns: list[str] = field(default_factory=list)
    matched_tokens: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    rule: dict[str, Any] = field(default_factory=dict)
    reason: str = ""

    @property
    def passed(self) -> bool:
        return self.status in {"verified", "unknown"}

    @property
    def uncertain(self) -> bool:
        return self.status == "unknown"

    def to_dict(self) -> dict[str, Any]:
        return {
            "status": self.status,
            "metric": self.metric,
            "matched_tables": self.matched_tables,
            "matched_columns": self.matched_columns,
            "matched_tokens": self.matched_tokens,
            "missing": self.missing,
            "rule": self.rule,
            "reason": self.reason,
        }


def rules_for(metric_key: str | None) -> dict[str, tuple[tuple[str, ...], ...]] | None:
    if not metric_key:
        return None
    return METRIC_SQL_RULES.get(metric_key)


def _matched_group(
    group: tuple[str, ...], columns: set[str], tables: set[str], text: str
) -> bool:
    for token in group:
        lowered = token.lower()
        # 纯字段/表名：只认真实 READ 到的列或表；这是防止别名伪装的核心。
        if lowered in columns or lowered in tables:
            return True
        # 带空格/括号的字段表达式（如 count(distinct）：退回到实际读取列判断。
        if "(" in lowered:
            inner = lowered.replace("count(distinct", "").replace("(", "").replace(")", "").strip()
            if inner and inner in columns:
                return True
        # 极少数无法内省的情况（refs=None）由调用方标记 uncertain，不在这里放水。
    return False


def evaluate_metric_binding(
    metric_key: str | None,
    *,
    tables: list[str] | None,
    columns: list[str] | None,
    reference_available: bool,
    normalized_sql: str = "",
) -> BindingResult:
    """用「SQLite 实际读取的表/列」校验指标口径。

    reference_available=False 表示无法解析引用（SQL 非法 / 无连接）：
    此时返回 unknown，而不是 verified。
    """
    if not metric_key:
        return BindingResult(status="unknown", reason="未识别到指标口径")
    rules = METRIC_SQL_RULES.get(metric_key)
    if not rules:
        return BindingResult(status="unknown", metric=metric_key, reason="指标未登记 SQL 绑定规则")

    table_set = {t.lower() for t in (tables or [])}
    col_set = {c.lower() for c in (columns or [])}
    tokens = sorted(table_set | col_set)

    if not reference_available:
        return BindingResult(
            status="unknown",
            metric=metric_key,
            matched_tables=sorted(table_set),
            matched_columns=sorted(col_set),
            rule=_rule_dict(rules),
            reason="无法从 SQL 编译结果解析字段引用，不能确认指标口径",
        )

    missing: list[str] = []
    any_of = rules.get("any_of")
    if any_of and not any(
        _matched_group(group, col_set, table_set, normalized_sql) for group in any_of
    ):
        missing.extend(token for group in any_of for token in group)

    all_of = rules.get("all_of")
    if all_of:
        for group in all_of:
            if not _matched_group(group, col_set, table_set, normalized_sql):
                missing.append(" / ".join(group))

    if not missing:
        return BindingResult(
            status="verified",
            metric=metric_key,
            matched_tables=sorted(table_set),
            matched_columns=sorted(col_set),
            matched_tokens=tokens,
            rule=_rule_dict(rules),
            reason="SQL 实际读取的字段满足指标口径",
        )

    fallback = DIRECT_COLUMN_FALLBACK.get(metric_key, ())
    if fallback and any(name in col_set for name in fallback):
        return BindingResult(
            status="verified",
            metric=metric_key,
            matched_tables=sorted(table_set),
            matched_columns=sorted(col_set),
            matched_tokens=tokens,
            rule=_rule_dict(rules),
            reason=f"SQL 读取了表中预计算的指标列 {', '.join(fallback)}",
        )

    return BindingResult(
        status="mismatch",
        metric=metric_key,
        matched_tables=sorted(table_set),
        matched_columns=sorted(col_set),
        matched_tokens=tokens,
        missing=list(dict.fromkeys(missing)),
        rule=_rule_dict(rules),
        reason=(
            f"SQL 实际读取的字段不满足指标「{metric_key}」口径，"
            f"缺少：{', '.join(dict.fromkeys(missing))}"
        ),
    )


def _rule_dict(rules: dict[str, tuple[tuple[str, ...], ...]]) -> dict[str, Any]:
    return {key: [list(group) for group in value] for key, value in rules.items()}


def catalog_rule_consistency() -> list[str]:
    """检查「指标目录公式/来源」与「SQL 绑定规则」是否自洽。

    这不是运行时阻断，而是口径治理的自动检查：绑定规则里引用的字段/表，
    至少要在指标中心的公式、来源或别名里出现过，否则说明两边已经漂移。
    """
    from backend.analysis.metrics_catalog import get_metric

    issues: list[str] = []
    for metric_key, rules in METRIC_SQL_RULES.items():
        metric = get_metric(metric_key)
        if metric is None:
            issues.append(f"{metric_key}: 指标目录未登记该指标")
            continue
        corpus = " ".join(
            str(metric.get(field) or "")
            for field in ("formula", "source", "definition", "name")
        ).lower()
        corpus += " " + " ".join(str(a).lower() for a in metric.get("aliases") or ())
        groups = list(rules.get("any_of") or ()) + list(rules.get("all_of") or ())
        for group in groups:
            if not any(token.lower() in corpus for token in group):
                issues.append(
                    f"{metric_key}: 绑定规则字段 {group} 未在指标目录公式/来源中出现"
                )
    return issues


def primary_metric_for_question(question: str) -> str | None:
    """问题命中的第一个指标（按指标中心的匹配得分）。用于业务语义校验。"""
    from backend.analysis.metrics_catalog import matched_metrics

    hits = matched_metrics(question, limit=1)
    return hits[0]["key"] if hits else None
