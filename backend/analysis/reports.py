from __future__ import annotations

import json
import time
from datetime import datetime
from typing import Any

from backend.agents.business_ops import BusinessOpsAgent, METRICS
from backend.agents.pipeline import PipelineTrace
from backend.analysis import tasks as analysis_tasks
from backend.analysis.metrics_catalog import get_metric
from backend.database.connection import get_connection
from backend.tracing import trace_repository
from backend.validators.evidence_validator import EvidenceStore, EvidenceValidator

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

# 不同报告类型的必需章节不同：实验复盘不包含漏斗/留存，专题分析不包含
# 留存与分层。生成后按类型检查，缺失时报告标记为 failed，而不是假装完整。
REQUIRED_SECTIONS_BY_TYPE: dict[str, tuple[str, ...]] = {
    "weekly": REQUIRED_SECTIONS,
    "experiment": ("summary", "kpis", "experiment", "recommendations", "caveats"),
    "adhoc": ("summary", "kpis", "anomaly", "funnel", "recommendations", "caveats"),
}


def _ensure_table(conn) -> None:
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {_TABLE} (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id       TEXT,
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
    # 兼容已存在的开发库：老 reports 表补 task_id 列。
    columns = {row["name"] for row in conn.execute(f"PRAGMA table_info({_TABLE})")}
    if "task_id" not in columns:
        conn.execute(f"ALTER TABLE {_TABLE} ADD COLUMN task_id TEXT")


def _assert_analysis_ready(
    overview: dict[str, Any],
    anomaly: dict[str, Any],
    funnel: dict[str, Any],
    retention: dict[str, Any],
    users: dict[str, Any],
    shops: dict[str, Any],
    experiment: dict[str, Any],
) -> None:
    """报告依赖的分析结果必须完整；空数据时明确失败，不生成空壳报告。"""
    checks = [
        ("总览 KPI", bool(overview.get("kpis")) and bool(overview.get("data_range"))),
        ("异动归因", "change" in anomaly and "top_drivers" in anomaly),
        ("转化漏斗", bool(funnel.get("stages")) and bool(funnel.get("bottleneck"))),
        ("留存复购", "repurchase_rate" in retention and "total_users" in retention),
        ("用户分层", bool(users.get("segments"))),
        ("商家集中度", bool(shops.get("pareto"))),
        ("实验统计", bool(experiment.get("statistical_test")) and "decision" in experiment),
    ]
    missing = [name for name, ok in checks if not ok]
    if missing:
        raise ValueError(f"数据不足，无法生成报告：缺少 {', '.join(missing)}")


def generate_report(
    report_type: str = "weekly",
    metric: str = "gmv",
    save: bool = True,
    task_id: str | None = None,
) -> dict[str, Any]:
    """生成一份结构化报告；默认落库并返回完整内容。

    报告会创建（或复用传入的）统一分析任务号。任务与报告、分析历史通过
    同一个 task_id 关联，不再只是报告元信息里的一个时间戳。
    """
    if report_type not in REPORT_TYPES:
        raise ValueError(f"不支持的报告类型 {report_type}，可选：{', '.join(REPORT_TYPES)}")
    if metric not in METRICS:
        raise ValueError(f"不支持的指标 {metric}，可选：{', '.join(METRICS)}")

    if task_id is None:
        task_id = analysis_tasks.start_task(
            "report",
            "report",
            mode="report",
            metric=metric,
            params={"report_type": report_type, "save": save},
        )
    elif analysis_tasks.get_task(task_id) is None:
        raise ValueError(f"task_id {task_id} 不存在，无法生成报告")
    started = time.perf_counter()
    trace = PipelineTrace(f"生成报告：{REPORT_TYPES[report_type]} / {metric}")
    try:
        with trace.stage(
            "analysis_execution",
            input_summary=f"report_type={report_type}, metric={metric}",
        ) as stage:
            agent = BusinessOpsAgent()
            overview = agent.overview()
            anomaly = agent.diagnose_anomaly(metric)
            funnel = agent.funnel()
            retention = agent.retention()
            users = agent.segment_users()
            shops = agent.segment_shops()
            experiment = agent.analyze_experiment()
            _assert_analysis_ready(
                overview, anomaly, funnel, retention, users, shops, experiment
            )
            stage.output("完成总览 / 异动 / 漏斗 / 留存 / 分层 / 实验 7 项规则分析")

        period = overview["data_range"]
        metric_label = METRICS[metric]
        metric_meta = get_metric(metric) or {}
        generated_at = datetime.now()
        # 精确到毫秒 + 微秒片段，避免同一秒内生成多个报告时编号碰撞。
        report_no = f"RPT-{generated_at:%Y%m%d-%H%M%S-%f}"[:-3]
        data_quality = overview.get("data_quality") or {}
        meta = {
            "report_no": report_no,
            "task_id": task_id,
            "generated_at": generated_at.isoformat(timespec="seconds"),
            "period": period,
            "data_updated_at": data_quality.get("last_updated"),
            "data_status": data_quality.get("status"),
            "metric_version": metric_meta.get("version", "V1.0"),
            "data_source": "合成演示数据（daily_metrics / user_orders / users / shops）",
            "engine": "规则化分析（BusinessOpsAgent），非 LLM 自由生成",
            "disclaimer": "本报告为项目演示与评测材料，所有数值来自合成数据，不代表真实企业业务提升。",
        }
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
        # 报告结构完整性：按报告类型检查必需章节，缺失时明确失败。
        required = REQUIRED_SECTIONS_BY_TYPE[report_type]
        section_ids = {s["id"] for s in sections}
        missing_sections = [sid for sid in required if sid not in section_ids]

        with trace.stage("evidence_validation", input_summary="逐条结论 × 查询证据") as stage:
            evidence_validation = _validate_report_evidence(
                metric_label,
                anomaly,
                funnel,
                users,
                shops,
                experiment,
                recommendations,
            )
            stage.output(
                f"事实结论 {evidence_validation.get('fact_total', evidence_validation['total'])} 条，"
                f"已验证 {evidence_validation['verified']} 条，"
                f"待复核 {evidence_validation['unverified']} 条，"
                f"行动建议 {evidence_validation.get('recommendation_total', 0)} 条"
            )
        # 生成状态与证据状态分开：报告结构完整 ≠ 结论全部可信。
        evidence_status = "verified" if evidence_validation["passed"] else "needs_review"
        generation_status = "failed" if missing_sections else "complete"
        meta["generation_status"] = generation_status
        meta["evidence_status"] = evidence_status
        meta["required_sections"] = list(required)
        meta["missing_sections"] = missing_sections
        meta["evidence_validation"] = {
            key: evidence_validation[key]
            for key in (
                "passed",
                "total",
                "fact_total",
                "verified",
                "unverified",
                "recommendation_total",
                "recommendation_supported",
                "verified_rate",
            )
            if key in evidence_validation
        }
        # claims 一并落库，报告详情 / Markdown 可以逐条展示「结论 → 证据」
        meta["evidence_claims"] = evidence_validation["claims"]
        markdown = _to_markdown(
            title, report_type, period, metric_label, summary, sections, meta
        )
        markdown += _evidence_markdown(evidence_validation)

        result: dict[str, Any] = {
            "title": title,
            "task_id": task_id,
            "report_type": report_type,
            "report_type_label": REPORT_TYPES[report_type],
            "period": period,
            "metric": metric,
            "metric_label": metric_label,
            "summary": summary,
            "sections": sections,
            "markdown": markdown,
            "meta": meta,
            "evidence_validation": evidence_validation,
            # status 保留旧字段；新字段把「生成」与「证据」拆开。
            "status": generation_status,
            "generation_status": generation_status,
            "evidence_status": evidence_status,
            "sections_complete": not missing_sections,
        }
        duration_ms = round((time.perf_counter() - started) * 1000, 1)
        task_result = {
            "report_id": result.get("id"),
            "title": title,
            "report_type": report_type,
            "metric": metric,
            "period": period,
            "generation_status": generation_status,
            "evidence_status": evidence_status,
        }

        if save:
            # 报告写入与任务收尾放在同一个事务里：不会出现「报告已落库、任务
            # 却仍 running」或「任务成功、报告丢失」的不一致状态。
            conn = get_connection()
            try:
                _ensure_table(conn)
                result["id"] = record_report(result, conn=conn)
                task_result["report_id"] = result["id"]
                analysis_tasks.finish_task(
                    task_id,
                    "success" if generation_status == "complete" else "failed",
                    result=task_result,
                    duration_ms=duration_ms,
                    conn=conn,
                )
                if result.get("id"):
                    analysis_tasks.attach_report(task_id, result["id"], conn=conn)
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                conn.close()
        else:
            analysis_tasks.finish_task(
                task_id,
                "success" if generation_status == "complete" else "failed",
                result=task_result,
                duration_ms=duration_ms,
            )

        trace.finish("success" if generation_status == "complete" else "failed")
        result["trace"] = trace.to_dict()
        result["trace_id"] = trace.trace_id
        try:
            trace_repository.save_trace(
                trace.to_dict(),
                task_id=task_id,
                claims=evidence_validation["claims"],
                evidence=evidence_validation.get("evidence"),
                final_report=summary,
                error=None if generation_status == "complete" else "报告缺少必需章节",
                meta={
                    "kind": "report",
                    "report_type": report_type,
                    "report_id": result.get("id"),
                    "claims": evidence_validation["claims"],
                    "evidence_status": evidence_status,
                },
            )
            analysis_tasks.attach_trace(task_id, trace.trace_id)
            result["trace_persisted"] = True
            result["trace_persist_error"] = None
        except Exception as exc:  # noqa: BLE001 - Trace 失败可观测，但不阻断报告
            result["trace_persisted"] = False
            result["trace_persist_error"] = str(exc)
        return result
    except Exception as exc:
        trace.finish("failed")
        trace_error = None
        try:
            trace_repository.save_trace(
                trace.to_dict(),
                task_id=task_id,
                error=str(exc),
                meta={"kind": "report", "report_type": report_type},
            )
        except Exception as trace_exc:  # noqa: BLE001
            trace_error = str(trace_exc)
        analysis_tasks.finish_task(
            task_id,
            "failed",
            error=str(exc),
            duration_ms=round((time.perf_counter() - started) * 1000, 1),
        )
        if trace_error:
            # 异常路径同样不能静默：把二次失败留在异常消息里。
            raise RuntimeError(f"{exc}（Trace 持久化同时失败：{trace_error}）") from exc
        raise


def _validate_report_evidence(
    metric_label: str,
    anomaly: dict[str, Any],
    funnel: dict[str, Any],
    users: dict[str, Any],
    shops: dict[str, Any],
    experiment: dict[str, Any],
    recommendations: list[dict[str, str]],
) -> dict[str, Any]:
    """把报告结论逐条绑定到真实计算结果，并校验数值能否复现。

    报告由规则化分析生成，每条结论本来就来自一次计算。这里把「隐式的
    计算关系」显式化成 Evidence + Claim，才能被自动化校验和前端展示；
    没有绑定证据的结论会被标记为待复核，而不是默认可信。
    """
    store = EvidenceStore()
    validator = EvidenceValidator(store)

    cur = float(anomaly.get("current_period", {}).get("total") or 0)
    base = float(anomaly.get("baseline_period", {}).get("total") or 0)
    change_abs = float((anomaly.get("change") or {}).get("absolute") or 0)
    metric = anomaly.get("metric")
    time_range = {
        "current": anomaly.get("current_period"),
        "baseline": anomaly.get("baseline_period"),
    }
    driver_ev = store.add(
        query="daily_metrics 当前期 vs 基线期聚合（按城市×品类）",
        # 字段名直接使用指标名，避免把 current/baseline 这类展示标签当作指标字段。
        rows=[{metric: cur, "baseline": base, "change": cur - base}],
        observed_value=cur,
        baseline_value=base,
        result_summary=f"当前期 {cur:,.0f} / 基线期 {base:,.0f}",
        metric=metric,
        time_range=time_range,
    )
    top_drivers = anomaly.get("top_drivers") or []
    driver_detail_ev = store.add(
        query="城市×品类贡献度拆解",
        rows=top_drivers,
        result_summary=f"{len(top_drivers)} 个主要驱动维度",
        metric="gmv_change",
        time_range=time_range,
    )
    funnel_ev = store.add(
        query="曝光→点击→下单漏斗（按环节）",
        rows=list(funnel.get("stages") or []),
        result_summary="漏斗各环节转化率",
        metric="funnel",
    )
    user_ev = store.add(
        query="用户 GMV 分层",
        rows=list(users.get("segments") or []),
        result_summary="用户分层与 GMV 占比",
        metric="gmv_share",
    )
    shop_ev = store.add(
        query="商家 GMV 集中度（帕累托）",
        rows=[shops.get("pareto") or {}],
        result_summary="前 20% 商家 GMV 占比",
        metric="gmv_share",
    )
    lift_rel = float((experiment.get("lift") or {}).get("relative") or 0)
    p_value = experiment.get("statistical_test", {}).get("p_value")
    experiment_ev = store.add(
        query="A/B 实验主指标与显著性检验",
        rows=[{"lift_relative": lift_rel, "p_value": p_value}],
        result_summary=f"相对提升 {lift_rel:+.1%}，p={p_value}",
        metric="ab_lift",
    )

    claims = []
    relative = float((anomaly.get("change") or {}).get("relative") or 0)
    if base:
        claims.append(
            validator.new_claim(
                f"本期{metric_label}较上期变化 {relative:+.1%}",
                evidence_ids=[driver_ev.evidence_id],
                metric=metric,
                observed_value=cur,
                baseline_value=base,
                calculation=f"({cur} - {base}) / {base}",
                time_range=time_range,
            )
        )
    if top_drivers:
        driver = top_drivers[0]
        claims.append(
            validator.new_claim(
                anomaly.get("evidence") or "主要驱动维度",
                # 该结论的 observed 是驱动维度变化额，绑定 gmv_change 证据；
                # 文本中的整体变化额作为已由 driver_ev 计算出的定义性数字。
                evidence_ids=[driver_detail_ev.evidence_id],
                metric="gmv_change",
                observed_value=float(driver.get("change") or 0),
                time_range=time_range,
                allowed_text_numbers=[abs(float(change_abs))],
            )
        )

    bottleneck = funnel.get("bottleneck") or {}
    if bottleneck:
        rate = float(bottleneck.get("rate_from_prev") or 0)
        claims.append(
            validator.new_claim(
                f"漏斗最大损耗环节为「{bottleneck.get('label')}」，"
                f"环节转化率 {rate * 100:.1f}%",
                evidence_ids=[funnel_ev.evidence_id],
                metric="funnel",
                observed_value=rate,
            )
        )

    segments = users.get("segments") or []
    if segments:
        top = segments[0]
        share = float(top.get("gmv_share") or 0)
        claims.append(
            validator.new_claim(
                f"{top.get('tier')}用户（{top.get('user_count')} 人）贡献 "
                f"{share * 100:.1f}% 的 GMV",
                evidence_ids=[user_ev.evidence_id],
                metric="gmv_share",
                observed_value=share,
            )
        )

    pareto = float((shops.get("pareto") or {}).get("top_20pct_shop_share") or 0)
    if pareto:
        claims.append(
            validator.new_claim(
                f"前 20% 商家贡献 {pareto * 100:.1f}% 的 GMV",
                evidence_ids=[shop_ev.evidence_id],
                metric="gmv_share",
                observed_value=pareto,
                allowed_text_numbers=[20.0],
            )
        )

    if p_value is not None:
        claims.append(
            validator.new_claim(
                f"实验主指标提升 {lift_rel * 100:+.1f}%，p={float(p_value):.4f}",
                evidence_ids=[experiment_ev.evidence_id],
                metric="ab_lift",
                observed_value=lift_rel,
            )
        )

    def _pick_evidence(text: str) -> str:
        if "漏斗" in text:
            return funnel_ev.evidence_id
        if "高价值用户" in text or "分层" in text or "复购" in text:
            return user_ev.evidence_id
        if "商家" in text:
            return shop_ev.evidence_id
        if "实验" in text or "护栏" in text:
            return experiment_ev.evidence_id
        if "维度" in text or "复盘" in text:
            return driver_detail_ev.evidence_id
        return driver_ev.evidence_id

    for rec in recommendations:
        text = f"{rec.get('action', '')}。依据：{rec.get('evidence', '')}"
        claims.append(
            validator.new_claim(
                text,
                evidence_ids=[_pick_evidence(text)],
                assertion_type="recommendation",
            )
        )

    result = validator.verify_claims(claims)
    result["evidence"] = store.to_dict()
    return result


def _evidence_markdown(validation: dict[str, Any]) -> str:
    lines = [
        "",
        "## 证据校验",
        "",
        f"- 事实结论 {validation.get('fact_total', validation.get('total', 0))} 条，"
        f"已验证 {validation.get('verified', 0)} 条，"
        f"待复核 {validation.get('unverified', 0)} 条；"
        f"行动建议 {validation.get('recommendation_total', 0)} 条。",
    ]
    for claim in validation.get("claims", []):
        status = claim.get("status")
        if status == "recommendation_supported":
            mark = "📎"
        else:
            mark = "✅" if claim.get("verified") else "⚠️"
        ids = "、".join(claim.get("evidence_ids") or []) or "无"
        lines.append(f"- {mark} {claim.get('claim')}（证据：{ids}）")
        for reason in claim.get("reasons") or []:
            lines.append(f"  - 原因：{reason}")
    lines.append("")
    lines.append("> 证据校验检查的是结论与查询结果的一致性，不保证结论在业务上一定正确。")
    return "\n".join(lines)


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
        p_value = (experiment.get("statistical_test") or {}).get("p_value")
        p_text = f"p={float(p_value):.4f}" if isinstance(p_value, (int, float)) else "p 值缺失"
        parts = [
            f"实验主指标{experiment['metric']}提升 {experiment['lift']['relative'] * 100:+.1f}%，{p_text}。",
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
    meta: dict[str, Any] | None = None,
) -> str:
    meta = meta or {}
    lines: list[str] = [
        f"# {title}",
        "",
        f"> 报告类型：{REPORT_TYPES[report_type]} ｜ 数据周期：{period['start']} ~ {period['end']} ｜ "
        f"主指标：{metric_label} ｜ 数据源：{meta.get('data_source', '合成演示数据')}",
        f"> 报告编号：{meta.get('report_no', '—')} ｜ 分析任务：{meta.get('task_id', '—')} ｜ "
        f"生成时间：{meta.get('generated_at', '—')}",
        f"> 数据更新时间：{meta.get('data_updated_at') or '—'} ｜ 口径版本：{meta.get('metric_version', 'V1.0')}",
        f"> 生成状态：{meta.get('generation_status', 'unknown')} ｜ "
        f"证据状态：{meta.get('evidence_status', 'unknown')}",
        "> 本报告由规则化分析生成，结论可追溯到指标计算与 SQL 查询；不代表真实业务提升。",
        "",
    ]
    if meta.get("missing_sections"):
        lines.append(
            f"> ⚠️ 报告缺少必需章节：{', '.join(meta['missing_sections'])}，生成状态为 failed。"
        )
        lines.append("")
    if meta.get("evidence_status") == "needs_review":
        lines.append("> ⚠️ 部分结论证据校验未通过，报告结论需人工复核后再使用。")
        lines.append("")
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
                    f"| {_md_cell(k['label'])} | {_fmt_value(k['value'], k['format'])} | "
                    f"{_fmt_value(k['baseline'], k['format'])} | {_fmt_delta(k)} |"
                )
        elif sid == "anomaly":
            lines.append(section["data"]["evidence"])
            lines.append("")
            lines.append("| 城市 | 品类 | 对比期 | 当前 | 变化 | 贡献占比 |")
            lines.append("|---|---|---:|---:|---:|---:|")
            for d in data["top_drivers"]:
                lines.append(
                    f"| {_md_cell(d.get('city', ''))} | {_md_cell(d.get('category', ''))} | "
                    f"¥{d['baseline']:,.0f} | ¥{d['current']:,.0f} | "
                    f"{'+' if d['change'] >= 0 else '-'}¥{abs(d['change']):,.0f} | "
                    f"{d['contribution_ratio'] * 100:.1f}% |"
                )
        elif sid == "funnel":
            lines.append("| 环节 | 数量 | 环节转化率 | 相对曝光 |")
            lines.append("|---|---:|---:|---:|")
            for s in data["stages"]:
                lines.append(
                    f"| {_md_cell(s['label'])} | {s['value']:,} | {s['rate_from_prev'] * 100:.1f}% | "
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
                    f"| {_md_cell(s['tier'])} | {s['user_count']} | ¥{s['gmv']:,.0f} | "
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
            p_value = (exp.get("statistical_test") or {}).get("p_value")
            p_text = f"{float(p_value):.4f}" if isinstance(p_value, (int, float)) else "缺失"
            ci = exp.get("confidence_interval") or {}
            ci_text = (
                f"[{ci['low_relative'] * 100:+.1f}%, {ci['high_relative'] * 100:+.1f}%]"
                if "low_relative" in ci and "high_relative" in ci
                else "缺失"
            )
            lines.append(f"- 显著性：p={p_text}，95% CI {ci_text}")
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


def _md_cell(value: Any) -> str:
    """表格单元格不做 HTML 转义，但必须处理竖线与换行，避免破坏 Markdown 结构。"""
    return str(value).replace("|", "\\|").replace("\n", " ").replace("\r", " ")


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


def record_report(report: dict[str, Any], *, conn=None) -> int:
    """写入报告记录；conn 由调用方传入时复用同一事务，不 commit / close。"""
    owned = conn is None
    if owned:
        conn = get_connection()
    try:
        _ensure_table(conn)
        period = report.get("period", {})
        cur = conn.execute(
            f"""
            INSERT INTO {_TABLE}
                (task_id, title, report_type, period_start, period_end, summary,
                 markdown, sections_json, meta_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                report.get("task_id") or report.get("meta", {}).get("task_id"),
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
        if owned:
            conn.commit()
        return int(cur.lastrowid)
    finally:
        if owned:
            conn.close()


def list_reports(limit: int = 20) -> list[dict[str, Any]]:
    conn = get_connection()
    try:
        _ensure_table(conn)
        rows = conn.execute(
            f"SELECT id, task_id, title, report_type, period_start, period_end, summary, created_at "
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
        # 生成状态与证据状态同时作为顶层字段返回，便于前端区分「报告完整」
        # 与「结论可信」两件事。
        item["generation_status"] = item["meta"].get("generation_status", "unknown")
        item["evidence_status"] = item["meta"].get("evidence_status", "unknown")
        item["sections_complete"] = not item["meta"].get("missing_sections")
        item["evidence_validation"] = item["meta"].get("evidence_validation")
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
