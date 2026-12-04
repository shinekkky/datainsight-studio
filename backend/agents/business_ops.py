from __future__ import annotations

import json
import math
import sqlite3
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, time as dt_time, timedelta
from statistics import mean, stdev
from typing import Any

from backend.experiments.metric_analysis import compare_means
from backend.tools.sql_executor import run_query

"""经营分析 Agent：把「数据查出来」升级成「把数据分析清楚」。

所有规则化汇总都显式放宽行数上限并检查 truncated：分析结论必须基于完整
数据集，不能悄悄用前 200 行算总账。数据量超过上限时宁可报错，也不返回
基于截断数据的「看似完整」结论。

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

# 规则化分析需要全量数据；超过这个上限说明底层数据规模已经超出演示假设，
# 应改为 SQL 聚合而不是在 Python 里截断后求总和。
_ANALYSIS_MAX_ROWS = 100_000


def _analysis_query(sql: str, params: tuple[Any, ...] = (), label: str = "分析查询"):
    """执行分析查询并要求结果未被截断；截断时明确失败而不是给出错误结论。"""
    result = run_query(sql, params, max_rows=_ANALYSIS_MAX_ROWS)
    if result.truncated:
        raise RuntimeError(
            f"{label} 返回行数超过 {_ANALYSIS_MAX_ROWS}，为避免基于截断数据得出结论，已停止分析。"
        )
    return result.rows


@dataclass
class _Period:
    start: str
    end: str
    days: int
    total: float


class BusinessOpsAgent:
    """规则化经营分析。数据来自 daily_metrics（本地生活平台每日指标）。"""

    # ---- 工作台总览 ----

    def overview(self, current_days: int = 3, baseline_days: int = 3) -> dict[str, Any]:
        """工作台首页总览：核心 KPI、趋势、头部维度与异动预览。

        与诊断接口共用同一份 daily_metrics 数据与窗口口径，避免首页和
        诊断页出现两个不一致的「最近 3 天」。
        """
        current_days, baseline_days = _validate_window(current_days, baseline_days)
        rows = _analysis_query(
            "SELECT date, city, category, impressions, clicks, orders, gmv "
            "FROM daily_metrics",
            label="经营总览",
        )
        if not rows:
            return {"type": "overview", "answer": "暂无数据。", "kpis": [], "trend": []}

        dates = sorted({r["date"] for r in rows})
        cur_start, cur_end, cur_dates = _window(dates, dates[-1], current_days, 0)
        base_start, base_end, base_dates = _window(
            dates, dates[-1], baseline_days, current_days
        )
        cur_rows = [r for r in rows if r["date"] in cur_dates]
        base_rows = [r for r in rows if r["date"] in base_dates]
        cur = _sum_metrics(cur_rows)
        base = _sum_metrics(base_rows)

        # 最近 7 天逐日趋势（不足 7 天则全量）
        trend_dates = dates[-7:]
        trend: list[dict[str, Any]] = []
        for d in trend_dates:
            day = _sum_metrics([r for r in rows if r["date"] == d])
            trend.append(
                {
                    "date": d,
                    "gmv": day["gmv"],
                    "orders": day["orders"],
                    "impressions": day["impressions"],
                    "clicks": day["clicks"],
                    "ctr": _ratio(day["clicks"], day["impressions"]),
                    "order_cvr": _ratio(day["orders"], day["clicks"]),
                    "aov": _ratio(day["gmv"], day["orders"]),
                }
            )

        kpis = [
            _kpi("gmv", "GMV", cur["gmv"], base["gmv"], "currency", trend, "gmv"),
            _kpi("orders", "订单量", cur["orders"], base["orders"], "number", trend, "orders"),
            _kpi(
                "order_cvr", "下单转化率",
                _ratio(cur["orders"], cur["clicks"]),
                _ratio(base["orders"], base["clicks"]),
                "percent", trend, "order_cvr", rate=True,
            ),
            _kpi(
                "aov", "客单价",
                _ratio(cur["gmv"], cur["orders"]),
                _ratio(base["gmv"], base["orders"]),
                "currency", trend, "aov",
            ),
        ]

        top_city = _top_dimension(cur_rows, "city")
        top_category = _top_dimension(cur_rows, "category")

        # 异动预览：城市维度贡献额绝对值前 4
        city_contrib = _contributions(
            cur_rows, base_rows, key=lambda r: r["city"], value_key="gmv"
        )
        preview = sorted(city_contrib, key=lambda c: abs(c["change"]), reverse=True)[:4]
        preview = [
            {
                "name": c["dim"],
                "current": c["current"],
                "baseline": c["baseline"],
                "change": c["change"],
                "contribution_ratio": c["contribution_ratio"],
            }
            for c in preview
        ]

        total_change = cur["gmv"] - base["gmv"]
        direction = "增长" if total_change >= 0 else "下滑"
        driver = preview[0] if preview else None
        insight = (
            f"最近 {current_days} 天 GMV {direction} ¥{abs(total_change):,.0f}"
            f"（{_signed_pct(_ratio(total_change, base['gmv']))}）。"
        )
        if driver:
            insight += (
                f"{'主要拉动' if driver['change'] >= 0 else '主要拖累'}来自"
                f"{driver['name']}（{_signed_money(driver['change'])}）。"
            )

        return {
            "type": "overview",
            "data_range": {
                "start": dates[0],
                "end": dates[-1],
                "days": len(dates),
                "freshness": dates[-1],
            },
            "current_period": {"start": cur_start, "end": cur_end, "days": current_days},
            "baseline_period": {"start": base_start, "end": base_end, "days": baseline_days},
            "kpis": kpis,
            "trend": trend,
            "top_city": top_city,
            "top_category": top_category,
            "anomaly_preview": preview,
            "insight": insight,
            "data_quality": _data_quality(len(rows), dates[0], dates[-1]),
        }

    # ---- 转化漏斗 ----

    def funnel(self, days: int = 7, dimension: str | None = "city") -> dict[str, Any]:
        """曝光 → 点击 → 下单转化漏斗，并定位转化损耗最大的环节。"""
        if dimension not in (None, "city", "category"):
            raise ValueError("dimension 只能是 city / category / 空")
        if isinstance(days, bool) or not isinstance(days, int) or not 1 <= days <= 90:
            raise ValueError("days 必须是 1..90 的整数")

        rows = _analysis_query(
            "SELECT date, city, category, impressions, clicks, orders FROM daily_metrics",
            label="转化漏斗",
        )
        if not rows:
            return {"type": "funnel", "stages": [], "answer": "暂无漏斗数据。"}

        dates = sorted({r["date"] for r in rows})
        window = set(dates[-max(1, days):])
        rows = [r for r in rows if r["date"] in window]
        totals = {
            "impressions": sum(r["impressions"] for r in rows),
            "clicks": sum(r["clicks"] for r in rows),
            "orders": sum(r["orders"] for r in rows),
        }

        stages = _funnel_stages(totals)
        bottleneck = max(stages[1:], key=lambda s: 1 - s["rate_from_prev"])

        by_dimension: list[dict[str, Any]] = []
        if dimension:
            groups: dict[str, dict[str, int]] = defaultdict(
                lambda: {"impressions": 0, "clicks": 0, "orders": 0}
            )
            for r in rows:
                g = groups[r[dimension]]
                for k in totals:
                    g[k] += r[k]
            for name, g in groups.items():
                by_dimension.append(
                    {
                        "name": name,
                        **g,
                        "ctr": _ratio(g["clicks"], g["impressions"]),
                        "order_cvr": _ratio(g["orders"], g["clicks"]),
                        "order_rate": _ratio(g["orders"], g["impressions"]),
                    }
                )
            by_dimension.sort(key=lambda x: x["orders"], reverse=True)

        return {
            "type": "funnel",
            "window": {"start": min(window), "end": max(window), "days": len(window)},
            "stages": stages,
            "bottleneck": {
                "key": bottleneck["key"],
                "label": bottleneck["label"],
                "rate_from_prev": bottleneck["rate_from_prev"],
                "drop_from_prev": 1 - bottleneck["rate_from_prev"],
                "hint": f"{bottleneck['label']}环节转化率最低，是当前漏斗的主要损耗点。",
            },
            "by_dimension": by_dimension,
            "dimension": dimension,
            "answer": (
                f"最近 {len(window)} 天曝光 {totals['impressions']:,} → 点击 "
                f"{totals['clicks']:,}（CTR {_ratio(totals['clicks'], totals['impressions']) * 100:.1f}%）→ "
                f"下单 {totals['orders']:,}（点击转化 {_ratio(totals['orders'], totals['clicks']) * 100:.1f}%）。"
                f"主要损耗在「{bottleneck['label']}」环节。"
            ),
        }

    # ---- 留存 / 复购 ----

    def retention(self, days: int = 7) -> dict[str, Any]:
        """用户复购与简化留存：按首单日期分 cohort，看 D0-D6 回访率。

        数据来自 user_orders 明细。演示数据每位用户固定 10 单，因此复购率
        天然偏高——这在报告里必须明确标注，不能包装成真实业务留存。
        """
        if isinstance(days, bool) or not isinstance(days, int) or not 1 <= days <= 90:
            raise ValueError("days 必须是 1..90 的整数")
        # 明细分析需要全量用户订单，显式放宽行数上限（默认 200 行是给 LLM 查询的保护）
        rows = _analysis_query(
            "SELECT user_id, order_date, gmv FROM user_orders",
            label="留存/复购",
        )
        if not rows:
            return {"type": "retention", "cohorts": [], "answer": "暂无用户订单数据。"}

        max_date = max(date.fromisoformat(r["order_date"]) for r in rows)
        min_date = min(date.fromisoformat(r["order_date"]) for r in rows)
        user_dates: dict[str, set[date]] = defaultdict(set)
        user_gmv: dict[str, float] = defaultdict(float)
        user_orders: dict[str, int] = defaultdict(int)
        for r in rows:
            d = date.fromisoformat(r["order_date"])
            user_dates[r["user_id"]].add(d)
            user_gmv[r["user_id"]] += r["gmv"]
            user_orders[r["user_id"]] += 1

        first_date = {uid: min(ds) for uid, ds in user_dates.items()}
        cohorts_map: dict[date, list[str]] = defaultdict(list)
        for uid, first in first_date.items():
            cohorts_map[first].append(uid)

        span = min(days - 1, (max_date - min_date).days)
        cohorts: list[dict[str, Any]] = []
        for first in sorted(cohorts_map):
            members = cohorts_map[first]
            curve: list[float | None] = []
            for n in range(days):
                target = first + timedelta(days=n)
                if target > max_date or n > span:
                    curve.append(None)
                else:
                    retained = sum(1 for uid in members if target in user_dates[uid])
                    curve.append(round(retained / len(members), 4) if members else None)
            cohorts.append(
                {
                    "cohort": first.isoformat(),
                    "size": len(members),
                    "retention": curve,
                }
            )

        overall: list[dict[str, Any]] = []
        for n in range(days):
            eligible = [c for c in cohorts if c["retention"][n] is not None]
            if not eligible:
                overall.append({"day": n, "rate": None, "base_users": 0})
                continue
            base_users = sum(c["size"] for c in eligible)
            retained = sum(c["retention"][n] * c["size"] for c in eligible)
            overall.append(
                {
                    "day": n,
                    "rate": round(retained / base_users, 4) if base_users else None,
                    "base_users": base_users,
                }
            )

        total_users = len(user_dates)
        repeat_users = sum(1 for n in user_orders.values() if n >= 2)
        buckets = [
            ("1 单", lambda n: n == 1),
            ("2-3 单", lambda n: 2 <= n <= 3),
            ("4-6 单", lambda n: 4 <= n <= 6),
            ("7 单及以上", lambda n: n >= 7),
        ]
        distribution = []
        for label, pred in buckets:
            users = sum(1 for n in user_orders.values() if pred(n))
            distribution.append(
                {
                    "bucket": label,
                    "users": users,
                    "share": round(users / total_users, 4) if total_users else 0.0,
                }
            )

        # 订单数在演示数据里被固定为 10 单，单看频次分布没有区分度；
        # 再用「有下单的不同日期数」给一个更有信息量的活跃天数分布。
        day_counts = {uid: len(ds) for uid, ds in user_dates.items()}
        activity_buckets = [
            ("1-2 天", lambda n: 1 <= n <= 2),
            ("3-4 天", lambda n: 3 <= n <= 4),
            ("5 天", lambda n: n == 5),
            ("6-7 天", lambda n: n >= 6),
        ]
        activity_distribution = []
        for label, pred in activity_buckets:
            users = sum(1 for n in day_counts.values() if pred(n))
            activity_distribution.append(
                {
                    "bucket": label,
                    "users": users,
                    "share": round(users / total_users, 4) if total_users else 0.0,
                }
            )

        d1 = next((x["rate"] for x in overall if x["day"] == 1), None)
        repurchase_rate = repeat_users / total_users if total_users else 0.0
        avg_orders = sum(user_orders.values()) / total_users if total_users else 0.0
        avg_gmv = sum(user_gmv.values()) / total_users if total_users else 0.0

        return {
            "type": "retention",
            "window": {
                "start": min_date.isoformat(),
                "end": max_date.isoformat(),
                "days": (max_date - min_date).days + 1,
            },
            "total_users": total_users,
            "repurchase_rate": round(repurchase_rate, 4),
            "repeat_users": repeat_users,
            "avg_orders_per_user": round(avg_orders, 2),
            "avg_gmv_per_user": round(avg_gmv, 2),
            "d1_retention": d1,
            "overall": overall,
            "cohorts": cohorts,
            "distribution": distribution,
            "activity_distribution": activity_distribution,
            "caveats": "演示数据每位用户固定 10 单，复购率天然偏高；真实业务需按自然周/月口径重算。",
            "answer": (
                f"{total_users} 个下单用户中，{repeat_users} 人产生复购，复购率 "
                f"{repurchase_rate * 100:.1f}%；D1 回访率 "
                f"{(d1 * 100 if d1 is not None else 0):.1f}%，人均 {avg_orders:.1f} 单、"
                f"¥{avg_gmv:,.0f}。"
            ),
        }

    # ---- 多维度对比 ----

    def dimension_analysis(
        self,
        metric: str = "gmv",
        dimension: str = "city",
        current_days: int = 3,
        baseline_days: int = 3,
    ) -> dict[str, Any]:
        """按城市/品类拆分指标，同时给出当前值、对比期、变化与贡献占比。"""
        if metric not in METRICS:
            raise ValueError(f"不支持的指标 {metric}，可选：{', '.join(METRICS)}")
        if dimension not in ("city", "category"):
            raise ValueError("dimension 只能是 city 或 category")
        current_days, baseline_days = _validate_window(current_days, baseline_days)

        rows = _analysis_query(
            f"SELECT date, city, category, {metric} AS v FROM daily_metrics",
            label="多维度对比",
        )
        if not rows:
            return {"type": "dimension_analysis", "rows": [], "answer": "暂无数据。"}

        dates = sorted({r["date"] for r in rows})
        _, _, cur_dates = _window(dates, dates[-1], current_days, 0)
        _, _, base_dates = _window(dates, dates[-1], baseline_days, current_days)
        cur_rows = [r for r in rows if r["date"] in cur_dates]
        base_rows = [r for r in rows if r["date"] in base_dates]
        total_change = sum(r["v"] for r in cur_rows) - sum(r["v"] for r in base_rows)
        total_current = sum(r["v"] for r in cur_rows)

        grouped: dict[str, dict[str, float]] = defaultdict(lambda: {"current": 0.0, "baseline": 0.0})
        for r in cur_rows:
            grouped[r[dimension]]["current"] += r["v"]
        for r in base_rows:
            grouped[r[dimension]]["baseline"] += r["v"]

        out = []
        for name, g in grouped.items():
            change = g["current"] - g["baseline"]
            out.append(
                {
                    "name": name,
                    "current": g["current"],
                    "baseline": g["baseline"],
                    "change": change,
                    "share": _ratio(g["current"], total_current),
                    "contribution_ratio": _ratio(change, total_change),
                    "change_relative": _ratio(change, g["baseline"]),
                }
            )
        out.sort(key=lambda x: x["current"], reverse=True)
        for i, item in enumerate(out, start=1):
            item["rank"] = i

        top = out[0] if out else None
        return {
            "type": "dimension_analysis",
            "metric": metric,
            "metric_label": METRICS[metric],
            "dimension": dimension,
            "current_period": {"start": min(cur_dates), "end": max(cur_dates), "days": current_days},
            "baseline_period": {"start": min(base_dates), "end": max(base_dates), "days": baseline_days},
            "total_current": total_current,
            "total_change": total_change,
            "rows": out,
            "answer": (
                f"{METRICS[metric]} 当前周期合计 "
                f"{('¥' + format(total_current, ',.0f')) if metric == 'gmv' else format(total_current, ',.0f')}，"
                f"变化 {(_signed_money(total_change)) if metric == 'gmv' else f'{total_change:+,.0f}'}。"
                + (f"占比最高的是「{top['name']}」（{top['share'] * 100:.1f}%）。" if top else "")
            ),
        }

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
        current_days, baseline_days = _validate_window(current_days, baseline_days)

        rows = _analysis_query(
            f"SELECT date, city, category, {metric} AS v FROM daily_metrics",
            label="异动诊断",
        )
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
        rows = _analysis_query(
            "SELECT user_id, SUM(gmv) AS gmv FROM user_orders GROUP BY user_id ORDER BY gmv DESC",
            label="用户分层",
        )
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
        rows = _analysis_query(
            "SELECT s.shop_name, s.city, s.category, SUM(o.gmv) AS gmv "
            "FROM user_orders o JOIN shops s ON o.shop_id = s.shop_id "
            "GROUP BY s.shop_id ORDER BY gmv DESC",
            label="商家分层",
        )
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
        """A/B 实验分析：主指标 + 显著性 + 置信区间 + 护栏 + 分流检查 + 决策建议。

        样本基数必须来自**完整随机分流用户**（experiment_assignments），
        再用 LEFT JOIN 关联成功支付订单：未下单用户 GMV / 订单数为 0。
        只统计「有订单的用户」会把未转化用户从分母里删掉，制造选择偏差，
        本实现明确避免这一点。

        主指标是全部随机分流用户的人均 GMV；护栏指标是人均订单数与客单价。
        只有「主指标显著提升 + 护栏通过 + 分流正常」才建议全量。
        """
        rows, assignment_source = _experiment_assignment_rows()
        if not rows:
            return {
                "type": "ab_experiment",
                "status": "insufficient_data",
                "assignment_source": assignment_source,
                "answer": (
                    "缺少完整的实验随机分流数据（experiment_assignments），"
                    "无法进行无偏的 A/B 分析。"
                ),
            }
        variants = {r["grp"] for r in rows}
        unsupported_variants = variants - {"control", "treatment"}
        if unsupported_variants:
            # 多 variant 实验不能用两组的 50/50 SRM 口径分析；拒绝静默丢弃样本。
            return {
                "type": "ab_experiment",
                "status": "unsupported",
                "assignment_source": assignment_source,
                "answer": (
                    f"实验包含未支持的 variant：{', '.join(sorted(unsupported_variants))}。"
                    "当前分析仅支持 control/treatment 两组，请扩展实验配置后再分析。"
                ),
            }
        groups: dict[str, list[dict[str, Any]]] = {"control": [], "treatment": []}
        for r in rows:
            if r["grp"] in groups:
                groups[r["grp"]].append(r)
        if not groups["control"] or not groups["treatment"]:
            return {
                "type": "ab_experiment",
                "status": "insufficient_data",
                "assignment_source": assignment_source,
                "answer": "缺少实验对照组或实验组数据。",
            }

        # 分流单元必须是用户且互斥；同一用户同时出现在多个组时，
        # 组间样本不再独立，不能给出实验结论。
        user_variants: dict[str, set[str]] = {}
        for row in rows:
            user_variants.setdefault(str(row["user_id"]), set()).add(str(row["grp"]))
        duplicated_users = {
            uid: variants for uid, variants in user_variants.items() if len(variants) > 1
        }
        if duplicated_users:
            sample = ", ".join(sorted(duplicated_users)[:5])
            return {
                "type": "ab_experiment",
                "status": "unsupported",
                "assignment_source": assignment_source,
                "answer": (
                    f"检测到 {len(duplicated_users)} 个用户同时出现在多个实验组"
                    f"（例如 {sample}），分流不互斥，无法进行无偏的 A/B 分析。"
                ),
            }

        control = _group_stats(groups["control"])
        treatment = _group_stats(groups["treatment"])
        n1, n2 = control["n"], treatment["n"]
        no_order_users = sum(1 for r in groups["control"] + groups["treatment"] if not r["orders"])
        config = _experiment_config()

        # 统一从配置读取 alpha 和置信水平（4.2），不再硬编码 0.05/1.96/0.84。
        alpha = config["alpha"]
        confidence_level = 1 - alpha
        z_crit = _norm_ppf(1 - alpha / 2)
        z_power = _norm_ppf(0.8)

        # 主指标：人均 GMV（分母 = 全部随机分流用户，含未下单用户）
        se = math.sqrt(control["std_gmv"] ** 2 / n1 + treatment["std_gmv"] ** 2 / n2)
        diff = treatment["avg_gmv"] - control["avg_gmv"]

        # 样本充分性：两组都至少 30 人，且组内方差非零。
        # 小样本或退化样本不直接给 ship 结论（4.5 / 4.6）。
        sample_adequate = n1 >= 30 and n2 >= 30
        degenerate = se == 0 and diff != 0

        control_values = [float(r["gmv"]) for r in groups["control"]]
        treatment_values = [float(r["gmv"]) for r in groups["treatment"]]

        if se == 0:
            # 退化处理（4.5）：组内无方差。
            z = 0.0 if diff == 0 else float("inf")
            p = 1.0 if diff == 0 else 0.0
            significant = p < alpha and not degenerate
            ci_low = ci_high = diff
            method = "退化样本（组内方差为 0），不使用常规显著性结论"
        elif len(control_values) >= 2 and len(treatment_values) >= 2:
            # 复用项目现有 Welch t 检验（4.3），不再手写正态近似。
            comparison = compare_means(
                control_values,
                treatment_values,
                alpha=alpha,
                metric="avg_gmv",
                confidence_level=confidence_level,
            )
            p = comparison.p_value
            significant = comparison.significant
            ci_low = comparison.ci_low
            ci_high = comparison.ci_high
            method = comparison.method
            z = diff / se if se else 0.0
        else:
            return {
                "type": "ab_experiment",
                "status": "insufficient_data",
                "assignment_source": assignment_source,
                "answer": "每组有效样本少于 2 人，无法进行统计检验。",
            }

        # 基线为 0 时相对变化不可计算（4.4），返回 None 而非 0
        if control["avg_gmv"] != 0:
            lift_rel = diff / control["avg_gmv"]
            ci_low_rel = ci_low / control["avg_gmv"] if ci_low is not None else None
            ci_high_rel = ci_high / control["avg_gmv"] if ci_high is not None else None
            mde_rel = (z_crit + z_power) * se / control["avg_gmv"]
        else:
            lift_rel = None
            ci_low_rel = None
            ci_high_rel = None
            mde_rel = None

        # 护栏指标：人均订单数、客单价（仅对下单用户的用户级 AOV）
        guardrails = [
            _guardrail(
                "orders_per_user", "人均订单数",
                control["avg_orders"], treatment["avg_orders"],
                control["std_orders"], treatment["std_orders"], n1, n2,
                alpha=alpha,
            ),
            _guardrail(
                "aov", "客单价",
                control["avg_aov"], treatment["avg_aov"],
                control["std_aov"], treatment["std_aov"],
                control["aov_n"], treatment["aov_n"],
                alpha=alpha,
            ),
        ]
        srm = _srm(n1, n2, expected_ratio=config.get("expected_ratio"))
        decision = _experiment_decision(
            significant,
            lift_rel,
            guardrails,
            srm,
            alpha,
            sample_adequate=sample_adequate,
            degenerate=degenerate,
        )

        return {
            "type": "ab_experiment",
            "assignment_source": assignment_source,
            "experiment": {
                "id": config["experiment_id"],
                "name": config["name"],
                "hypothesis": config["hypothesis"],
                "primary_metric": "人均 GMV（全部随机分流用户）",
                "guardrail_metrics": ["人均订单数", "客单价"],
                "design": "用户级 50/50 随机分流（含未下单用户）",
                "start": config["start_date"],
                "end": config["end_date"],
                "owner": config["owner"],
                "status": config["status_label"],
                "alpha": config["alpha"],
            },
            "metric": "人均 GMV",
            "sample": {
                "total_users": n1 + n2,
                "control_users": n1,
                "treatment_users": n2,
                "total_orders": control["total_orders"] + treatment["total_orders"],
                "no_order_users": no_order_users,
                "assignment_source": assignment_source,
            },
            "control": {
                "user_count": n1,
                "avg_gmv": control["avg_gmv"],
                "std": control["std_gmv"],
                "total_gmv": control["total_gmv"],
                "avg_orders": control["avg_orders"],
                "avg_aov": control["avg_aov"],
            },
            "treatment": {
                "user_count": n2,
                "avg_gmv": treatment["avg_gmv"],
                "std": treatment["std_gmv"],
                "total_gmv": treatment["total_gmv"],
                "avg_orders": treatment["avg_orders"],
                "avg_aov": treatment["avg_aov"],
            },
            "lift": {"absolute": diff, "relative": lift_rel},
            "confidence_interval": {
                "level": confidence_level,
                "low": ci_low,
                "high": ci_high,
                "low_relative": ci_low_rel,
                "high_relative": ci_high_rel,
                "excludes_zero": ci_low > 0 or ci_high < 0,
            },
            "statistical_test": {
                "method": method,
                "z": z,
                "p_value": p,
                "significant": significant,
                "alpha": alpha,
                "sample_adequate": sample_adequate,
                "degenerate": degenerate,
            },
            "power": {
                "alpha": alpha,
                "power": 0.8,
                "mde_relative": mde_rel,
                "note": (
                    f"按当前样本量与方差，80% 把握能检测到约 "
                    f"{mde_rel * 100:.1f}% 的相对变化。"
                    if mde_rel is not None
                    else "基线为 0，MDE 相对值不可计算。"
                ),
            },
            "srm": srm,
            "guardrails": guardrails,
            "decision": decision,
            "caveats": (
                "样本为合成演示数据；分流以 experiment_assignments 为准，"
                "未下单用户计入分母。真实实验还需检查曝光口径、埋点漏报与多重比较。"
            ),
            "answer": _experiment_answer(
                control["avg_gmv"], treatment["avg_gmv"], lift_rel, p,
                significant, decision, srm, no_order_users, alpha,
            ),
        }


_EXPERIMENT_ID = "exp_checkout_uplift_2026_09"


def _experiment_assignment_rows() -> tuple[list[dict[str, Any]], str]:
    """按完整随机分流样本取实验数据。

    关键口径（4.6）：
    - 以 experiment_assignments 为左表，LEFT JOIN 订单，未下单用户保留一行；
    - 订单必须落在实验窗口 [start_date, end_date] 内；
    - 只统计 pay_status='success' 且 order_status != 'cancelled' 的订单；
    - GMV 扣除 refund_amount，净额不低于 0。
    """
    config = _experiment_config()
    sql = (
        "SELECT a.variant AS grp, a.user_id AS user_id, "
        "COALESCE(SUM(CASE WHEN o.pay_status = 'success' AND o.order_status != 'cancelled' "
        "THEN MAX(o.total_amount - COALESCE(o.refund_amount, 0), 0) ELSE 0 END), 0) AS gmv, "
        "COALESCE(SUM(CASE WHEN o.pay_status = 'success' AND o.order_status != 'cancelled' "
        "THEN 1 ELSE 0 END), 0) AS orders "
        "FROM experiment_assignments a "
        "LEFT JOIN orders o ON o.user_id = a.user_id "
        "AND o.order_date >= ? AND o.order_date <= ? "
        "WHERE a.experiment_id = ? "
        "GROUP BY a.variant, a.user_id"
    )
    try:
        return (
            _analysis_query(
                sql,
                (config["start_date"], config["end_date"], _EXPERIMENT_ID),
                label="A/B 实验",
            ),
            "experiment_assignments",
        )
    except sqlite3.OperationalError:
        # 没有随机分流表时不能伪造用户级样本；明确标记数据不足。
        return [], "unavailable"


def _experiment_config() -> dict[str, Any]:
    """从 experiments 表读实验配置；表缺失时使用明确的演示默认值。"""
    default = {
        "experiment_id": _EXPERIMENT_ID,
        "name": "结算页改版实验",
        "hypothesis": "简化结算路径可降低下单摩擦，从而提升人均 GMV。",
        "start_date": "2026-09-08",
        "end_date": "2026-09-14",
        "owner": "增长实验组",
        "alpha": 0.05,
        "status_label": "已完成",
        "expected_ratio": {"control": 0.5, "treatment": 0.5},
    }
    try:
        rows = _analysis_query(
            "SELECT * FROM experiments WHERE experiment_id = ?",
            (_EXPERIMENT_ID,),
            label="实验配置",
        )
    except sqlite3.Error:
        return default
    if not rows:
        return default
    row = rows[0]
    status_map = {
        "completed": "已完成",
        "running": "进行中",
        "draft": "草稿",
        "stopped": "已停止",
    }
    expected_ratio = dict(default["expected_ratio"])
    try:
        variants = json.loads(row.get("variants_json") or "[]")
        weights = {
            str(v.get("name")): float(v.get("weight") or 0.0)
            for v in variants
            if isinstance(v, dict) and v.get("name")
        }
        total_weight = sum(weights.values())
        if (
            total_weight > 0
            and "control" in weights
            and "treatment" in weights
        ):
            expected_ratio = {
                "control": weights["control"] / total_weight,
                "treatment": weights["treatment"] / total_weight,
            }
    except (TypeError, ValueError, json.JSONDecodeError):
        pass
    return {
        "experiment_id": row.get("experiment_id") or _EXPERIMENT_ID,
        "name": row.get("name") or default["name"],
        "hypothesis": row.get("hypothesis") or default["hypothesis"],
        "start_date": row.get("start_date") or default["start_date"],
        "end_date": row.get("end_date") or default["end_date"],
        "owner": row.get("owner") or default["owner"],
        "alpha": float(row.get("alpha") or 0.05),
        "status_label": status_map.get(row.get("status") or "", row.get("status") or "未知"),
        "expected_ratio": expected_ratio,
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


def _norm_ppf(p: float) -> float:
    """标准正态分布分位数函数（反 CDF），用有理近似实现。

    用于从 alpha 推导临界值，而不是硬编码 1.96。
    精度 < 1e-4，足够统计应用。
    """
    if p <= 0:
        return -float("inf")
    if p >= 1:
        return float("inf")
    # Acklam 算法有理近似
    a = (-39.6968302866538, 220.946098424521, -275.928510446969, 138.357751867269, -30.6647980661472, 2.50662827745924)
    b = (-54.4760987982241, 161.585836858041, -155.698979859887, 66.8013118877197, -13.2806815528857)
    c = (-7.78489400243029e-3, -0.322396458041136, -2.40075827716184, -2.54973253934734, 4.37466414146497, 2.93816398269878)
    d = (7.78469570904146e-3, 0.32246712907004, 2.445134137143, 3.754408661928)
    p_low = 0.02425
    p_high = 1 - p_low
    if p < p_low:
        q = math.sqrt(-2 * math.log(p))
        x = (((((c[0]*q + c[1])*q + c[2])*q + c[3])*q + c[4])*q + c[5]) / ((((d[0]*q + d[1])*q + d[2])*q + d[3])*q + 1)
    elif p <= p_high:
        q = p - 0.5
        r = q * q
        x = (((((a[0]*r + a[1])*r + a[2])*r + a[3])*r + a[4])*r + a[5]) * q / (((((b[0]*r + b[1])*r + b[2])*r + b[3])*r + b[4])*r + 1)
    else:
        q = math.sqrt(-2 * math.log(1 - p))
        x = -(((((c[0]*q + c[1])*q + c[2])*q + c[3])*q + c[4])*q + c[5]) / ((((d[0]*q + d[1])*q + d[2])*q + d[3])*q + 1)
    return x


def _validate_window(current_days: int, baseline_days: int) -> tuple[int, int]:
    """校验分析窗口参数：必须是正整数，且单边不超过 90 天。"""
    for name, value in (("current_days", current_days), ("baseline_days", baseline_days)):
        if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= 90:
            raise ValueError(f"{name} 必须是 1..90 的整数")
    return current_days, baseline_days


def _window(
    dates: list[str], max_date: str, days: int, offset: int
) -> tuple[str, str, set[str]]:
    """从 max_date 往前数 offset 天开始，取 days 天的窗口。返回 (start, end, 日期集合)。

    数据不足时明确报错，避免用越界索引得到重叠窗口却当成两个独立周期。
    """
    idx = len(dates) - 1 - offset
    if idx < 0:
        raise ValueError(
            f"数据只有 {len(dates)} 天，无法提供 offset={offset} 的对比窗口"
        )
    end = dates[idx]
    start = dates[max(0, idx - days + 1)]
    window = set(dates[max(0, idx - days + 1) : idx + 1])
    return start, end, window


def _contributions(
    cur_rows: list[dict[str, Any]],
    base_rows: list[dict[str, Any]],
    key: Any,
    value_key: str = "v",
) -> list[dict[str, Any]]:
    """按 key（city / category / (city,category)）分组，算两个周期贡献额与贡献占比。"""
    cur_map: dict[Any, float] = {}
    base_map: dict[Any, float] = {}
    for r in cur_rows:
        cur_map[key(r)] = cur_map.get(key(r), 0.0) + r[value_key]
    for r in base_rows:
        base_map[key(r)] = base_map.get(key(r), 0.0) + r[value_key]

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


# ---- 工作台总览 / 漏斗 / 实验的辅助函数 ----


def _sum_metrics(rows: list[dict[str, Any]]) -> dict[str, float]:
    """把每日行汇总成核心指标合计。"""
    return {
        "impressions": float(sum(r.get("impressions", 0) for r in rows)),
        "clicks": float(sum(r.get("clicks", 0) for r in rows)),
        "orders": float(sum(r.get("orders", 0) for r in rows)),
        "gmv": float(sum(r.get("gmv", 0) for r in rows)),
    }


def _ratio(numerator: float, denominator: float) -> float:
    return numerator / denominator if denominator else 0.0


def _data_quality(row_count: int, start: str | None, end: str | None) -> dict[str, Any]:
    """数据可信度信息：最后更新时间、覆盖范围与状态。

    V1.0 是单机演示，没有真实调度。这里按业务的 T+1 口径定义「应更新时间」：
    数据覆盖到 end，则 T+1 06:00 应完成刷新。状态只看「当前时间距应更新时间」，
    不因为写报告 / 埋点而改变，也不伪造实时数据。
    """
    coverage = f"{start} ~ {end}" if start and end else "—"
    if row_count <= 0:
        return {
            "source": "合成演示数据",
            "row_count": row_count,
            "last_updated": None,
            "status": "error",
            "status_label": "异常",
            "coverage": coverage,
            "refresh_cadence": "T+1（演示数据为静态快照）",
            "note": "数据表为空，请检查数据初始化。",
        }
    if not start or not end:
        return {
            "source": "合成演示数据",
            "row_count": row_count,
            "last_updated": None,
            "status": "error",
            "status_label": "异常",
            "coverage": coverage,
            "refresh_cadence": "T+1（演示数据为静态快照）",
            "note": "无法确认数据覆盖范围。",
        }

    try:
        refresh_at = datetime.combine(
            date.fromisoformat(end) + timedelta(days=1), dt_time(6, 0)
        )
    except ValueError:
        return {
            "source": "合成演示数据",
            "row_count": row_count,
            "last_updated": None,
            "status": "error",
            "status_label": "异常",
            "coverage": coverage,
            "refresh_cadence": "T+1（演示数据为静态快照）",
            "note": "数据日期格式异常，无法判断是否最新。",
        }

    last_updated = refresh_at.isoformat(timespec="seconds")
    age_hours = (datetime.now() - refresh_at).total_seconds() / 3600
    if age_hours > 48:
        status, label = "delayed", "延迟"
    else:
        status, label = "normal", "正常"

    return {
        "source": "合成演示数据",
        "row_count": row_count,
        "last_updated": last_updated,
        "status": status,
        "status_label": label,
        "coverage": coverage,
        "refresh_cadence": "T+1（演示数据为静态快照）",
        "note": (
            f"数据覆盖 {start} ~ {end}，按 T+1 预计刷新时间 {last_updated.replace('T', ' ')}；"
            "当前为静态演示数据，不会自动更新。"
        ),
    }


def _safe_stdev(values: list[float]) -> float:
    return stdev(values) if len(values) > 1 else 0.0


def _kpi(
    key: str,
    label: str,
    value: float,
    baseline: float,
    fmt: str,
    trend: list[dict[str, Any]],
    trend_key: str,
    rate: bool = False,
) -> dict[str, Any]:
    """构造一个 KPI 卡片：当前值 + 对比期 + 变化 + 迷你趋势。"""
    delta = value - baseline
    return {
        "key": key,
        "label": label,
        "value": round(value, 4),
        "baseline": round(baseline, 4),
        "delta": round(delta, 4),
        "delta_relative": round(delta / baseline, 4) if baseline else 0.0,
        "delta_type": "pp" if rate else "relative",
        "format": fmt,
        "good_direction": "up",
        "trend": [{"date": t["date"], "value": round(t.get(trend_key, 0.0), 4)} for t in trend],
    }


def _top_dimension(rows: list[dict[str, Any]], key: str) -> dict[str, Any] | None:
    if not rows:
        return None
    grouped: dict[str, dict[str, float]] = defaultdict(lambda: {"gmv": 0.0, "orders": 0.0})
    for r in rows:
        grouped[r[key]]["gmv"] += r["gmv"]
        grouped[r[key]]["orders"] += r["orders"]
    name, g = max(grouped.items(), key=lambda kv: kv[1]["gmv"])
    total_gmv = sum(v["gmv"] for v in grouped.values())
    return {
        "name": name,
        "gmv": round(g["gmv"], 2),
        "orders": int(g["orders"]),
        "share": round(_ratio(g["gmv"], total_gmv), 4),
    }


def _signed_pct(value: float) -> str:
    return f"{value * 100:+.1f}%"


def _signed_money(value: float) -> str:
    sign = "+" if value >= 0 else "-"
    return f"{sign}¥{abs(value):,.0f}"


def _funnel_stages(totals: dict[str, int]) -> list[dict[str, Any]]:
    specs = (("impressions", "曝光"), ("clicks", "点击"), ("orders", "下单"))
    top = totals["impressions"]
    prev: int | None = None
    stages: list[dict[str, Any]] = []
    for key, label in specs:
        value = totals[key]
        rate_prev = 1.0 if prev is None else _ratio(value, prev)
        stages.append(
            {
                "key": key,
                "label": label,
                "value": value,
                "rate_from_prev": round(rate_prev, 4),
                "rate_from_top": round(_ratio(value, top), 4),
                "drop_from_prev": round(1 - rate_prev, 4) if prev is not None else 0.0,
            }
        )
        prev = value
    return stages


def _group_stats(items: list[dict[str, Any]]) -> dict[str, float]:
    """实验分组统计：用户数、人均 GMV、订单数、客单价。"""
    n = len(items)
    gmvs = [float(x["gmv"]) for x in items]
    orders = [float(x["orders"]) for x in items]
    aovs = [g / o for g, o in zip(gmvs, orders) if o]
    return {
        "n": n,
        "avg_gmv": mean(gmvs) if gmvs else 0.0,
        "std_gmv": _safe_stdev(gmvs),
        "total_gmv": sum(gmvs),
        "total_orders": int(sum(orders)),
        "avg_orders": mean(orders) if orders else 0.0,
        "std_orders": _safe_stdev(orders),
        "avg_aov": mean(aovs) if aovs else 0.0,
        "std_aov": _safe_stdev(aovs),
        # 客单价只在「有下单」的用户上有定义，检验样本量必须用 aov_n，
        # 不能用包含未下单用户的 n，否则标准误会被严重低估。
        "aov_n": len(aovs),
    }


def _guardrail(
    key: str,
    label: str,
    control: float,
    treatment: float,
    control_std: float,
    treatment_std: float,
    n1: int,
    n2: int,
    alpha: float = 0.05,
) -> dict[str, Any]:
    """护栏指标：组间差异 + 显著性 + 是否出现负向回退。"""
    diff = treatment - control
    relative = diff / control if control else None
    n1 = max(1, int(n1))
    n2 = max(1, int(n2))
    se = math.sqrt(control_std ** 2 / n1 + treatment_std ** 2 / n2)
    z = diff / se if se else 0.0
    p = 2 * (1 - _norm_cdf(abs(z)))
    if relative is None:
        status, passed, level = "无法判断（基线为 0）", False, "warning"
    elif relative < -0.05 and p < alpha:
        status, passed, level = "未通过", False, "critical"
    elif relative < 0 and p < alpha:
        status, passed, level = "预警", True, "warning"
    else:
        status, passed, level = "通过", True, "good"
    return {
        "key": key,
        "label": label,
        "control": round(control, 4),
        "treatment": round(treatment, 4),
        "diff": round(diff, 4),
        "relative": round(relative, 4) if relative is not None else None,
        "p_value": round(p, 4),
        "alpha": alpha,
        "status": status,
        "pass": passed,
        "level": level,
    }


def _srm(
    n1: int, n2: int, expected_ratio: dict[str, float] | None = None
) -> dict[str, Any]:
    """样本比例失衡检查（SRM）：按实验配置的分流比例做卡方拟合优度，df=1。"""
    total = n1 + n2
    if total == 0:
        return {"pass": False, "p_value": 0.0, "note": "无样本"}
    ratio = dict(expected_ratio or {"control": 0.5, "treatment": 0.5})
    ratio_total = ratio.get("control", 0.5) + ratio.get("treatment", 0.5)
    if ratio_total <= 0:
        ratio = {"control": 0.5, "treatment": 0.5}
        ratio_total = 1.0
    expected_control = total * ratio.get("control", 0.5) / ratio_total
    expected_treatment = total - expected_control
    chi2 = 0.0
    if expected_control > 0:
        chi2 += (n1 - expected_control) ** 2 / expected_control
    if expected_treatment > 0:
        chi2 += (n2 - expected_treatment) ** 2 / expected_treatment
    p = 2 * (1 - _norm_cdf(math.sqrt(chi2)))
    return {
        "method": "卡方拟合优度检验（df=1）",
        "control": n1,
        "treatment": n2,
        "observed_ratio": round(n1 / total, 4),
        "expected_ratio": round(expected_control / total, 4),
        "chi_square": round(chi2, 4),
        "p_value": round(p, 4),
        "pass": p >= 0.001,
        "note": "p < 0.001 视为分流异常，实验结论不可用。" if p < 0.001 else "分流比例正常。",
    }


def _experiment_decision(
    significant: bool,
    lift_rel: float | None,
    guardrails: list[dict[str, Any]],
    srm: dict[str, Any],
    alpha: float = 0.05,
    *,
    sample_adequate: bool = True,
    degenerate: bool = False,
) -> dict[str, Any]:
    """把统计结果翻译成产品/业务能执行的建议。"""
    failures = [g["label"] for g in guardrails if not g["pass"]]
    if not srm["pass"]:
        return {
            "status": "blocked",
            "label": "不可用：分流异常",
            "summary": "样本比例不符合 50/50 设计，先排查分流与埋点，暂不解读实验结果。",
            "rationale": [f"SRM p 值 {srm['p_value']:.4f} < 0.001"],
            "next_steps": ["检查分流 SDK / 实验配置", "核对曝光与下单埋点是否漏报", "修复后重跑实验"],
        }
    if degenerate:
        return {
            "status": "hold",
            "label": "样本退化，继续观测",
            "summary": "组内方差为 0 但组间均值不同，属于退化样本，不能据此给出上线结论。",
            "rationale": ["组内无方差，常规显著性检验不适用"],
            "next_steps": ["检查数据采集是否存在常量列", "扩大样本后重跑", "人工复核实验设计"],
        }
    if not sample_adequate:
        return {
            "status": "hold",
            "label": "样本不足，继续观测",
            "summary": "每组样本量不足 30 人，统计检验不稳定，不支持全量决策。",
            "rationale": [f"每组至少需要 30 人，当前样本偏小"],
            "next_steps": ["延长实验周期或扩大样本", "复核分流与埋点", "样本充足后重跑分析"],
        }
    if not significant:
        lift_text = f"{lift_rel * 100:+.1f}%" if lift_rel is not None else "不可计算"
        return {
            "status": "hold",
            "label": "继续观测",
            "summary": "主指标差异不显著，当前样本不足以支持全量决策。",
            "rationale": [f"主指标提升 {lift_text}，p ≥ {alpha}"],
            "next_steps": ["延长实验周期或扩大样本", "复核指标口径与异常值", "评估是否值得继续投入"],
        }
    if lift_rel is not None and lift_rel > 0 and not failures:
        return {
            "status": "ship",
            "label": "建议全量",
            "summary": "主指标显著提升，且护栏指标未出现负向回退。",
            "rationale": [
                f"主指标提升 {lift_rel * 100:+.1f}%，p < {alpha}",
                "分流比例正常，护栏指标通过",
            ],
            "next_steps": ["灰度放量并监控护栏", "固化实验结论到指标知识库", "纳入下一轮经营复盘"],
        }
    if lift_rel is not None and lift_rel > 0 and failures:
        return {
            "status": "canary",
            "label": "建议灰度观察",
            "summary": "主指标提升，但存在护栏指标回退，直接全量有业务风险。",
            "rationale": [f"主指标提升 {lift_rel * 100:+.1f}%", f"护栏异常：{'、'.join(failures)}"],
            "next_steps": ["小流量灰度并设置止损线", "定位护栏回退原因", "确认可接受后再放量"],
        }
    lift_text = f"{lift_rel * 100:+.1f}%" if lift_rel is not None else "不可计算"
    return {
        "status": "stop",
        "label": "建议停止",
        "summary": "主指标显著下降，不建议继续推广该方案。",
        "rationale": [f"主指标变化 {lift_text}，p < {alpha}"],
        "next_steps": ["回滚实验方案", "复盘假设与实验设计", "提出下一版优化假设"],
    }


def _experiment_answer(
    control_gmv: float,
    treatment_gmv: float,
    lift_rel: float | None,
    p: float,
    significant: bool,
    decision: dict[str, Any],
    srm: dict[str, Any],
    no_order_users: int = 0,
    alpha: float = 0.05,
) -> str:
    if lift_rel is not None:
        lift_text = f"变化 {lift_rel * 100:+.1f}%。"
    else:
        lift_text = "相对变化不可计算（基线为 0）。"
    base = (
        f"按完整随机分流样本（含 {no_order_users} 位未下单用户）计算，"
        f"实验组人均 GMV ¥{treatment_gmv:,.2f}，对照组 ¥{control_gmv:,.2f}，"
        f"{lift_text}"
    )
    if significant:
        base += f"差异显著（p={p:.4f} < {alpha}）。"
    else:
        base += f"差异不显著（p={p:.4f}），暂不能下结论。"
    if not srm["pass"]:
        base += " 但样本比例异常（SRM p<0.001），结论不可用。"
    base += f"决策建议：{decision['label']}。"
    return base
