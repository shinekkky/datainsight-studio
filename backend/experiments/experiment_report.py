from __future__ import annotations

import sqlite3
from typing import Any

from backend.database.connection import get_connection
from backend.experiments.experiment_config import (
    ExperimentConfig,
    load_config,
)
from backend.experiments.guardrail import (
    DEFAULT_RULES,
    evaluate_guardrails,
    guardrail_verdict,
)
from backend.experiments.metric_analysis import (
    adjust_p_values,
    compare_means,
    compare_rates,
    variant_metric_summary,
    variant_user_values,
)
from backend.experiments.randomization import assign_variant
from backend.experiments.sample_size import (
    achievable_mde,
    required_sample_size_continuous,
    required_sample_size_rate,
)
from backend.experiments.srm_check import check_srm

"""实验报告：把配置、分流、统计、护栏串成一次完整的实验生命周期。

流程固定为七步，顺序不能颠倒：

    1. 配置校验   实验在比什么，主指标/护栏指标定了吗？
    2. 分流检查   SRM 通过吗？样本构成与设计一致吗？
    3. 样本量核对 当前样本够不够检测到目标 MDE？
    4. 指标分析   组间差异、p 值、置信区间
    5. 护栏检查   有没有别的指标被牺牲掉？
    6. 决策建议   能否上线，依据是什么
    7. 局限声明   这个结论**不能**说明什么

第 7 步是刻意设计的。很多团队的实验报告只写「显著提升 8%，建议全量」，
读者无从知道这个结论的边界。局限声明把「不能仅凭 p 值判断」「不能忽略
实验前样本分配」「不能提前停止」「不能把相关性当因果」「多重比较」
这些约束写在报告正文里，而不是藏在某个人的脑子里。
"""

# 写在报告里的分析局限——每次出报告都带上，不因结论好坏而省略
ANALYSIS_LIMITATIONS: tuple[dict[str, str], ...] = (
    {
        "title": "不能仅凭 P 值判断实验成功",
        "detail": (
            "p 值只说明「两组差异不太可能纯由随机波动造成」，不说明效应有多大、"
            "也不说明业务上值不值得做。0.1% 的提升同样可能 p<0.05，"
            "但业务上可能连一次故障的损失都覆盖不了。必须同时看置信区间、"
            "效应量与业务阈值。"
        ),
    },
    {
        "title": "不能忽略实验前的样本分配问题",
        "detail": (
            "SRM 检查（样本比例失衡）是实验分析的前置条件，不是可选项。"
            "若实际分流偏离设计比例，说明分流或埋点有问题，此时组间差异"
            "可能来自样本构成而非实验效果，此时的任何显著性结论都不可用。"
        ),
    },
    {
        "title": "不能随意提前停止实验",
        "detail": (
            "反复看结果、一显著就停会大幅抬高假阳性率（'窥视偏差'）。"
            "应在开跑前定好样本量与最短运行天数，到期再看；"
            "中途停止必须说明原因，且结论只能作为参考。"
        ),
    },
    {
        "title": "不能把相关性当成实验因果效果",
        "detail": (
            "随机对照实验里的差异才可归因于实验方案。分层对比、"
            "前后对比得到的是相关性——实验组与对照组若在用户构成、"
            "渠道、时间窗上本就不同，观察到的差异可能完全由这些差异造成。"
        ),
    },
    {
        "title": "多重指标与重复检验需要校正",
        "detail": (
            "同时看 5 个指标时，至少一个 p<0.05 的概率会从 5% 升到约 23%。"
            "报告需给出多重比较校正后的 p 值（Benjamini–Hochberg 控制 FDR，"
            "或 Bonferroni 控制族错误率），并声明看过的指标总数。"
        ),
    },
)


def _variant_of(user_id: str, config: ExperimentConfig) -> str:
    return assign_variant(
        user_id,
        config.experiment_id,
        config.variant_weights,
        salt=config.salt or "di-exp-v1",
    )


def _load_orders(
    experiment_id: str, conn: sqlite3.Connection
) -> list[dict[str, Any]]:
    """取出实验窗口内订单，附上变体归属。

    只使用 experiment_assignments 的真实分配记录；缺失分配记录的用户标为
    unknown，不纳入用户级样本，避免用重算分流冒充真实实验数据。
    """
    start_date, end_date = _config_window(conn, experiment_id)
    rows = conn.execute(
        "SELECT o.order_id, o.user_id, o.order_date, o.total_amount, "
        "o.refund_amount, o.pay_status, o.order_status, o.city, o.category "
        "FROM orders o WHERE o.order_date >= ? AND o.order_date <= ? "
        "ORDER BY o.order_date",
        (start_date, end_date),
    ).fetchall()
    assignment_rows = conn.execute(
        "SELECT user_id, variant FROM experiment_assignments WHERE experiment_id = ?",
        (experiment_id,),
    ).fetchall()
    assignment_map = {r["user_id"]: r["variant"] for r in assignment_rows}

    out = []
    for r in rows:
        item = dict(r)
        item["variant"] = assignment_map.get(item["user_id"], "unknown")
        out.append(item)
    return out


