from __future__ import annotations

import re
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
    """一次指标语义校验的结果（结构化，供 Agent / Trace 使用）。

    三个状态必须分开看：
    - field_binding_status：SQL 实际读取的字段是否满足指标口径；
    - formula_status：公式/聚合方式是否正确（无法证明时 unknown）；
    - semantic_status：综合结论。字段存在不等于公式正确。
    """

    status: str  # verified | mismatch | unknown（兼容字段，等于 semantic_status）
    metric: str | None = None
    field_binding_status: str = "unknown"
    formula_status: str = "unknown"
    semantic_status: str = "unknown"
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
            "field_binding_status": self.field_binding_status,
            "formula_status": self.formula_status,
            "semantic_status": self.semantic_status,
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
    """检查字段依赖组是否满足。

    区分表名和字段名（3.6）：只有 token 在 _TABLE_TOKENS 中时才检查表集合，
    其余 token 只检查列集合。这避免「orders 表满足 orders 字段规则」的误判，
    同时保留「从 orders 表读取」作为有效表依赖。
    """
    for token in group:
        lowered = token.lower()
        # 字段名：只认真实 READ 到的列
        if lowered in columns:
            return True
        # 表名：只对显式标记为表依赖的 token 检查表集合
        if lowered in _TABLE_TOKENS and lowered in tables:
            return True
        # 带空格/括号的字段表达式（如 count(distinct）
        if "(" in lowered:
            inner = lowered.replace("count(distinct", "").replace("(", "").replace(")", "").strip()
            if inner and inner in columns:
                return True
    return False

# 这些 token 是表名，不是字段名。在规则中作为表依赖检查。
# 只在 _matched_group 中对这些 token 检查表集合，其余 token 只检查列。
_TABLE_TOKENS = frozenset(
    {"orders", "shops", "experiment_assignments", "product_events", "product_feedback", "reports"}
)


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
        return BindingResult(
            status="unknown",
            field_binding_status="unknown",
            formula_status="unknown",
            semantic_status="unknown",
            reason="未识别到指标口径",
        )
    rules = METRIC_SQL_RULES.get(metric_key)
    if not rules:
        return BindingResult(
            status="unknown",
            metric=metric_key,
            field_binding_status="unknown",
            formula_status="unknown",
            semantic_status="unknown",
            reason="指标未登记 SQL 绑定规则",
        )

    table_set = {t.lower() for t in (tables or [])}
    col_set = {c.lower() for c in (columns or [])}
    tokens = sorted(table_set | col_set)

    if not reference_available:
        return BindingResult(
            status="unknown",
            metric=metric_key,
            field_binding_status="unknown",
            formula_status="unknown",
            semantic_status="unknown",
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
        # 字段依赖通过后，再分别做公式与业务过滤校验。
        formula_status, formula_reason = _check_formula(metric_key, normalized_sql)
        filter_status, filter_reason = _check_required_filters(
            metric_key, sorted(table_set), normalized_sql
        )
        reasons = [r for r in (formula_reason, filter_reason) if r]
        reason = "SQL 实际读取的字段满足指标口径" + (
            "；" + "；".join(reasons) if reasons else ""
        )
        if formula_status == "mismatch" or filter_status == "mismatch":
            semantic_status = "mismatch"
        elif formula_status == "unknown" or filter_status == "unknown":
            semantic_status = "unknown"
        else:
            semantic_status = "verified"
        return BindingResult(
            status=semantic_status,
            metric=metric_key,
            field_binding_status="verified",
            formula_status=formula_status,
            semantic_status=semantic_status,
            matched_tables=sorted(table_set),
            matched_columns=sorted(col_set),
            matched_tokens=tokens,
            rule=_rule_dict(rules),
            reason=reason,
        )

    fallback = DIRECT_COLUMN_FALLBACK.get(metric_key, ())
    if fallback and any(name in col_set for name in fallback):
        # 预计算列（如上传表里的 ctr 列）不能无条件 verified：
        # 任意上传表都可以有同名列，但没有可信元数据证明它按正确口径计算。
        # 只有内置表（daily_metrics / orders 等）的同名列才视为可信预计算。
        # 这里标记为 unknown，除非后续增加了来源元数据校验。
        return BindingResult(
            status="unknown",
            metric=metric_key,
            field_binding_status="unknown",
            formula_status="unknown",
            semantic_status="unknown",
            matched_tables=sorted(table_set),
            matched_columns=sorted(col_set),
            matched_tokens=tokens,
            rule=_rule_dict(rules),
            reason=(
                f"SQL 读取了预计算列 {', '.join(fallback)}，"
                "但无法确认其计算口径是否与指标定义一致（缺少来源元数据）"
            ),
        )

    return BindingResult(
        status="mismatch",
        metric=metric_key,
        field_binding_status="mismatch",
        formula_status="unknown",
        semantic_status="mismatch",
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


# 受控公式规则：比率指标的分子/分母 token（按顺序）。
# 这是轻量表达式校验，不追求完整 SQL AST；无法确认时返回 unknown，不强行 verified。
_FORMULA_RULES: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "ctr": (("clicks",), ("impressions",)),
    "order_cvr": (("orders", "order_id"), ("clicks",)),
    "aov": (("gmv", "total_amount", "pay_amount", "amount"), ("orders", "order_id")),
    "arpu": (("gmv", "total_amount", "pay_amount", "amount"), ("user_id",)),
}

# 指标必须满足的业务过滤条件。缺少时不能把「字段对了」当成「口径对了」。
_REQUIRED_FILTER_RULES: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    # 订单表营收必须限定支付成功；payments 表本身即为支付流水，不强制。
    "revenue": (("orders",), ("pay_status",)),
}


