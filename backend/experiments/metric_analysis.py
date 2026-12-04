from __future__ import annotations

import math
from dataclasses import dataclass
from statistics import NormalDist, mean, stdev
from typing import Any

"""组间指标分析：差异、P 值、置信区间。

统计方法选择原则——**能不用 t 检验就不用**：先看指标是不是比率型。

- 比率型（转化率、支付成功率）：用两比例 z 检验（pooled 标准误）。
- 连续型（人均 GMV、客单价）：用 Welch t 检验（不假设等方差）。
  老代码里的 z 检验只在样本大时近似成立，样本小会低估尾部，
  这里换成 Welch t 检验并给出自由度。

另外必须处理**多重比较**：一次实验看 5 个指标，p < 0.05 的概率会被放大到
约 23%，必然出现「某个指标显著」——但那是假阳性。这里提供 Bonferroni 与
Benjamini–Hochberg 两种校正方式，并在报告里显式给出校正后的 p 值。
"""

_ND = NormalDist()


@dataclass(frozen=True)
class MetricComparison:
    """两个变体之间某个指标的对比结果。"""

    metric: str
    metric_type: str
    control_value: float
    treatment_value: float
    control_n: int
    treatment_n: int
    absolute_diff: float
    relative_lift: float | None  # 基线为 0 时不可计算
    p_value: float
    confidence_level: float
    ci_low: float
    ci_high: float
    method: str
    significant: bool
    alpha: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "metric": self.metric,
            "metric_type": self.metric_type,
            "control_value": round(self.control_value, 6),
            "treatment_value": round(self.treatment_value, 6),
            "control_n": self.control_n,
            "treatment_n": self.treatment_n,
            "absolute_diff": round(self.absolute_diff, 6),
            "relative_lift": (
                round(self.relative_lift, 6) if self.relative_lift is not None else None
            ),
            "p_value": round(self.p_value, 6),
            "confidence_level": self.confidence_level,
            "ci_low": round(self.ci_low, 6),
            "ci_high": round(self.ci_high, 6),
            "ci_excludes_zero": self.ci_low > 0 or self.ci_high < 0,
            "method": self.method,
            "significant": self.significant,
            "alpha": self.alpha,
        }


# --------------------------------------------------------------------------
# 比率型
# --------------------------------------------------------------------------

def compare_rates(
    control_successes: int,
    control_total: int,
    treatment_successes: int,
    treatment_total: int,
    alpha: float = 0.05,
    metric: str = "conversion_rate",
    confidence_level: float = 0.95,
) -> MetricComparison:
    """两比例 z 检验（pooled 标准误）。"""
    if control_total <= 0 or treatment_total <= 0:
        raise ValueError("两组样本量都必须大于 0")
    p1 = control_successes / control_total
    p2 = treatment_successes / treatment_total
    pooled = (control_successes + treatment_successes) / (control_total + treatment_total)
    se = math.sqrt(pooled * (1 - pooled) * (1 / control_total + 1 / treatment_total))
    diff = p2 - p1
    z = diff / se if se else 0.0
    p_value = 2 * (1 - _ND.cdf(abs(z)))
    crit = _ND.inv_cdf(1 - (1 - confidence_level) / 2)
    ci_low = diff - crit * se
    ci_high = diff + crit * se
    return MetricComparison(
        metric=metric,
        metric_type="rate",
        control_value=p1,
        treatment_value=p2,
        control_n=control_total,
        treatment_n=treatment_total,
        absolute_diff=diff,
        relative_lift=(diff / p1) if p1 else None,
        p_value=p_value,
        confidence_level=confidence_level,
        ci_low=ci_low,
        ci_high=ci_high,
        method="两比例 z 检验（pooled 标准误）",
        significant=p_value < alpha,
        alpha=alpha,
    )


# --------------------------------------------------------------------------
# 连续型
# --------------------------------------------------------------------------