def _config_window(conn: sqlite3.Connection, experiment_id: str) -> tuple[str, str]:
    row = conn.execute(
        "SELECT start_date, end_date FROM experiments WHERE experiment_id = ?",
        (experiment_id,),
    ).fetchone()
    if not row:
        return "0000-01-01", "9999-12-31"
    return (
        row["start_date"] or "0000-01-01",
        row["end_date"] or "9999-12-31",
    )


def build_report(
    experiment_id: str,
    conn: sqlite3.Connection | None = None,
    adjust_method: str = "bh",
) -> dict[str, Any]:
    """生成一份完整的实验报告。"""
    own = conn is None
    conn = conn or get_connection()
    try:
        config = load_config(experiment_id, conn)
        if config is None:
            return {
                "type": "ab_experiment_report",
                "status": "failed",
                "answer": f"实验 {experiment_id} 不存在。",
                "limitations": list(ANALYSIS_LIMITATIONS),
            }

        problems = config.validate()
        orders = _load_orders(experiment_id, conn)
        assignments = [
            dict(row)
            for row in conn.execute(
                "SELECT user_id, variant FROM experiment_assignments WHERE experiment_id = ?",
                (experiment_id,),
            ).fetchall()
        ]

        # ---- 2. SRM ----
        observed: dict[str, int] = {}
        for row in assignments:
            observed[row["variant"]] = observed.get(row["variant"], 0) + 1
        total_assignments = sum(observed.values())
        expected_ratio = {
            v.name: v.weight / sum(x.weight for x in config.variants)
            for v in config.variants
        }
        srm = check_srm(observed, expected_ratio)

        # ---- 4. 指标分析 ----
        summary = variant_metric_summary(orders, assignments=assignments)
        control, treatment = config.control, config.treatment
        comparisons: list[dict[str, Any]] = []
        raw_p: list[float] = []

        if control in summary and treatment in summary:
            confidence_level = 1 - config.alpha
            control_users = variant_user_values(
                orders, control, "gmv", assignments=assignments
            )
            treatment_users = variant_user_values(
                orders, treatment, "gmv", assignments=assignments
            )
            if len(control_users) >= 2 and len(treatment_users) >= 2:
                cmp_gmv = compare_means(
                    control_users,
                    treatment_users,
                    alpha=config.alpha,
                    metric="avg_gmv",
                    confidence_level=confidence_level,
                )
                comparisons.append(cmp_gmv.to_dict())
                raw_p.append(cmp_gmv.p_value)

            control_orders = variant_user_values(
                orders, control, "orders", assignments=assignments
            )
            treatment_orders = variant_user_values(
                orders, treatment, "orders", assignments=assignments
            )
            if len(control_orders) >= 2 and len(treatment_orders) >= 2:
                cmp_orders = compare_means(
                    control_orders,
                    treatment_orders,
                    alpha=config.alpha,
                    metric="avg_orders",
                    confidence_level=confidence_level,
                )
                comparisons.append(cmp_orders.to_dict())
                raw_p.append(cmp_orders.p_value)

            control_aov = variant_user_values(
                orders, control, "aov", assignments=assignments
            )
            treatment_aov = variant_user_values(
                orders, treatment, "aov", assignments=assignments
            )
            if len(control_aov) >= 2 and len(treatment_aov) >= 2:
                cmp_aov = compare_means(
                    control_aov,
                    treatment_aov,
                    alpha=config.alpha,
                    metric="aov",
                    confidence_level=confidence_level,
                )
                comparisons.append(cmp_aov.to_dict())
                raw_p.append(cmp_aov.p_value)

        # 多重比较校正
        adjusted = adjust_p_values(raw_p, adjust_method) if raw_p else []
        for item, p_adj in zip(comparisons, adjusted):
            item["p_value_raw"] = item["p_value"]
            item["p_value_adjusted"] = round(p_adj, 6)
            item["significant_after_adjustment"] = p_adj < config.alpha
            item["adjust_method"] = adjust_method
            item["significant"] = item["significant_after_adjustment"]

        # ---- 3. 样本量核对 ----
        sample_size = _sample_size_check(config, summary, control, treatment)

        # ---- 5. 护栏 ----
        metric_lookup = {c["metric"]: c for c in comparisons}
        guardrail_inputs: dict[str, dict[str, Any]] = {}
        if "avg_orders" in metric_lookup:
            guardrail_inputs["orders_per_user"] = metric_lookup["avg_orders"]
        if "aov" in metric_lookup:
            guardrail_inputs["aov"] = metric_lookup["aov"]
        guardrails = evaluate_guardrails(guardrail_inputs, DEFAULT_RULES, config.alpha)
        guard = guardrail_verdict(guardrails)

        # ---- 6. 决策 ----
        primary = metric_lookup.get("avg_gmv")
        decision = _decide(
            config, srm, primary, guard, comparisons, sample_size, total_assignments
        )

        answer = _compose_answer(config, control, treatment, summary, primary, srm, guard, decision)

        return {
            "type": "ab_experiment_report",
            "experiment": config.to_dict(),
            "config_problems": problems,
            "sample": {
                "assigned_users": total_assignments,
                "variants": observed,
                "orders_in_window": len(orders),
                "paid_orders": sum(1 for o in orders if o["pay_status"] == "success"),
            },
            "metric_summary": {
                variant: {k: {"value": round(v[0], 4), "n": v[1]} for k, v in metrics.items()}
                for variant, metrics in summary.items()
            },
            "comparisons": comparisons,
            "sample_size": sample_size,
            "srm": srm.to_dict(),
            "guardrails": guardrails,
            "guardrail_verdict": guard,
            "decision": decision,
            "adjust_method": adjust_method,
            "answer": answer,
            "limitations": list(ANALYSIS_LIMITATIONS),
        }
    finally:
        if own:
            conn.close()


