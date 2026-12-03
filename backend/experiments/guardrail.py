from __future__ import annotations

from dataclasses import dataclass
from typing import Any

"""护栏指标：主指标涨了，也不能拿别的指标去换。

典型场景：新版结算页让下单转化率涨了 5%，但客单价掉了 12%——
GMV 总额可能没变甚至下降，而用户体验已经受损。这类「拆东墙补西墙」
的改进不应该上线。

护栏的判定逻辑与主指标相反：主指标要求「显著变好」，护栏要求「没有显著变坏」。

判定分三档：
- **critical**：相对恶化超过阈值且统计显著 → 阻断上线（必须处理）
- **warning**：相对恶化超过阈值但不显著 → 预警（需要人工确认）
- **good**：无显著恶化 → 通过

阈值可按指标配置（默认 5%），因为「退款率涨 1%」和「客单价跌 1%」
的业务含义完全不同。
"""


@dataclass(frozen=True)
class GuardrailRule:
    """一条护栏规则。"""

    key: str
    label: str
    max_relative_drop: float = 0.05
    direction: str = "down"  # down：该指标下降是坏事；up：上升是坏事
    description: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "label": self.label,
            "max_relative_drop": self.max_relative_drop,
            "direction": self.direction,
            "description": self.description,
        }


DEFAULT_RULES: tuple[GuardrailRule, ...] = (
    GuardrailRule(
        key="orders_per_user",
        label="人均订单数",
        max_relative_drop=0.05,
        description="实验不能靠「让用户少下单但单笔更贵」来提升人均 GMV。",
    ),
    GuardrailRule(
        key="aov",
        label="客单价",
        max_relative_drop=0.05,
        description="客单价大幅下滑说明主指标提升可能来自低质订单。",
    ),
    GuardrailRule(
        key="pay_fail_rate",
        label="支付失败率",
        max_relative_drop=0.02,
        direction="up",
        description="支付失败率上升会直接伤害转化与口碑。",
    ),
    GuardrailRule(
        key="refund_rate",
        label="退款率",
        max_relative_drop=0.02,
        direction="up",
        description="退款率上升说明卖出的商品/服务与预期不符。",
    ),
    GuardrailRule(
        key="cancel_rate",
        label="订单取消率",
        max_relative_drop=0.03,
        direction="up",
        description="取消率上升通常意味着履约或结算流程出了问题。",
    ),
)


def evaluate_guardrail(
    rule: GuardrailRule,
    control_value: float,
    treatment_value: float,
    p_value: float = 1.0,
    alpha: float = 0.05,
) -> dict[str, Any]:
    """评估单条护栏指标。"""
    diff = treatment_value - control_value
    relative = diff / control_value if control_value else 0.0
    # direction=up 时，该指标「上升」是坏事
    degradation = relative if rule.direction == "up" else -relative

    if degradation > rule.max_relative_drop and p_value < alpha:
        status, passed, level = "未通过", False, "critical"
    elif degradation > rule.max_relative_drop:
        status, passed, level = "预警", True, "warning"
    else:
        status, passed, level = "通过", True, "good"

    if rule.direction == "up":
        hint = f"相对变化 {relative:+.2%}（阈值 +{rule.max_relative_drop:.0%}）"
    else:
        hint = f"相对变化 {relative:+.2%}（阈值 -{rule.max_relative_drop:.0%}）"

    return {
        "key": rule.key,
        "label": rule.label,
        "control": round(control_value, 6),
        "treatment": round(treatment_value, 6),
        "diff": round(diff, 6),
        "relative": round(relative, 6),
        "p_value": round(p_value, 6),
        "status": status,
        "pass": passed,
        "level": level,
        "threshold": rule.max_relative_drop,
        "direction": rule.direction,
        "hint": hint,
        "description": rule.description,
    }


def evaluate_guardrails(
    metrics: dict[str, dict[str, Any]],
    rules: tuple[GuardrailRule, ...] = DEFAULT_RULES,
    alpha: float = 0.05,
) -> list[dict[str, Any]]:
    """评估一组护栏指标。

    metrics: {指标名: {"control": x, "treatment": y, "p_value": p}}
    """
    out = []
    for rule in rules:
        data = metrics.get(rule.key)
        if data is None:
            continue
        out.append(
            evaluate_guardrail(
                rule,
                float(data.get("control", 0.0)),
                float(data.get("treatment", 0.0)),
                p_value=float(data.get("p_value", 1.0)),
                alpha=alpha,
            )
        )
    return out


def guardrail_verdict(guardrails: list[dict[str, Any]]) -> dict[str, Any]:
    """汇总护栏结论。"""
    failures = [g["label"] for g in guardrails if not g["pass"]]
    warnings = [g["label"] for g in guardrails if g.get("level") == "warning"]
    if failures:
        return {
            "status": "failed",
            "label": "护栏未通过",
            "pass": False,
            "failures": failures,
            "warnings": warnings,
            "note": f"护栏指标恶化：{'、'.join(failures)}。不建议直接全量。",
        }
    if warnings:
        return {
            "status": "warning",
            "label": "护栏预警",
            "pass": True,
            "failures": [],
            "warnings": warnings,
            "note": f"护栏指标出现波动：{'、'.join(warnings)}，需人工确认。",
        }
    return {
        "status": "passed",
        "label": "护栏通过",
        "pass": True,
        "failures": [],
        "warnings": [],
        "note": "所有护栏指标均无显著恶化。",
    }
