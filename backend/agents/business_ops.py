from __future__ import annotations

import math
from dataclasses import dataclass
from statistics import mean, stdev
from typing import Any

from backend.tools.sql_executor import run_query

"""经营分析 Agent：把「数据查出来」升级成「把数据分析清楚」。

与 SqlAgent（自然语言→SQL）分工：SqlAgent 负责把数据查出来，
BusinessOpsAgent 负责规则化、可解释的业务分析——异动诊断、贡献度拆解、
用户/商家分层、A/B 实验分析。两者共享底层 run_query 与只读安全基线。

分析能力用规则（Python 计算）实现，可解释、可测试；不做 LLM 黑盒，
因为「GMV 跌了 → 定位到哪个维度贡献了多少」这种结论必须有可验证的数字证据。
"""

# 可诊断的指标白名单：列名 → 中文标签
METRICS: dict[str, str] = {
    "gmv": "GMV",
    "orders": "订单量",
    "clicks": "点击量",
    "impressions": "曝光量",
}


@dataclass
class _Period:
    start: str
    end: str
    days: int
    total: float


class BusinessOpsAgent:
    """规则化经营分析。数据来自 daily_metrics（本地生活平台每日指标）。"""

    def diagnose_anomaly(
        self,
        metric: str = "gmv",
        current_days: int = 3,
        baseline_days: int = 3,
    ) -> dict[str, Any]:
        """异动诊断 + 贡献度分析。

        对比「最近 current_days 天」与「之前 baseline_days 天」的指标变化，
        把总变化拆解到城市、品类、城市×品类三个维度，输出贡献额与贡献占比，
        并给出可读结论。核心是可验证：各维度贡献额之和 == 总变化额。

        metric: gmv / orders / clicks / impressions
        """
        if metric not in METRICS:
            raise ValueError(f"不支持的指标 {metric}，可选：{', '.join(METRICS)}")

        rows = run_query(
            f"SELECT date, city, category, {metric} AS v FROM daily_metrics"
        ).rows
        if not rows:
            return {"type": "anomaly_diagnosis", "metric": metric, "answer": "无数据可诊断。"}

        dates = sorted({r["date"] for r in rows})
        max_date = dates[-1]
        cur_start, cur_end, cur_dates = _window(dates, max_date, current_days, offset=0)
        base_start, base_end, base_dates = _window(
            dates, max_date, baseline_days, offset=current_days
        )

        cur_rows = [r for r in rows if r["date"] in cur_dates]
        base_rows = [r for r in rows if r["date"] in base_dates]
        cur_total = sum(r["v"] for r in cur_rows)
        base_total = sum(r["v"] for r in base_rows)
        change = cur_total - base_total
        relative = change / base_total if base_total else 0.0

        # 三个维度的贡献度拆解
        city_contrib = _contributions(cur_rows, base_rows, key=lambda r: r["city"])
        category_contrib = _contributions(cur_rows, base_rows, key=lambda r: r["category"])
        cross_contrib = _contributions(
            cur_rows, base_rows, key=lambda r: (r["city"], r["category"])
        )

        # 城市×品类交叉里，变动绝对值最大的前 6 个作为「主要驱动维度」
        top_drivers = sorted(cross_contrib, key=lambda c: abs(c["change"]), reverse=True)[:6]

        return {
            "type": "anomaly_diagnosis",
            "metric": metric,
            "metric_label": METRICS[metric],
            "current_period": {
                "start": cur_start,
                "end": cur_end,
                "days": current_days,
                "total": cur_total,
            },
            "baseline_period": {
                "start": base_start,
                "end": base_end,
                "days": baseline_days,
                "total": base_total,
            },
            "change": {"absolute": change, "relative": relative},
            "city_contributions": city_contrib,
            "category_contributions": category_contrib,
            "cross_contributions": cross_contrib,
            "top_drivers": top_drivers,
            "evidence": _evidence(METRICS[metric], top_drivers, change),
            "answer": _compose_answer(METRICS[metric], change, relative, top_drivers),
        }

    # ---- 用户 / 商家分层 ----

    def segment_users(self) -> dict[str, Any]:
        """用户分层：按累计 GMV 分三档（高/中/低价值），看价值集中度。"""
        rows = run_query(
            "SELECT user_id, SUM(gmv) AS gmv FROM user_orders GROUP BY user_id ORDER BY gmv DESC"
        ).rows
        if not rows:
            return {"type": "user_segmentation", "answer": "无用户数据。"}

        total_gmv = sum(r["gmv"] for r in rows)
        total_users = len(rows)
        tiers = _tier_segments(rows, ("高价值", "中价值", "低价值"), (0.2, 0.6, 1.0))
        top = tiers[0]
        return {
            "type": "user_segmentation",
            "method": "gmv_tier",
            "total_users": total_users,
            "total_gmv": total_gmv,
            "segments": tiers,
            "answer": (
                f"共 {total_users} 个用户，累计 GMV ¥{total_gmv:,.0f}。"
                f"{top['tier']}用户（前 20%）{top['user_count']} 人，"
                f"贡献 {top['gmv_share'] * 100:.1f}% 的 GMV，人均 ¥{top['avg_gmv_per_user']:,.0f}。"
            ),
        }

    def segment_shops(self) -> dict[str, Any]:
        """商家分层：按 GMV 排序，看头部商家集中度（帕累托）。"""
        rows = run_query(
            "SELECT s.shop_name, s.city, s.category, SUM(o.gmv) AS gmv "
            "FROM user_orders o JOIN shops s ON o.shop_id = s.shop_id "
            "GROUP BY s.shop_id ORDER BY gmv DESC"
        ).rows
        if not rows:
            return {"type": "shop_segmentation", "answer": "无商家数据。"}

        total_gmv = sum(r["gmv"] for r in rows)
        total_shops = len(rows)
        top_n = max(1, round(total_shops * 0.2))
        top_share = sum(r["gmv"] for r in rows[:top_n]) / total_gmv if total_gmv else 0.0

        top_shops = [
            {**r, "gmv_share": r["gmv"] / total_gmv if total_gmv else 0.0}
            for r in rows[:5]
        ]
        top_names = "、".join(f"{s['shop_name']}(¥{s['gmv']:,.0f})" for s in top_shops[:3])
        return {
            "type": "shop_segmentation",
            "total_shops": total_shops,
            "total_gmv": total_gmv,
            "top_shops": top_shops,
            "pareto": {"top_20pct_shop_share": top_share},
            "answer": (
                f"共 {total_shops} 家商家。前 {top_n} 家（约 20%）贡献了 "
                f"{top_share * 100:.1f}% 的 GMV，头部集中度{'高' if top_share > 0.5 else '一般'}。"
                f"头部商家：{top_names}。"
            ),
        }

    # ---- A/B 实验分析 ----

    def analyze_experiment(self) -> dict[str, Any]:
        """A/B 实验分析：control vs treatment 人均 GMV 差异 + 显著性检验。

        用大样本 z 检验（Welch t-test 的正态近似）判断两组人均 GMV 差异是否显著。
        """
        rows = run_query(
            "SELECT u.experiment_group, o.user_id, SUM(o.gmv) AS gmv "
            "FROM user_orders o JOIN users u ON o.user_id = u.user_id "
            "GROUP BY o.user_id, u.experiment_group"
        ).rows
        control = [r["gmv"] for r in rows if r["experiment_group"] == "control"]
        treatment = [r["gmv"] for r in rows if r["experiment_group"] == "treatment"]
        if not control or not treatment:
            return {"type": "ab_experiment", "answer": "缺少实验分组数据。"}

        m1, m2 = mean(control), mean(treatment)
        s1, s2 = stdev(control), stdev(treatment)
        n1, n2 = len(control), len(treatment)
        se = math.sqrt(s1 * s1 / n1 + s2 * s2 / n2)
        # z = (treatment - control) / se：正值表示 treatment 更高
        z = (m2 - m1) / se if se else 0.0
        p = 2 * (1 - _norm_cdf(abs(z)))
        significant = p < 0.05
        lift_abs = m2 - m1
        lift_rel = lift_abs / m1 if m1 else 0.0

        return {
            "type": "ab_experiment",
            "metric": "人均 GMV",
            "control": {"user_count": n1, "avg_gmv": m1, "std": s1, "total_gmv": sum(control)},
            "treatment": {"user_count": n2, "avg_gmv": m2, "std": s2, "total_gmv": sum(treatment)},
            "lift": {"absolute": lift_abs, "relative": lift_rel},
            "statistical_test": {
                "method": "z-test（Welch t-test 大样本近似）",
                "z": z,
                "p_value": p,
                "significant": significant,
                "alpha": 0.05,
            },
            "answer": (
                f"实验组（treatment）人均 GMV ¥{m2:,.0f}，对照组 ¥{m1:,.0f}，"
                f"提升 {lift_rel * 100:.1f}%。"
                f"{'差异显著（p=' + format(p, '.4f') + ' < 0.05），可判定实验有效。' if significant else '差异不显著（p=' + format(p, '.4f') + '），暂不能下结论。'}"
            ),
        }


