from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

"""结果质量校验（模块一 · 第三道关）。

SQL 执行成功 ≠ 分析结果可信。这里检查「数据本身是否说得通」：

- 空结果 / 大量 NULL / NaN / Infinity：结论没有数据基础
- 数值越界：GMV 为负、CTR/CVR/占比不在 [0,1]、p 值不在 [0,1]
- 业务约束：漏斗下一层不能多于上一层、贡献度之和必须等于总变化、
  分群占比必须加总为 1、实验必须有 p 值与置信区间

校验器不修改结果，只产出结构化 checks。API 层把它附加到响应的
reliability 字段，前端可以选择展示「可信 / 需复核」，而不是悄悄吞掉问题。

注意两类「不是异常」的数值：
- relative_lift / 贡献额 / 变化量可以是任意实数（包括负数、>1）
- 百分比展示字段（*_pct / *_percent）按 0-100 判断，普通比率按 0-1 判断
"""

_CHECK_ORDER = {"error": 2, "warning": 1}

# 普通比率：区间 [0,1]。relative_lift 不在此列——相对变化可以 >100%。
_RATIO_KEYS = (
    "rate",
    "share",
    "ratio",
    "cvr",
    "ctr",
    "p_value",
    "rate_from_prev",
    "rate_from_top",
    "order_rate",
    "pay_fail_rate",
)
# 明确是百分数展示口径（0-100）。
_PERCENT_SUFFIXES = ("_pct", "_percent", "pct")

_NON_NEGATIVE_METRICS = {
    "gmv",
    "orders",
    "impressions",
    "clicks",
    "active_users",
    "revenue",
    "retention",
    "repurchase_rate",
}


@dataclass
class ResultCheck:
    name: str
    passed: bool
    message: str
    severity: str = "error"  # error | warning
    status: str | None = None  # pass | fail | insufficient_data | not_applicable
    details: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.status is None:
            self.status = "pass" if self.passed else "fail"

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "passed": self.passed,
            "status": self.status,
            "severity": self.severity,
            "message": self.message,
            "details": self.details,
        }


def _report(checks: list[ResultCheck]) -> dict[str, Any]:
    errors = [c for c in checks if not c.passed and c.severity == "error"]
    warnings = [c for c in checks if not c.passed and c.severity == "warning"]
    insufficient = [c for c in checks if c.status == "insufficient_data"]
    if errors:
        status = "failed"
    elif insufficient:
        status = "insufficient_data"
    elif warnings:
        status = "passed_with_warnings"
    else:
        status = "passed"
    return {
        "passed": not errors,
        "status": status,
        "checks": [c.to_dict() for c in checks],
        "error_count": len(errors),
        "warning_count": len(warnings),
        "insufficient_data_count": len(insufficient),
    }


def _numbers(rows: list[dict[str, Any]]) -> list[tuple[str, float]]:
    out: list[tuple[str, float]] = []
    for row in rows:
        for key, value in row.items():
            if isinstance(value, bool):
                continue
            if isinstance(value, (int, float)):
                out.append((str(key), float(value)))
    return out


def _is_p_value_key(key: str) -> bool:
    return "p_value" in key.lower()


def _is_relative_change_key(key: str) -> bool:
    lowered = key.lower()
    return any(
        token in lowered
        for token in (
            "relative",
            "lift",
            "change",
            "delta",
            "contribution",
            "diff",
            "growth",
            "increase",
            "decrease",
            "yoy",
            "mom",
        )
    )


def _percent_like(key: str) -> bool:
    lowered = key.lower()
    return any(lowered.endswith(s) for s in _PERCENT_SUFFIXES)


def _is_ratio_key(key: str) -> bool:
    lowered = key.lower()
    if _is_relative_change_key(lowered):
        return False
    # *_pct / *_percent 是百分数展示口径，按 0-100 校验。
    if _percent_like(lowered):
        return True
    return any(lowered == k or lowered.endswith(f"_{k}") for k in _RATIO_KEYS)


def _key_is_metric(key: str, metric_key: str) -> bool:
    """字段是否就是目标指标本身（避免把 change / delta 等负值误判）。"""
    lowered = key.lower()
    return lowered == metric_key or lowered.endswith(f"_{metric_key}") or lowered == f"total_{metric_key}"


