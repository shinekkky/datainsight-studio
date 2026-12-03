from __future__ import annotations

import math
from dataclasses import dataclass
from statistics import NormalDist

"""样本量估算：跑之前先算「这个实验值不值得跑」。

如果按当前流量，一个 MDE 需要 20 万样本、两个月才能攒够，那这个实验
要么改 MDE、要么改流量、要么别做——而不是等两个月后发现差异不够显著。

两种口径：

- **比率型指标**（转化率、点击率）：双样本比例检验的样本量公式。
- **连续型指标**（人均 GMV、客单价）：双样本均值检验（方差未知用 t 近似）。

关键：MDE 必须是**相对**变化（相对提升 8%），不是绝对值。绝对 MDE 与
基线强相关，同样的「绝对提升 1 个百分点」在 2% 基线上是巨大效应，
在 40% 基线上是微不足道的变化。

公式（比率型，单侧检验保守取双侧 α/2）：

    n = 2 * (z_{1-α/2} + z_{1-β})² * p̄(1-p̄) / (p₂-p₁)²

其中 p̄ = (p₁+p₂)/2，p₂ = p₁(1+MDE)。
"""

_ND = NormalDist()


def _z(p: float) -> float:
    return _ND.inv_cdf(p)


@dataclass(frozen=True)
class SampleSizeResult:
    """样本量估算结果。"""

    metric_type: str
    baseline: float
    mde_relative: float
    mde_absolute: float
    alpha: float
    power: float
    n_per_group: int
    n_total: int
    days_needed: int | None = None
    daily_traffic_per_group: float = 0.0
    note: str = ""

    def to_dict(self) -> dict:
        return {
            "metric_type": self.metric_type,
            "baseline": round(self.baseline, 6),
            "mde_relative": round(self.mde_relative, 6),
            "mde_absolute": round(self.mde_absolute, 6),
            "alpha": self.alpha,
            "power": self.power,
            "n_per_group": self.n_per_group,
            "n_total": self.n_total,
            "days_needed": self.days_needed,
            "daily_traffic_per_group": round(self.daily_traffic_per_group, 2),
            "note": self.note,
        }


def required_sample_size_rate(
    baseline_rate: float,
    mde_relative: float,
    alpha: float = 0.05,
    power: float = 0.8,
) -> SampleSizeResult:
    """比率型指标（转化率）的每组样本量。

    baseline_rate: 对照组的基线转化率，如 0.12
    mde_relative:  期望检测到的相对提升，如 0.08（8%）
    """
    if not 0 < baseline_rate < 1:
        raise ValueError("基线转化率必须在 (0,1) 之间")
    if mde_relative <= 0:
        raise ValueError("MDE 必须为正数")

    p1 = baseline_rate
    p2 = baseline_rate * (1 + mde_relative)
    p_bar = (p1 + p2) / 2
    z_alpha = _z(1 - alpha / 2)
    z_beta = _z(power)
    n = 2 * (z_alpha + z_beta) ** 2 * p_bar * (1 - p_bar) / (p2 - p1) ** 2
    n_per_group = int(math.ceil(n))
    return SampleSizeResult(
        metric_type="rate",
        baseline=baseline_rate,
        mde_relative=mde_relative,
        mde_absolute=p2 - p1,
        alpha=alpha,
        power=power,
        n_per_group=n_per_group,
        n_total=n_per_group * 2,
        note=(
            f"基线 {baseline_rate:.2%}，期望提升 {mde_relative:.1%}（绝对 "
            f"{(p2 - p1):.2%}），每组需 {n_per_group:,} 个样本。"
        ),
    )


def required_sample_size_continuous(
    baseline_mean: float,
    std_dev: float,
    mde_relative: float,
    alpha: float = 0.05,
    power: float = 0.8,
) -> SampleSizeResult:
    """连续型指标（人均 GMV）的每组样本量。"""
    if std_dev <= 0:
        raise ValueError("标准差必须为正数")
    if mde_relative <= 0:
        raise ValueError("MDE 必须为正数")

    effect = baseline_mean * mde_relative
    z_alpha = _z(1 - alpha / 2)
    z_beta = _z(power)
    n = 2 * (z_alpha + z_beta) ** 2 * std_dev**2 / effect**2
    n_per_group = int(math.ceil(n))
    return SampleSizeResult(
        metric_type="continuous",
        baseline=baseline_mean,
        mde_relative=mde_relative,
        mde_absolute=effect,
        alpha=alpha,
        power=power,
        n_per_group=n_per_group,
        n_total=n_per_group * 2,
        note=(
            f"基线 {baseline_mean:,.2f}，标准差 {std_dev:,.2f}，期望相对提升 "
            f"{mde_relative:.1%}（绝对 {effect:,.2f}），每组需 {n_per_group:,} 个样本。"
        ),
    )


def estimate_duration(
    n_per_group: int, daily_traffic_per_group: float
) -> int | None:
    """按每组日流量估算需要跑多少天。"""
    if daily_traffic_per_group <= 0:
        return None
    return int(math.ceil(n_per_group / daily_traffic_per_group))


def achievable_mde(
    baseline_rate: float,
    n_per_group: int,
    alpha: float = 0.05,
    power: float = 0.8,
) -> float:
    """反推：给定样本量，能检测到的最小相对提升（MDE）。"""
    if n_per_group <= 0:
        raise ValueError("样本量必须为正")
    z_alpha = _z(1 - alpha / 2)
    z_beta = _z(power)
    # 由 n = 2(z_a+z_b)²p̄(1-p̄)/δ² 反解 δ（用基线近似 p̄）
    p_bar = baseline_rate
    delta = math.sqrt(2 * (z_alpha + z_beta) ** 2 * p_bar * (1 - p_bar) / n_per_group)
    return delta / baseline_rate


def power_for_rate(
    baseline_rate: float,
    n_per_group: int,
    mde_relative: float,
    alpha: float = 0.05,
) -> float:
    """给定样本量与 MDE，实际能达到的统计功效。"""
    p1 = baseline_rate
    p2 = baseline_rate * (1 + mde_relative)
    p_bar = (p1 + p2) / 2
    se_null = math.sqrt(p_bar * (1 - p_bar) * (2 / n_per_group))
    se_alt = math.sqrt(p1 * (1 - p1) / n_per_group + p2 * (1 - p2) / n_per_group)
    if se_alt == 0:
        return 1.0
    z_alpha = _z(1 - alpha / 2)
    z_beta = (abs(p2 - p1) - z_alpha * se_null) / se_alt
    return max(0.0, min(1.0, _ND.cdf(z_beta)))
