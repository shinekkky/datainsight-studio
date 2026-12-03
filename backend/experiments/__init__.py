"""A/B 实验模块：实验生命周期。

    experiment_config.py  实验配置（目标/组别/指标/周期）
    randomization.py      随机分流（用户级、稳定）
    sample_size.py        样本量估算
    srm_check.py          分流比例检查
    metric_analysis.py    指标分析（差异/p 值/置信区间/多重比较）
    guardrail.py          护栏指标
    experiment_report.py  实验报告与决策

分析顺序固定：配置校验 → SRM → 样本量 → 指标 → 护栏 → 决策 → 局限声明。
"""

from backend.experiments.experiment_config import (
    ExperimentConfig,
    Variant,
    config_from_row,
    list_configs,
    load_config,
    save_config,
)
from backend.experiments.experiment_report import (
    ANALYSIS_LIMITATIONS,
    build_report,
)
from backend.experiments.guardrail import (
    DEFAULT_RULES,
    GuardrailRule,
    evaluate_guardrail,
    evaluate_guardrails,
    guardrail_verdict,
)
from backend.experiments.metric_analysis import (
    MetricComparison,
    adjust_p_values,
    benjamini_hochberg,
    bonferroni,
    compare_means,
    compare_rates,
    variant_metric_summary,
)
from backend.experiments.randomization import (
    assign_many,
    assign_variant,
    bucket_of,
    traffic_bucket,
)
from backend.experiments.sample_size import (
    achievable_mde,
    estimate_duration,
    power_for_rate,
    required_sample_size_continuous,
    required_sample_size_rate,
)
from backend.experiments.srm_check import check_srm

__all__ = [
    "ANALYSIS_LIMITATIONS",
    "DEFAULT_RULES",
    "ExperimentConfig",
    "GuardrailRule",
    "MetricComparison",
    "Variant",
    "achievable_mde",
    "adjust_p_values",
    "assign_many",
    "assign_variant",
    "benjamini_hochberg",
    "bonferroni",
    "bucket_of",
    "build_report",
    "check_srm",
    "compare_means",
    "compare_rates",
    "config_from_row",
    "estimate_duration",
    "evaluate_guardrail",
    "evaluate_guardrails",
    "guardrail_verdict",
    "list_configs",
    "load_config",
    "power_for_rate",
    "required_sample_size_continuous",
    "required_sample_size_rate",
    "save_config",
    "traffic_bucket",
    "variant_metric_summary",
]
