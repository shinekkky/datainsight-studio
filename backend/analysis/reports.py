from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from backend.agents.business_ops import BusinessOpsAgent, METRICS
from backend.database.connection import get_connection

"""智能报告：把规则化分析结果组织成一份可读、可复核、可导出的报告。

报告不是让 LLM 自由发挥写小作文，而是把已经算好的指标、异动归因、
漏斗、分层、实验结论按固定结构组装，并逐条附上数据依据。这样：
- 每个结论都能追溯到一个计算/查询
- 报告结构稳定，可做验收与自动化测试
- 导出 Markdown 后可直接进周会材料

报告落库到 reports 表，支持历史查看、复制与下载。
"""

_TABLE = "reports"

REPORT_TYPES: dict[str, str] = {
    "weekly": "经营周报",
    "experiment": "实验复盘",
    "adhoc": "专题分析",
}

REQUIRED_SECTIONS: tuple[str, ...] = (
    "summary",
    "kpis",
    "anomaly",
    "funnel",
    "retention",
    "segments",
    "experiment",
    "recommendations",
    "caveats",
)


def _ensure_table(conn) -> None:
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {_TABLE} (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            title         TEXT NOT NULL,
            report_type   TEXT NOT NULL,
            period_start  TEXT,
            period_end    TEXT,
            summary       TEXT,
            markdown      TEXT NOT NULL,
            sections_json TEXT NOT NULL,
            meta_json     TEXT,
            created_at    TEXT NOT NULL
        )
        """
    )


def generate_report(
    report_type: str = "weekly",
    metric: str = "gmv",
    save: bool = True,
) -> dict[str, Any]:
    """生成一份结构化报告；默认落库并返回完整内容。"""
    if report_type not in REPORT_TYPES:
        raise ValueError(f"不支持的报告类型 {report_type}，可选：{', '.join(REPORT_TYPES)}")
    if metric not in METRICS:
        raise ValueError(f"不支持的指标 {metric}，可选：{', '.join(METRICS)}")

    agent = BusinessOpsAgent()
    overview = agent.overview()
    anomaly = agent.diagnose_anomaly(metric)
    funnel = agent.funnel()
    retention = agent.retention()
    users = agent.segment_users()
    shops = agent.segment_shops()
    experiment = agent.analyze_experiment()

    period = overview["data_range"]
    metric_label = METRICS[metric]
    title = _title(report_type, period, metric_label)
    summary = _summary(report_type, overview, anomaly, funnel, experiment)
    recommendations = _recommendations(anomaly, funnel, users, shops, experiment)

    sections = _build_sections(
        report_type,
        summary,
        overview,
        anomaly,
        funnel,
        retention,
        users,
        shops,
        experiment,
        recommendations,
    )
    markdown = _to_markdown(
        title, report_type, period, metric_label, summary, sections
    )

    result: dict[str, Any] = {
        "title": title,
        "report_type": report_type,
        "report_type_label": REPORT_TYPES[report_type],
        "period": period,
        "metric": metric,
        "metric_label": metric_label,
        "summary": summary,
        "sections": sections,
        "markdown": markdown,
        "meta": {
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "data_source": "合成演示数据（daily_metrics / user_orders / users / shops）",
            "engine": "规则化分析（BusinessOpsAgent），非 LLM 自由生成",
            "disclaimer": "本报告为项目演示与评测材料，所有数值来自合成数据，不代表真实企业业务提升。",
        },
        "status": "complete",
    }
    if save:
        result["id"] = record_report(result)
    return result


def _title(report_type: str, period: dict[str, Any], metric_label: str) -> str:
    if report_type == "experiment":
        return "实验复盘：结算页改版实验"
    if report_type == "adhoc":
        return f"专题分析：{metric_label} 异动归因（{period['start']} ~ {period['end']}）"
    return f"经营周报（{period['start']} ~ {period['end']}）"


def _summary(
    report_type: str,
    overview: dict[str, Any],
    anomaly: dict[str, Any],
    funnel: dict[str, Any],
    experiment: dict[str, Any],
) -> str:
    parts = [overview["insight"]]
    parts.append(anomaly["evidence"])
    parts.append(f"转化漏斗的主要损耗在「{funnel['bottleneck']['label']}」环节。")
    if report_type == "experiment":
        parts = [
            f"实验主指标{experiment['metric']}提升 {experiment['lift']['relative'] * 100:+.1f}%，"
            f"p={experiment['statistical_test']['p_value']:.4f}。",
            experiment["decision"]["summary"],
        ]
    elif report_type == "weekly":
        parts.append(f"实验结论：{experiment['decision']['label']}。")
    return "".join(parts)


def _recommendations(
    anomaly: dict[str, Any],
    funnel: dict[str, Any],
    users: dict[str, Any],
    shops: dict[str, Any],
    experiment: dict[str, Any],
) -> list[dict[str, str]]:
    """规则化行动建议：每条都绑定一个已计算的证据。"""
    recs: list[dict[str, str]] = []

    if anomaly["top_drivers"]:
        driver = anomaly["top_drivers"][0]
        if driver["change"] < 0:
            where = f"{driver.get('city', '')}×{driver.get('category', '')}"
            recs.append(
                {
                    "priority": "P0",
                    "action": f"针对 {where} 做专项复盘，确认下滑来自流量、供给还是价格因素。",
                    "evidence": f"该维度贡献变化 ¥{driver['change']:,.0f}，是本期最大拖累项。",
                }
            )
        else:
            where = f"{driver.get('city', '')}×{driver.get('category', '')}"
            recs.append(
                {
                    "priority": "P1",
                    "action": f"复盘 {where} 的增长动作，判断是否可复制到其他城市/品类。",
                    "evidence": f"该维度贡献变化 +¥{driver['change']:,.0f}，是本期最大增长来源。",
                }
            )

    recs.append(
        {
            "priority": "P1",
            "action": f"优先优化「{funnel['bottleneck']['label']}」环节的转化体验，并做单变量实验验证。",
            "evidence": (
                f"{funnel['bottleneck']['label']}环节转化率 "
                f"{funnel['bottleneck']['rate_from_prev'] * 100:.1f}%，是漏斗最大损耗点。"
            ),
        }
    )

    top_tier = users["segments"][0]
    if top_tier["gmv_share"] >= 0.5:
        recs.append(
            {
                "priority": "P1",
                "action": "建立高价值用户分层运营机制，避免只做粗放拉新。",
                "evidence": (
                    f"{top_tier['tier']}用户（{top_tier['user_count']} 人）贡献 "
                    f"{top_tier['gmv_share'] * 100:.1f}% 的 GMV。"
                ),
            }
        )

    pareto = shops["pareto"]["top_20pct_shop_share"]
    if pareto >= 0.5:
        recs.append(
            {
                "priority": "P2",
                "action": "关注头部商家集中度带来的供给风险，补充中腰部商家扶持策略。",
                "evidence": f"前 20% 商家贡献 {pareto * 100:.1f}% 的 GMV。",
            }
        )

    if experiment["decision"]["status"] == "ship":
        recs.append(
            {
                "priority": "P0",
                "action": "按灰度节奏放量实验方案，并持续监控护栏指标。",
                "evidence": (
                    f"主指标提升 {experiment['lift']['relative'] * 100:+.1f}%，"
                    f"p={experiment['statistical_test']['p_value']:.4f}，护栏通过。"
                ),
            }
        )
    elif experiment["decision"]["status"] in ("hold", "canary", "stop"):
        recs.append(
            {
                "priority": "P1",
                "action": experiment["decision"]["next_steps"][0] + "。",
                "evidence": experiment["decision"]["summary"],
            }
        )

    recs.append(
        {
            "priority": "P2",
            "action": "在真实业务数据上重算复购与留存口径，避免被演示数据的高复购率误导。",
            "evidence": "当前 user_orders 为合成演示数据，每位用户固定 10 单。",
        }
    )
    order = {"P0": 0, "P1": 1, "P2": 2}
    recs.sort(key=lambda r: order.get(r["priority"], 9))
    return recs


def _build_sections(
    report_type: str,
    summary: str,
    overview: dict[str, Any],
    anomaly: dict[str, Any],
    funnel: dict[str, Any],
    retention: dict[str, Any],
    users: dict[str, Any],
    shops: dict[str, Any],
    experiment: dict[str, Any],
    recommendations: list[dict[str, str]],
) -> list[dict[str, Any]]:
    sections: list[dict[str, Any]] = [
        {"id": "summary", "title": "核心结论", "kind": "text", "body": summary},
        {
            "id": "kpis",
            "title": "核心指标",
            "kind": "kpis",
            "data": {
                "items": overview["kpis"],
                "current_period": overview["current_period"],
                "baseline_period": overview["baseline_period"],
                "trend": overview["trend"],
            },
        },
        {
            "id": "anomaly",
            "title": "异动归因",
            "kind": "anomaly",
            "data": {
                "metric_label": anomaly["metric_label"],
                "change": anomaly["change"],
                "current_period": anomaly["current_period"],
                "baseline_period": anomaly["baseline_period"],
                "top_drivers": anomaly["top_drivers"],
                "city_contributions": anomaly["city_contributions"],
                "category_contributions": anomaly["category_contributions"],
                "cross_contributions": anomaly["cross_contributions"],
                "evidence": anomaly["evidence"],
            },
        },
        {
            "id": "funnel",
            "title": "转化漏斗",
            "kind": "funnel",
            "data": funnel,
        },
        {
            "id": "retention",
            "title": "用户复购与留存",
            "kind": "retention",
            "data": retention,
        },
        {
            "id": "segments",
            "title": "用户与商家分层",
            "kind": "segments",
            "data": {"user": users, "shop": shops},
        },
        {
            "id": "experiment",
            "title": "实验评估",
            "kind": "experiment",
            "data": experiment,
        },
        {
            "id": "recommendations",
            "title": "行动建议",
            "kind": "recommendations",
            "data": {"items": recommendations},
        },
        {
            "id": "caveats",
            "title": "数据说明与边界",
            "kind": "text",
            "body": (
                "本报告基于本地生活平台的合成演示数据生成，用于展示产品功能与评测方法；"
                "所有数值、提升幅度和结论均不代表真实企业业务表现。"
                "SQL 执行层只允许只读 SELECT，分析结论由规则化计算产生，可追溯到具体指标与查询。"
            ),
        },
    ]
    if report_type == "experiment":
        keep = {"summary", "kpis", "experiment", "recommendations", "caveats"}
        sections = [s for s in sections if s["id"] in keep]
    elif report_type == "adhoc":
        keep = {"summary", "kpis", "anomaly", "funnel", "recommendations", "caveats"}
        sections = [s for s in sections if s["id"] in keep]
    return sections


def _to_markdown(
    title: str,
    report_type: str,
    period: dict[str, Any],
    metric_label: str,
    summary: str,
    sections: list[dict[str, Any]],
) -> str:
    lines: list[str] = [
        f"# {title}",
        "",
        f"> 报告类型：{REPORT_TYPES[report_type]} ｜ 数据周期：{period['start']} ~ {period['end']} ｜ "
        f"主指标：{metric_label} ｜ 数据源：合成演示数据",
        "> 本报告由规则化分析生成，结论可追溯到指标计算与 SQL 查询；不代表真实业务提升。",
        "",
    ]
    for i, section in enumerate(sections, start=1):
        lines.append(f"## {i}. {section['title']}")
        lines.append("")
        sid = section["id"]
        data = section.get("data", {})
        if sid == "summary":
            lines.append(section["body"])
        elif sid == "kpis":
            lines.append("| 指标 | 当前周期 | 对比期 | 变化 |")
            lines.append("|---|---:|---:|---:|")
            for k in data["items"]:
                lines.append(
                    f"| {k['label']} | {_fmt_value(k['value'], k['format'])} | "
                    f"{_fmt_value(k['baseline'], k['format'])} | {_fmt_delta(k)} |"
                )
        elif sid == "anomaly":
            lines.append(section["data"]["evidence"])
            lines.append("")
            lines.append("| 城市 | 品类 | 对比期 | 当前 | 变化 | 贡献占比 |")
            lines.append("|---|---|---:|---:|---:|---:|")
            for d in data["top_drivers"]:
                lines.append(
                    f"| {d.get('city', '')} | {d.get('category', '')} | "
                    f"¥{d['baseline']:,.0f} | ¥{d['current']:,.0f} | "
                    f"{'+' if d['change'] >= 0 else '-'}¥{abs(d['change']):,.0f} | "
                    f"{d['contribution_ratio'] * 100:.1f}% |"
                )
        elif sid == "funnel":
            lines.append("| 环节 | 数量 | 环节转化率 | 相对曝光 |")
            lines.append("|---|---:|---:|---:|")
            for s in data["stages"]:
                lines.append(
                    f"| {s['label']} | {s['value']:,} | {s['rate_from_prev'] * 100:.1f}% | "
                    f"{s['rate_from_top'] * 100:.1f}% |"
                )
            lines.append("")
            lines.append(f"主要损耗点：{data['bottleneck']['hint']}")
        elif sid == "retention":
            lines.append(
                f"- 复购率：{data['repurchase_rate'] * 100:.1f}%"
                f"（{data['repeat_users']}/{data['total_users']}）"
            )
            lines.append(f"- D1 回访率：{(data.get('d1_retention') or 0) * 100:.1f}%")
            lines.append(f"- 人均订单数：{data['avg_orders_per_user']:.1f} 单")
            lines.append(f"- 人均 GMV：¥{data['avg_gmv_per_user']:,.0f}")
            lines.append("")
            lines.append(f"> 口径提醒：{data['caveats']}")
        elif sid == "segments":
            lines.append("**用户分层**")
            lines.append("")
            lines.append("| 分层 | 用户数 | GMV | GMV 占比 | 人均 GMV |")
            lines.append("|---|---:|---:|---:|---:|")
            for s in data["user"]["segments"]:
                lines.append(
                    f"| {s['tier']} | {s['user_count']} | ¥{s['gmv']:,.0f} | "
                    f"{s['gmv_share'] * 100:.1f}% | ¥{s['avg_gmv_per_user']:,.0f} |"
                )
            lines.append("")
            lines.append(
                f"**商家集中度**：前 20% 商家贡献 "
                f"{data['shop']['pareto']['top_20pct_shop_share'] * 100:.1f}% 的 GMV。"
            )
        elif sid == "experiment":
            exp = data
            lines.append(
                f"- 实验：{exp['experiment']['name']}（{exp['experiment']['design']}）"
            )
            lines.append(
                f"- 主指标：{exp['metric']}，对照组 ¥{exp['control']['avg_gmv']:,.0f} → "
                f"实验组 ¥{exp['treatment']['avg_gmv']:,.0f}，"
                f"变化 {exp['lift']['relative'] * 100:+.1f}%"
            )
            lines.append(
                f"- 显著性：p={exp['statistical_test']['p_value']:.4f}，"
                f"95% CI [{exp['confidence_interval']['low_relative'] * 100:+.1f}%, "
                f"{exp['confidence_interval']['high_relative'] * 100:+.1f}%]"
            )
            for g in exp["guardrails"]:
                lines.append(
                    f"- 护栏 {g['label']}：{g['status']}（{g['relative'] * 100:+.1f}%）"
                )
            lines.append(f"- 决策建议：**{exp['decision']['label']}** — {exp['decision']['summary']}")
        elif sid == "recommendations":
            for i, rec in enumerate(data["items"], start=1):
                lines.append(
                    f"{i}. **[{rec['priority']}]** {rec['action']}  "
                    f"<br>依据：{rec['evidence']}"
                )
        else:
            lines.append(section.get("body", ""))
        lines.append("")

    lines.append("---")
    lines.append("*DataInsight Studio · 报告由规则化分析生成，所有结论可复核。*")
    return "\n".join(lines)


def _fmt_value(value: float, fmt: str) -> str:
    if fmt == "currency":
        return f"¥{value:,.0f}"
    if fmt == "percent":
        return f"{value * 100:.1f}%"
    return f"{value:,.0f}"


def _fmt_delta(kpi: dict[str, Any]) -> str:
    if kpi["format"] == "percent":
        pp = kpi["delta"] * 100
        return "0.0pp" if abs(pp) < 0.05 else f"{pp:+.1f}pp"
    if abs(kpi["delta"]) < 0.5:
        return "0"
    sign = "+" if kpi["delta"] >= 0 else "-"
    if kpi["format"] == "currency":
        return f"{sign}¥{abs(kpi['delta']):,.0f}"
    return f"{kpi['delta']:+,.0f}"


def record_report(report: dict[str, Any]) -> int:
    conn = get_connection()
    try:
        _ensure_table(conn)
        period = report.get("period", {})
        cur = conn.execute(
            f"""
            INSERT INTO {_TABLE}
                (title, report_type, period_start, period_end, summary,
                 markdown, sections_json, meta_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                report["title"],
                report["report_type"],
                period.get("start"),
                period.get("end"),
                report.get("summary"),
                report["markdown"],
                json.dumps(report.get("sections", []), ensure_ascii=False),
                json.dumps(report.get("meta", {}), ensure_ascii=False),
                datetime.now().isoformat(timespec="seconds"),
            ),
        )
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()