def _tier_segments(
    rows: list[dict[str, Any]], labels: tuple[str, ...], bounds: tuple[float, ...]
) -> list[dict[str, Any]]:
    """按累计 GMV 从高到低切分，返回各档统计（人数 / GMV / 占比 / 人均）。"""
    total_gmv = sum(r["gmv"] for r in rows)
    n = len(rows)
    segments = []
    prev_idx = 0
    for label, bound in zip(labels, bounds):
        end_idx = min(n, round(n * bound))
        bucket = rows[prev_idx:end_idx]
        prev_idx = end_idx
        gmv = sum(r["gmv"] for r in bucket)
        segments.append(
            {
                "tier": label,
                "user_count": len(bucket),
                "gmv": gmv,
                "gmv_share": gmv / total_gmv if total_gmv else 0.0,
                "avg_gmv_per_user": gmv / len(bucket) if bucket else 0.0,
            }
        )
    return segments


def _norm_cdf(z: float) -> float:
    """标准正态分布 CDF（用 erf 实现，零依赖）。"""
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


def _window(
    dates: list[str], max_date: str, days: int, offset: int
) -> tuple[str, str, set[str]]:
    """从 max_date 往前数 offset 天开始，取 days 天的窗口。返回 (start, end, 日期集合)。"""
    idx = len(dates) - 1 - offset
    end = dates[idx]
    start = dates[max(0, idx - days + 1)]
    window = set(dates[max(0, idx - days + 1) : idx + 1])
    return start, end, window