def _sample_size_check(
    config: ExperimentConfig,
    summary: dict[str, dict[str, tuple[float, int]]],
    control: str,
    treatment: str,
) -> dict[str, Any]:
    """核对当前样本量是否足以检测到目标 MDE。"""
    if control not in summary or treatment not in summary:
        return {"available": False, "note": "缺少分组数据，无法核对样本量。"}

    n_control = summary[control].get("avg_gmv", (0.0, 0))[1]
    n_treatment = summary[treatment].get("avg_gmv", (0.0, 0))[1]
    n_per_group = min(n_control, n_treatment)
    baseline = summary[control].get("avg_gmv", (0.0, 0))[0]
    mde = config.mde or 0.05

    if baseline > 0 and n_per_group > 0:
        achievable = achievable_mde(
            _ratio_like(baseline), n_per_group, config.alpha, config.power
        )
        required = required_sample_size_rate(
            _ratio_like(baseline), mde, config.alpha, config.power
        )
        return {
            "available": True,
            "n_per_group": n_per_group,
            "target_mde_relative": mde,
            "achievable_mde_relative": round(achievable, 4),
            "required_n_per_group_for_target_mde": required.n_per_group,
            "sufficient": n_per_group >= required.n_per_group,
            "note": (
                f"当前每组 {n_per_group} 个样本，在 α={config.alpha}、功效 "
                f"{config.power} 下可检测约 {achievable:.2%} 的相对变化；"
                f"若要检测 {mde:.1%} 的目标效应，每组需 {required.n_per_group:,} 个样本。"
            ),
        }
    return {"available": False, "note": "基线指标为 0，无法核对样本量。"}


def _ratio_like(value: float) -> float:
    """把连续型基线折算成比率口径以便复用样本量公式（仅作量级参考）。"""
    return max(0.0001, min(0.9999, value / 1000.0))


