from __future__ import annotations

import math
from dataclasses import dataclass
from statistics import NormalDist
from typing import Any

"""SRM 检查（Sample Ratio Mismatch）：分流比例是否与设计一致。

这是实验分析里**最先该做**的一步，而且它比显著性检验更重要。

为什么：如果实际 50/50 分流变成了 52/48，问题几乎必然出在分流或埋点上
（分流服务抖动、埋点丢失、某个渠道的用户被过滤掉了）。这时候算出来的
「实验组比对照组高 5%」可能纯粹是样本构成差异造成的，**根本不是实验效果**。
带着 SRM 异常去解读 p 值，等于用统计工具给一个数据管道 bug 背书。

判定标准用 p < 0.001 而不是 p < 0.05：SRM 是「管道是否可信」的系统性检查，
不是「效果是否存在」的效应检验。阈值过松会让 1% 的随机波动被误报成事故。

检验方法：卡方拟合优度检验（χ² goodness-of-fit），自由度 = 组数 - 1。
"""

_ND = NormalDist()
SRM_ALPHA = 0.001


@dataclass(frozen=True)
class SRMResult:
    """SRM 检查结果。"""

    method: str
    expected: dict[str, float]
    observed: dict[str, int]
    total: int
    chi_square: float
    degrees_of_freedom: int
    p_value: float
    threshold: float
    passed: bool
    note: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "method": self.method,
            "expected": {k: round(v, 2) for k, v in self.expected.items()},
            "observed": dict(self.observed),
            "total": self.total,
            "chi_square": round(self.chi_square, 4),
            "degrees_of_freedom": self.degrees_of_freedom,
            "p_value": round(self.p_value, 6),
            "threshold": self.threshold,
            "pass": self.passed,
            "note": self.note,
        }


def _chi_square_sf(chi2: float, df: int) -> float:
    """卡方分布上尾概率。

    df=1 时用误差函数直接算（最常见的情况）；df>1 用 Wilson–Hilferty 近似，
    在 df 较大时精度足够（SRM 检查只需要判断「是否远低于 0.001」）。
    """
    if df <= 0:
        return 1.0
    if df == 1:
        return 1.0 - math.erf(math.sqrt(chi2 / 2.0))
    # Wilson–Hilferty: X ≈ ν(1 - 2/(9ν) + Z·sqrt(2/(9ν)))³
    z = ((chi2 / df) ** (1 / 3) - (1 - 2 / (9 * df))) / math.sqrt(2 / (9 * df))
    return 1.0 - _ND.cdf(z)


def check_srm(
    observed: dict[str, int],
    expected_ratio: dict[str, float],
    threshold: float = SRM_ALPHA,
) -> SRMResult:
    """检查实际分流比例是否符合设计比例。

    observed:     {"control": 60, "treatment": 60}
    expected_ratio: {"control": 0.5, "treatment": 0.5}
    """
    total = sum(observed.values())
    groups = list(expected_ratio.keys())
    if total == 0:
        return SRMResult(
            method="卡方拟合优度检验",
            expected={g: 0.0 for g in groups},
            observed=dict(observed),
            total=0,
            chi_square=0.0,
            degrees_of_freedom=max(0, len(groups) - 1),
            p_value=1.0,
            threshold=threshold,
            passed=False,
            note="无样本，无法检查分流比例。",
        )

    expected = {g: total * expected_ratio.get(g, 0.0) for g in groups}
    chi2 = 0.0
    for g in groups:
        exp = expected[g]
        obs = observed.get(g, 0)
        if exp > 0:
            chi2 += (obs - exp) ** 2 / exp
    df = max(1, len(groups) - 1)
    p_value = _chi_square_sf(chi2, df)
    passed = p_value >= threshold

    if passed:
        note = (
            f"分流比例正常（p={p_value:.4f} ≥ {threshold}）。"
            "样本构成与设计一致，可以解读实验结果。"
        )
    else:
        ratios = "、".join(
            f"{g} {observed.get(g, 0)}/{total}（期望 {expected_ratio.get(g, 0):.0%}）"
            for g in groups
        )
        note = (
            f"分流比例异常（p={p_value:.6f} < {threshold}）：{ratios}。"
            "先排查分流服务、埋点采集与样本过滤逻辑；"
            "在问题定位前，实验组与对照组的差异不可解读为实验效果。"
        )

    return SRMResult(
        method="卡方拟合优度检验",
        expected=expected,
        observed=dict(observed),
        total=total,
        chi_square=chi2,
        degrees_of_freedom=df,
        p_value=p_value,
        threshold=threshold,
        passed=passed,
        note=note,
    )


def check_srm_from_assignments(
    assignments: list[dict[str, Any]], threshold: float = SRM_ALPHA
) -> SRMResult:
    """从 experiment_assignments 记录直接做 SRM 检查。"""
    observed: dict[str, int] = {}
    for row in assignments:
        variant = row["variant"]
        observed[variant] = observed.get(variant, 0) + 1
    total = sum(observed.values())
    if total:
        expected_ratio = {v: c / total for v, c in observed.items()}
    else:
        expected_ratio = {}
    return check_srm(observed, expected_ratio, threshold)