def _non_finite(numbers: list[tuple[str, float]]) -> list[tuple[str, float]]:
    return [(k, v) for k, v in numbers if not math.isfinite(v)]


def validate_rows(
    rows: list[dict[str, Any]],
    *,
    metric_key: str | None = None,
    metric_unit: str | None = None,
    truncated: bool = False,
) -> dict[str, Any]:
    """校验一次 SQL 结果集。"""
    checks: list[ResultCheck] = []

    checks.append(
        ResultCheck(
            name="non_empty",
            passed=bool(rows),
            message="结果集非空" if rows else "查询返回 0 行，无法支撑结论",
            severity="error",
            status="pass" if rows else "fail",
            details={"row_count": len(rows)},
        )
    )
    if not rows:
        report = _report(checks)
        report["truncated"] = truncated
        return report

    numbers = _numbers(rows)
    total_cells = sum(len(r) for r in rows)
    null_cells = sum(1 for r in rows for v in r.values() if v is None)
    null_ratio = null_cells / total_cells if total_cells else 0.0
    checks.append(
        ResultCheck(
            name="null_ratio",
            passed=null_ratio <= 0.5,
            message=(
                f"NULL 占比 {null_ratio:.1%}"
                if null_ratio <= 0.5
                else f"NULL 占比过高（{null_ratio:.1%}），结果可能不可用"
            ),
            severity="error" if null_ratio > 0.8 else "warning",
            status="pass" if null_ratio <= 0.5 else "fail",
            details={"null_cells": null_cells, "total_cells": total_cells},
        )
    )

    bad_numbers = _non_finite(numbers)
    checks.append(
        ResultCheck(
            name="finite_numbers",
            passed=not bad_numbers,
            message=(
                "所有数值均为有限值"
                if not bad_numbers
                else f"结果含 NaN / Infinity：{bad_numbers[:3]}"
            ),
            severity="error",
            status="pass" if not bad_numbers else "fail",
            details={"values": bad_numbers[:5]} if bad_numbers else {},
        )
    )

    # 只检查目标指标本身的负值；change / delta / diff 允许负数。
    negative = [
        (k, v)
        for k, v in numbers
        if v < 0 and metric_key and _key_is_metric(k, metric_key)
    ]
    non_negative_metric = metric_key in _NON_NEGATIVE_METRICS
    checks.append(
        ResultCheck(
            name="non_negative",
            passed=not (negative and non_negative_metric),
            message=(
                "指标值均为非负"
                if not (negative and non_negative_metric)
                else f"指标 {metric_key} 出现负值：{negative[:3]}"
            ),
            severity="error",
            status="pass" if not (negative and non_negative_metric) else "fail",
            details={"negatives": negative[:5]} if negative else {},
        )
    )

    out_of_range: list[tuple[str, float]] = []
    for key, value in numbers:
        if not math.isfinite(value):
            continue
        if _is_p_value_key(key):
            if value < 0 or value > 1:
                out_of_range.append((key, value))
        elif _is_ratio_key(key):
            upper = 100.0 if _percent_like(key) else 1.0
            if value < 0 or value > upper:
                out_of_range.append((key, value))
        elif metric_unit == "%" and metric_key and _key_is_metric(key, metric_key):
            # 指标本身以百分数展示（如上传表里的 35.5 表示 35.5%）
            if value < 0 or value > 100:
                out_of_range.append((key, value))
    checks.append(
        ResultCheck(
            name="ratio_range",
            passed=not out_of_range,
            message=(
                "比率字段在合理区间"
                if not out_of_range
                else f"比率字段越界：{out_of_range[:3]}"
            ),
            severity="error",
            status="pass" if not out_of_range else "fail",
            details={"values": out_of_range[:5]} if out_of_range else {},
        )
    )

    checks.append(
        ResultCheck(
            name="not_truncated",
            passed=not truncated,
            message="结果未截断" if not truncated else "结果超过行数上限已截断，结论需改用聚合或 LIMIT",
            severity="warning",
            status="pass" if not truncated else "fail",
            details={"truncated": truncated},
        )
    )
    report = _report(checks)
    report["truncated"] = truncated
    return report


def _is_close(a: float, b: float, tol: float = 1e-6) -> bool:
    scale = max(abs(a), abs(b), 1.0)
    return abs(a - b) <= tol * scale