def _contributions(
    cur_rows: list[dict[str, Any]],
    base_rows: list[dict[str, Any]],
    key: Any,
) -> list[dict[str, Any]]:
    """按 key（city / category / (city,category)）分组，算两个周期贡献额与贡献占比。"""
    cur_map: dict[Any, float] = {}
    base_map: dict[Any, float] = {}
    for r in cur_rows:
        cur_map[key(r)] = cur_map.get(key(r), 0.0) + r["v"]
    for r in base_rows:
        base_map[key(r)] = base_map.get(key(r), 0.0) + r["v"]

    total_change = sum(cur_map.values()) - sum(base_map.values())
    denom = sum(abs(cur_map.get(k, 0.0) - base_map.get(k, 0.0)) for k in set(cur_map) | set(base_map))

    result = []
    for k in sorted(set(cur_map) | set(base_map)):
        current = cur_map.get(k, 0.0)
        baseline = base_map.get(k, 0.0)
        delta = current - baseline
        if isinstance(k, tuple):
            dim = {"city": k[0], "category": k[1]}
        else:
            dim = {"dim": k}
        result.append(
            {
                **dim,
                "current": current,
                "baseline": baseline,
                "change": delta,
                "contribution_ratio": delta / total_change if total_change else 0.0,
                "attention": abs(delta) / denom if denom else 0.0,
            }
        )
    # 按贡献额降序：正向拉动在前
    return sorted(result, key=lambda c: c["change"], reverse=True)


def _evidence(label: str, top_drivers: list[dict[str, Any]], change: float) -> str:
    if not top_drivers:
        return "无显著维度变动。"
    direction = "增长" if change >= 0 else "下降"
    pieces = []
    for d in top_drivers[:3]:
        where = f"{d.get('city', '')}×{d.get('category', '')}" if "city" in d else d["dim"]
        sign = "增" if d["change"] >= 0 else "减"
        pieces.append(f"{where} {sign} ¥{abs(d['change']):,.0f}")
    return f"整体{label}{direction} ¥{abs(change):,.0f}，主要来自：" + "、".join(pieces)


def _compose_answer(
    label: str,
    change: float,
    relative: float,
    top_drivers: list[dict[str, Any]],
) -> str:
    if not top_drivers:
        return f"{label}无变化。"
    direction = "上升" if change >= 0 else "下降"
    arrow = "↑" if change >= 0 else "↓"
    lines = [
        f"最近周期 {label} {direction} ¥{abs(change):,.0f}（{arrow}{relative * 100:.1f}%）。",
        "主要驱动维度：",
    ]
    for d in top_drivers[:4]:
        where = f"{d.get('city', '')}·{d.get('category', '')}" if "city" in d else d["dim"]
        sign = "拉动增长" if d["change"] >= 0 else "拖累"
        lines.append(f"  - {where}：{sign} ¥{abs(d['change']):,.0f}")
    return "\n".join(lines)