def compare_means(
    control_values: list[float],
    treatment_values: list[float],
    alpha: float = 0.05,
    metric: str = "mean",
    confidence_level: float = 0.95,
) -> MetricComparison:
    """Welch t 检验：不假设两组方差相等。"""
    if len(control_values) < 2 or len(treatment_values) < 2:
        raise ValueError("两组样本量都必须 ≥ 2 才能做连续型检验")
    n1, n2 = len(control_values), len(treatment_values)
    m1, m2 = mean(control_values), mean(treatment_values)
    v1, v2 = stdev(control_values) ** 2, stdev(treatment_values) ** 2
    se = math.sqrt(v1 / n1 + v2 / n2)
    diff = m2 - m1
    if se == 0:
        t = 0.0
        p_value = 1.0
        df = float(n1 + n2 - 2)
        crit = _ND.inv_cdf(1 - (1 - confidence_level) / 2)
        ci_low = ci_high = diff
    else:
        t = diff / se
        df = (v1 / n1 + v2 / n2) ** 2 / (
            (v1 / n1) ** 2 / (n1 - 1) + (v2 / n2) ** 2 / (n2 - 1)
        )
        p_value = 2 * (1 - _t_cdf(abs(t), df))
        crit = _t_cdf_inv(1 - (1 - confidence_level) / 2, df)
        ci_low = diff - crit * se
        ci_high = diff + crit * se
    return MetricComparison(
        metric=metric,
        metric_type="continuous",
        control_value=m1,
        treatment_value=m2,
        control_n=n1,
        treatment_n=n2,
        absolute_diff=diff,
        relative_lift=(diff / m1) if m1 else None,
        p_value=p_value,
        confidence_level=confidence_level,
        ci_low=ci_low,
        ci_high=ci_high,
        method="Welch t 检验（不假设等方差）",
        significant=p_value < alpha,
        alpha=alpha,
    )


def _t_cdf(t: float, df: float) -> float:
    """t 分布 CDF（通过不完全 beta 函数计算）。"""
    x = df / (df + t * t)
    ib = _regularized_incomplete_beta(df / 2.0, 0.5, x)
    if t > 0:
        return 1.0 - 0.5 * ib
    return 0.5 * ib


def _t_cdf_inv(p: float, df: float) -> float:
    """t 分布分位数（二分搜索，精度足够）。"""
    if p <= 0.5:
        return -_t_cdf_inv(1 - p, df)
    lo, hi = 0.0, 100.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if _t_cdf(mid, df) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def _regularized_incomplete_beta(a: float, b: float, x: float) -> float:
    """正则化不完全 beta 函数 I_x(a,b)。"""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    lbeta = math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b)
    front = math.exp(math.log(x) * a + math.log(1 - x) * b - lbeta) / a
    if x < (a + 1) / (a + b + 2):
        return front * _beta_series(a, b, x)
    # 继续递推
    return 1.0 - math.exp(
        math.log(1 - x) * b + math.log(x) * a - lbeta
    ) / b * _beta_series(b, a, 1 - x)


def _beta_series(a: float, b: float, x: float) -> float:
    """连分式展开计算不完全 beta。"""
    tiny = 1e-30
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < tiny:
        d = tiny
    d = 1.0 / d
    h = d
    for m in range(1, 300):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < tiny:
            d = tiny
        c = 1.0 + aa / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < tiny:
            d = tiny
        c = 1.0 + aa / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 3e-16:
            break
    return h


# --------------------------------------------------------------------------
# 多重比较校正
# --------------------------------------------------------------------------

def bonferroni(p_values: list[float]) -> list[float]:
    """Bonferroni 校正：保守，但简单，family-wise error rate ≤ α。"""
    m = len(p_values)
    if m == 0:
        return []
    return [min(1.0, p * m) for p in p_values]


def benjamini_hochberg(p_values: list[float]) -> list[float]:
    """Benjamini–Hochberg 校正：控制 FDR，比 Bonferroni 更宽松也更常用。"""
    m = len(p_values)
    if m == 0:
        return []
    order = sorted(range(m), key=lambda i: p_values[i])
    adjusted = [0.0] * m
    prev = 1.0
    for rank in range(m - 1, -1, -1):
        idx = order[rank]
        value = min(prev, p_values[idx] * m / (rank + 1))
        adjusted[idx] = min(1.0, value)
        prev = adjusted[idx]
    return adjusted


def adjust_p_values(
    p_values: list[float], method: str = "bh"
) -> list[float]:
    """按指定方法做多重比较校正。"""
    if method == "bonferroni":
        return bonferroni(p_values)
    if method == "none":
        return list(p_values)
    return benjamini_hochberg(p_values)


# --------------------------------------------------------------------------
# 从订单事实计算变体指标
# --------------------------------------------------------------------------