def _check_ratio_fields(value: Any, path: str = "") -> list[tuple[str, float]]:
    """递归找出非法比率字段；relative_lift / change 不参与区间限制。"""
    bad: list[tuple[str, float]] = []
    if isinstance(value, dict):
        for key, item in value.items():
            child = f"{path}.{key}" if path else str(key)
            if isinstance(item, (int, float)) and not isinstance(item, bool):
                number = float(item)
                if not math.isfinite(number):
                    bad.append((child, number))
                    continue
                if _is_relative_change_key(str(key)):
                    continue
                if _is_p_value_key(str(key)):
                    if number < 0 or number > 1:
                        bad.append((child, number))
                elif _is_ratio_key(str(key)):
                    upper = 100.0 if _percent_like(str(key)) else 1.0
                    if number < 0 or number > upper:
                        bad.append((child, number))
            else:
                bad.extend(_check_ratio_fields(item, child))
    elif isinstance(value, list):
        for i, item in enumerate(value):
            bad.extend(_check_ratio_fields(item, f"{path}[{i}]"))
    return bad


def _check_funnel(result: dict[str, Any]) -> list[ResultCheck]:
    stages = result.get("stages")
    if not isinstance(stages, list) or not stages:
        return [
            ResultCheck(
                name="funnel_monotonic",
                passed=False,
                message="漏斗缺少 stages 数据，无法校验单调性",
                severity="error",
                status="insufficient_data",
                details={"stage_count": 0},
            )
        ]
    values = [float(s.get("value") or 0) for s in stages]
    finite = all(math.isfinite(v) for v in values)
    monotonic = finite and all(a >= b for a, b in zip(values, values[1:]))
    return [
        ResultCheck(
            name="funnel_monotonic",
            passed=monotonic,
            message=(
                "漏斗各层人数单调不增" if monotonic else "漏斗某层人数多于上一层或含非法数值"
            ),
            severity="error",
            status="pass" if monotonic else "fail",
            details={"values": values},
        )
    ]


def _check_contribution(result: dict[str, Any]) -> list[ResultCheck]:
    checks: list[ResultCheck] = []
    change = result.get("change") or {}
    if isinstance(change, dict) and "absolute" in change:
        total = float(change.get("absolute") or 0)
        for key in ("city_contributions", "category_contributions"):
            items = result.get(key) or []
            if not items:
                continue
            summed = sum(float(i.get("change") or 0) for i in items)
            ok = _is_close(summed, total)
            checks.append(
                ResultCheck(
                    name=f"contribution_conservation:{key}",
                    passed=ok,
                    message=(
                        f"{key} 贡献额之和 = 总变化"
                        if ok
                        else f"{key} 贡献额之和 {summed:.4f} ≠ 总变化 {total:.4f}"
                    ),
                    severity="error",
                    status="pass" if ok else "fail",
                    details={"sum": summed, "total": total},
                )
            )
    elif "total_change" in result:
        total = float(result.get("total_change") or 0)
        rows = result.get("rows") or []
        summed = sum(float(r.get("change") or 0) for r in rows)
        ok = _is_close(summed, total)
        checks.append(
            ResultCheck(
                name="contribution_conservation",
                passed=ok,
                message=(
                    "各维度变化之和 = 总变化"
                    if ok
                    else f"各维度变化之和 {summed:.4f} ≠ 总变化 {total:.4f}"
                ),
                severity="error",
                status="pass" if ok else "fail",
                details={"sum": summed, "total": total},
            )
        )
    return checks