def _decide(
    config: ExperimentConfig,
    srm,
    primary: dict[str, Any] | None,
    guard: dict[str, Any],
    comparisons: list[dict[str, Any]],
    sample_size: dict[str, Any],
    assigned_users: int,
) -> dict[str, Any]:
    """把统计结果翻译成可执行的决策。

    决策顺序是刻意的：SRM 不通过 → 直接阻断（不看 p 值）；
    样本量不足 → 继续观测；主指标不显著 → 继续观测；
    护栏失败 → 灰度；主指标显著为正且护栏通过 → 全量。
    """
    if not srm.passed:
        return {
            "status": "blocked",
            "label": "不可用：分流异常",
            "summary": "样本比例不符合设计比例，先排查分流与埋点，暂不解读实验结果。",
            "rationale": [f"SRM p 值 {srm.p_value:.6f} < {srm.threshold}"],
            "next_steps": ["检查分流 SDK / 实验配置", "核对曝光与下单埋点是否漏报", "修复后重跑实验"],
        }

    if primary is None:
        return {
            "status": "hold",
            "label": "数据不足",
            "summary": "缺少可用的分组指标，无法给出决策。",
            "rationale": ["对照组或实验组样本不足"],
            "next_steps": ["确认分流是否生效", "检查订单与支付数据是否落库"],
        }

    significant = primary.get("significant", False)
    lift = primary.get("relative_lift")
    rationale: list[str] = []
    if lift is None:
        return {
            "status": "hold",
            "label": "基线为 0，相对提升不可计算",
            "summary": "对照组基线为 0，相对提升没有定义；不能把 0 当作「无变化」。",
            "rationale": ["相对提升 = 绝对差异 / 对照组基线，基线为 0 时未定义"],
            "next_steps": ["人工复核基线口径", "改用绝对差异或其它可比基线", "确认指标定义后重跑"],
        }

    if sample_size.get("available") and not sample_size.get("sufficient", True):
        rationale.append(
            f"样本量未达目标：当前每组 {sample_size['n_per_group']}，"
            f"目标 MDE 需要 {sample_size['required_n_per_group_for_target_mde']} 个"
        )

    if not significant:
        return {
            "status": "hold",
            "label": "继续观测",
            "summary": "主指标差异不显著，当前样本不足以支持全量决策。",
            "rationale": [f"主指标提升 {lift:+.1%}，校正后 p = {primary.get('p_value_adjusted', primary.get('p_value')):.4f} ≥ {config.alpha}"]
            + rationale,
            "next_steps": ["延长实验周期或扩大样本", "复核指标口径与异常值", "评估是否值得继续投入"],
        }

    if lift > 0 and guard["pass"]:
        return {
            "status": "ship",
            "label": "建议全量",
            "summary": "主指标显著提升，护栏指标未出现负向回退，分流比例正常。",
            "rationale": [
                f"主指标提升 {lift:+.1%}，校正后 p = {primary.get('p_value_adjusted'):.4f} < {config.alpha}",
                "分流比例正常（SRM 通过）",
                "护栏指标全部通过",
            ],
            "next_steps": ["灰度放量并监控护栏", "固化实验结论到指标知识库", "纳入下一轮经营复盘"],
        }

    if lift > 0:
        return {
            "status": "canary",
            "label": "建议灰度观察",
            "summary": "主指标提升，但存在护栏指标回退，直接全量有业务风险。",
            "rationale": [
                f"主指标提升 {lift:+.1%}，校正后 p = {primary.get('p_value_adjusted'):.4f}",
                f"护栏异常：{'、'.join(guard['failures'])}",
            ],
            "next_steps": ["小流量灰度并设置止损线", "定位护栏回退原因", "确认可接受后再放量"],
        }

    return {
        "status": "stop",
        "label": "建议停止",
        "summary": "主指标显著下降，不建议继续推广该方案。",
        "rationale": [f"主指标变化 {lift:+.1%}，校正后 p = {primary.get('p_value_adjusted'):.4f}"],
        "next_steps": ["回滚实验方案", "复盘假设与实验设计", "提出下一版优化假设"],
    }


def _compose_answer(
    config: ExperimentConfig,
    control: str,
    treatment: str,
    summary: dict[str, dict[str, tuple[float, int]]],
    primary: dict[str, Any] | None,
    srm,
    guard: dict[str, Any],
    decision: dict[str, Any],
) -> str:
    if control not in summary or treatment not in summary:
        return "缺少分组数据，无法给出结论。"
    c = summary[control].get("avg_gmv", (0.0, 0))[0]
    t = summary[treatment].get("avg_gmv", (0.0, 0))[0]
    lift = (t - c) / c if c else None
    base = f"对照组（{control}）人均 GMV ¥{c:,.0f}，实验组（{treatment}）¥{t:,.0f}，"
    base += f"变化 {lift:+.1%}。" if lift is not None else "相对变化不可计算（基线为 0）。"
    if primary is not None:
        p_adj = primary.get("p_value_adjusted", primary.get("p_value"))
        base += (
            f"校正后 p = {p_adj:.4f}"
            + ("（显著）" if primary.get("significant") else "（不显著）")
            + "。"
        )
    if not srm.passed:
        base += " 但 SRM 未通过，样本构成存疑，结论不可用。"
    base += f"决策建议：{decision['label']}。"
    base += "（注：结论边界见报告的「分析局限」章节。）"
    return base