def variant_metric_summary(
    orders: list[dict[str, Any]],
    metric_names: tuple[str, ...] | None = None,
    assignments: list[dict[str, Any]] | None = None,
) -> dict[str, dict[str, tuple[float, int]]]:
    """按变体汇总实验指标。

    订单口径：
    - 只把 pay_status='success' 且 order_status != 'cancelled' 的订单计入 GMV/订单数；
    - GMV 扣除 refund_amount，净额不低于 0；
    - paid_order_rate 的分子是成交流水，分母是该变体窗口内全部订单（含失败/取消）。

    assignments 不为空时，分母使用完整随机分流用户（含未下单用户）；
    不传 assignments 时只使用下单用户，调用方必须明确知道这一限制。
    """
    names = metric_names or ("avg_gmv", "avg_orders", "aov", "paid_order_rate")
    assignment_variants: dict[str, str] = {}
    if assignments is not None:
        for item in assignments:
            uid = item.get("user_id")
            variant = item.get("variant")
            if uid is not None and variant:
                assignment_variants[str(uid)] = str(variant)

    by_user: dict[tuple[str, str], dict[str, float]] = {}
    if assignments is not None:
        for uid, variant in assignment_variants.items():
            by_user[(variant, uid)] = {"gmv": 0.0, "orders": 0.0}
    total_orders_by_variant: dict[str, int] = {}
    paid_orders_by_variant: dict[str, int] = {}

    for order in orders:
        uid = str(order.get("user_id"))
        if assignments is not None:
            if uid not in assignment_variants:
                continue
            variant = assignment_variants[uid]
        else:
            variant = str(order.get("variant") or "")
            if not variant:
                continue
        total_orders_by_variant[variant] = total_orders_by_variant.get(variant, 0) + 1
        if order.get("pay_status") != "success" or order.get("order_status") == "cancelled":
            continue
        paid_orders_by_variant[variant] = paid_orders_by_variant.get(variant, 0) + 1
        agg = by_user.setdefault((variant, uid), {"gmv": 0.0, "orders": 0.0})
        net = max(
            float(order.get("total_amount", 0.0))
            - float(order.get("refund_amount", 0.0) or 0.0),
            0.0,
        )
        agg["gmv"] += net
        agg["orders"] += 1

    grouped: dict[str, list[dict[str, float]]] = {}
    for (variant, _uid), agg in by_user.items():
        grouped.setdefault(variant, []).append(agg)

    summary: dict[str, dict[str, tuple[float, int]]] = {}
    for variant, rows in grouped.items():
        metrics: dict[str, tuple[float, int]] = {}
        n = len(rows)
        total_gmv = sum(r["gmv"] for r in rows)
        total_orders = sum(r["orders"] for r in rows)
        if "avg_gmv" in names:
            metrics["avg_gmv"] = (total_gmv / n if n else 0.0, n)
        if "avg_orders" in names:
            metrics["avg_orders"] = (total_orders / n if n else 0.0, n)
        if "aov" in names:
            metrics["aov"] = (total_gmv / total_orders if total_orders else 0.0, total_orders)
        if "paid_order_rate" in names:
            all_orders = total_orders_by_variant.get(variant, 0)
            paid = paid_orders_by_variant.get(variant, 0)
            metrics["paid_order_rate"] = (
                paid / all_orders if all_orders else 0.0,
                all_orders,
            )
        summary[variant] = metrics
    return summary


def variant_user_values(
    orders: list[dict[str, Any]],
    variant: str,
    metric: str = "gmv",
    assignments: list[dict[str, Any]] | None = None,
) -> list[float]:
    """取出某变体下每位用户的指标值（用于连续型检验的用户级样本）。

    assignments 不为空时，未下单用户以 0 纳入 gmv/orders 样本；
    aov 只对下单用户有定义，不使用 0 填充。
    """
    assigned_users: list[str] = []
    if assignments is not None:
        assigned_users = [
            str(item["user_id"])
            for item in assignments
            if item.get("variant") == variant and item.get("user_id") is not None
        ]
    per_user: dict[str, float] = {uid: 0.0 for uid in assigned_users}
    counts: dict[str, int] = {uid: 0 for uid in assigned_users}
    for order in orders:
        uid = str(order.get("user_id"))
        if assignments is not None and uid not in per_user:
            continue
        if assignments is None and order.get("variant") != variant:
            continue
        if order.get("pay_status") != "success" or order.get("order_status") == "cancelled":
            continue
        net = max(
            float(order.get("total_amount", 0.0))
            - float(order.get("refund_amount", 0.0) or 0.0),
            0.0,
        )
        per_user[uid] = per_user.get(uid, 0.0) + net
        counts[uid] = counts.get(uid, 0) + 1
    if metric == "gmv":
        return list(per_user.values())
    if metric == "orders":
        return [float(v) for v in counts.values()]
    if metric == "aov":
        return [per_user[u] / counts[u] for u in per_user if counts[u]]
    return list(per_user.values())