def list_reports(limit: int = 20) -> list[dict[str, Any]]:
    conn = get_connection()
    try:
        _ensure_table(conn)
        rows = conn.execute(
            f"SELECT id, title, report_type, period_start, period_end, summary, created_at "
            f"FROM {_TABLE} ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_report(report_id: int) -> dict[str, Any] | None:
    conn = get_connection()
    try:
        _ensure_table(conn)
        row = conn.execute(f"SELECT * FROM {_TABLE} WHERE id = ?", (report_id,)).fetchone()
        if not row:
            return None
        item = dict(row)
        item["sections"] = json.loads(item.pop("sections_json"))
        item["meta"] = json.loads(item.pop("meta_json") or "{}")
        return item
    finally:
        conn.close()


def delete_report(report_id: int) -> bool:
    conn = get_connection()
    try:
        _ensure_table(conn)
        cur = conn.execute(f"DELETE FROM {_TABLE} WHERE id = ?", (report_id,))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


def clear_reports() -> int:
    conn = get_connection()
    try:
        _ensure_table(conn)
        n = conn.execute(f"SELECT COUNT(*) FROM {_TABLE}").fetchone()[0]
        conn.execute(f"DELETE FROM {_TABLE}")
        conn.commit()
        return int(n)
    finally:
        conn.close()