def _check_experiment(result: dict[str, Any]) -> list[ResultCheck]:
    checks: list[ResultCheck] = []
    stat = result.get("statistical_test")
    if not isinstance(stat, dict):
        checks.append(
            ResultCheck(
                name="p_value_range",
                passed=False,
                message="缺少统计检验结果（statistical_test），不能判断显著性",
                severity="warning",
                status="insufficient_data",
            )
        )
    else:
        p = stat.get("p_value")
        if not isinstance(p, (int, float)) or not math.isfinite(float(p)):
            checks.append(
                ResultCheck(
                    name="p_value_range",
                    passed=False,
                    message="缺少有效 p 值，显著性结论不可用",
                    severity="warning",
                    status="insufficient_data",
                )
            )
        else:
            ok = 0.0 <= float(p) <= 1.0
            checks.append(
                ResultCheck(
                    name="p_value_range",
                    passed=ok,
                    message=f"p 值 {p} 在 [0,1] 内" if ok else f"p 值越界：{p}",
                    severity="error",
                    status="pass" if ok else "fail",
                )
            )

    srm = result.get("srm")
    if not isinstance(srm, dict):
        checks.append(
            ResultCheck(
                name="srm_p_value_range",
                passed=False,
                message="缺少 SRM 分流检查",
                severity="warning",
                status="insufficient_data",
            )
        )
    else:
        sp = srm.get("p_value")
        if not isinstance(sp, (int, float)) or not math.isfinite(float(sp)):
            checks.append(
                ResultCheck(
                    name="srm_p_value_range",
                    passed=False,
                    message="缺少有效 SRM p 值",
                    severity="warning",
                    status="insufficient_data",
                )
            )
        else:
            ok = 0.0 <= float(sp) <= 1.0
            checks.append(
                ResultCheck(
                    name="srm_p_value_range",
                    passed=ok,
                    message="SRM p 值在 [0,1] 内" if ok else f"SRM p 值越界：{sp}",
                    severity="error",
                    status="pass" if ok else "fail",
                )
            )

    ci = result.get("confidence_interval")
    if isinstance(ci, dict) and isinstance(ci.get("low"), (int, float)) and isinstance(
        ci.get("high"), (int, float)
    ):
        low, high = float(ci["low"]), float(ci["high"])
        ok = math.isfinite(low) and math.isfinite(high) and low <= high
        checks.append(
            ResultCheck(
                name="confidence_interval_range",
                passed=ok,
                message="置信区间下界 ≤ 上界" if ok else "置信区间非法（下界 > 上界或含 NaN）",
                severity="error",
                status="pass" if ok else "fail",
                details={"low": low, "high": high},
            )
        )
    else:
        checks.append(
            ResultCheck(
                name="confidence_interval_range",
                passed=False,
                message="缺少置信区间，不能判断效应稳定性",
                severity="warning",
                status="insufficient_data",
            )
        )
    return checks


def _check_segments(result: dict[str, Any]) -> list[ResultCheck]:
    checks: list[ResultCheck] = []
    segments = result.get("segments")
    if not isinstance(segments, list) or not segments:
        return [
            ResultCheck(
                name="segment_share_sum",
                passed=True,
                message="没有分层数据，占比校验不适用",
                severity="warning",
                status="not_applicable",
            )
        ]
    shares = []
    for s in segments:
        if not isinstance(s, dict):
            continue
        value = s.get("gmv_share", s.get("share"))
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            shares.append(float(value))
    if not shares:
        checks.append(
            ResultCheck(
                name="segment_share_sum",
                passed=False,
                message="分层结果缺少占比字段，无法校验加总是否为 1",
                severity="error",
                status="insufficient_data",
            )
        )
    else:
        total = sum(shares)
        ok = math.isfinite(total) and _is_close(total, 1.0, tol=1e-3)
        checks.append(
            ResultCheck(
                name="segment_share_sum",
                passed=ok,
                message=(
                    "分层占比加总为 100%"
                    if ok
                    else f"分层占比加总为 {total:.4f}，不等于 1"
                ),
                severity="error",
                status="pass" if ok else "fail",
            )
        )
    return checks


def validate_analysis_result(kind: str, result: dict[str, Any]) -> dict[str, Any]:
    """按分析类型做业务约束校验；未知类型只做通用比率区间检查。"""
    checks: list[ResultCheck] = []
    bad_ratios = _check_ratio_fields(result)
    checks.append(
        ResultCheck(
            name="ratio_fields_range",
            passed=not bad_ratios,
            message=(
                "比率字段均在合理范围"
                if not bad_ratios
                else f"比率字段越界：{bad_ratios[:3]}"
            ),
            severity="error",
            status="pass" if not bad_ratios else "fail",
            details={"values": bad_ratios[:5]} if bad_ratios else {},
        )
    )

    if kind == "funnel":
        checks.extend(_check_funnel(result))
    elif kind in {"anomaly", "dimension"}:
        checks.extend(_check_contribution(result))
    elif kind == "ab_experiment":
        checks.extend(_check_experiment(result))
    elif kind == "segmentation":
        checks.extend(_check_segments(result))
    else:
        checks.extend(_check_contribution(result))

    return _report(checks)