def _token_present(tokens: tuple[str, ...], text: str) -> bool:
    return any(
        re.search(rf"(?<![a-z0-9_]){re.escape(t.lower())}(?![a-z0-9_])", text)
        for t in tokens
    )


def _top_level_select_items(sql: str) -> list[str]:
    """取出最外层 SELECT 列表；只做轻量括号层级切分，不追求完整 SQL AST。"""
    lower = sql.lower()
    depth = 0
    select_start: int | None = None
    from_start: int | None = None
    for index, char in enumerate(lower):
        if char == "(":
            depth += 1
            continue
        if char == ")":
            depth = max(0, depth - 1)
            continue
        if depth:
            continue
        before = lower[index - 1] if index else " "
        if select_start is None and lower.startswith("select", index):
            after = lower[index + 6] if index + 6 < len(lower) else " "
            if not (before.isalnum() or before == "_") and not (after.isalnum() or after == "_"):
                select_start = index
        elif select_start is not None and lower.startswith("from", index):
            after = lower[index + 4] if index + 4 < len(lower) else " "
            if not (before.isalnum() or before == "_") and not (after.isalnum() or after == "_"):
                from_start = index
                break
    if select_start is None or from_start is None:
        return []
    body = lower[select_start + 6 : from_start]
    items: list[str] = []
    depth = 0
    start = 0
    for index, char in enumerate(body):
        if char == "(":
            depth += 1
        elif char == ")":
            depth = max(0, depth - 1)
        elif char == "," and depth == 0:
            items.append(body[start:index].strip())
            start = index + 1
    items.append(body[start:].strip())
    return [item for item in items if item]


def _metric_expression(normalized_sql: str, metric_key: str) -> str:
    """优先取别名为指标名的 SELECT 表达式，避免别的除号为错误公式背书。"""
    for item in _top_level_select_items(normalized_sql):
        alias = re.search(r"([a-z_][\w$]*)\s*$", item)
        if alias and alias.group(1) == metric_key.lower():
            return item
    return normalized_sql


def _has_float_promotion(text: str) -> bool:
    return bool(
        re.search(r"\b1\.0\b", text)
        or re.search(r"\bcast\s*\([^)]*\bas\s+(?:real|float|double)\b", text)
    )


def _has_zero_guard(text: str) -> bool:
    return bool(re.search(r"\bnullif\s*\(", text) or re.search(r"\bcase\b", text))


def _check_required_filters(
    metric_key: str, tables: list[str] | None, normalized_sql: str
) -> tuple[str, str]:
    rule = _REQUIRED_FILTER_RULES.get(metric_key)
    if not rule:
        return "not_applicable", ""
    table_tokens, filter_tokens = rule
    table_set = {t.lower() for t in (tables or [])}
    if not any(token in table_set for token in table_tokens):
        return "not_applicable", ""
    if not _token_present(filter_tokens, normalized_sql):
        return (
            "mismatch",
            f"指标「{metric_key}」要求过滤 {'/'.join(filter_tokens)}，但 SQL 未包含该条件",
        )
    return "verified", "必要业务过滤条件存在"


def _check_formula(metric_key: str, normalized_sql: str) -> tuple[str, str]:
    """轻量公式校验（3.7）。

    返回 (formula_status, reason)：verified / mismatch / unknown / not_applicable。
    - 比率指标必须包含除号；
    - 检查别名对应表达式中的分子/分母方向，避免其他正确除号背书；
    - 识别 AVG(行级比率) 与 SQLite 整数除法风险；
    - 无法确认时返回 unknown，而不是 verified。
    """
    rule = _FORMULA_RULES.get(metric_key)
    if not rule:
        return "not_applicable", "该指标未配置公式校验规则（field binding 已通过）"
    sql = normalized_sql or ""
    if not sql:
        return "unknown", "缺少 SQL 文本，无法验证计算公式"
    expression = _metric_expression(sql, metric_key)
    if "/" not in expression:
        return "mismatch", f"指标「{metric_key}」是比率指标，但 SQL 未包含除法运算"

    numerator_tokens, denominator_tokens = rule
    if (
        re.search(r"\bavg\s*\(", expression)
        and _token_present(numerator_tokens, expression)
        and _token_present(denominator_tokens, expression)
    ):
        return (
            "mismatch",
            f"指标「{metric_key}」应使用 SUM(分子)/SUM(分母)，"
            "不能使用 AVG(行级比率)",
        )

    correct = 0
    reverse = 0
    for index, char in enumerate(expression):
        if char != "/":
            continue
        before, after = expression[:index], expression[index + 1 :]
        numerator_before = _token_present(numerator_tokens, before)
        denominator_after = _token_present(denominator_tokens, after)
        denominator_before = _token_present(denominator_tokens, before)
        numerator_after = _token_present(numerator_tokens, after)
        if numerator_before and denominator_after and not (
            denominator_before and numerator_after
        ):
            correct += 1
        elif denominator_before and numerator_after and not (
            numerator_before and denominator_after
        ):
            reverse += 1

    if reverse and correct:
        return (
            "unknown",
            f"指标「{metric_key}」的别名表达式同时存在正向和反向除法，无法确认口径",
        )
    if reverse:
        return "mismatch", f"指标「{metric_key}」的分子/分母方向相反"
    if not correct:
        return "unknown", f"无法确认指标「{metric_key}」的分子/分母与除法的关系"

    reason = "分子在除号前、分母在除号后"
    if not _has_float_promotion(expression):
        return (
            "unknown",
            reason + "；但未显式 *1.0 或 CAST AS REAL，SQLite 整数除法可能截断",
        )
    if not _has_zero_guard(expression):
        reason += "；未显式 NULLIF/CASE 除零保护（风险提示，不否定方向）"
    return "verified", reason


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
