from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field
from typing import Any

from backend.database.connection import get_connection

"""实验配置：目标、组别、指标、周期。

一份实验配置是「这个实验到底在比什么」的书面约定，必须先于数据存在。
配置里的每一项都会直接影响结论可信度，因此都显式登记而不是靠默认值：

- ``primary_metric``  主指标：只有一个。多个主指标意味着事后挑一个好看的报，
  属于 p-hacking，必须在开跑前定死。
- ``guardrail_metrics`` 护栏指标：主指标涨了但护栏指标恶化（比如客单价塌了），
  不能全量。
- ``alpha`` / ``power`` / ``mde``  统计口径：显著性水平、统计功效、最小可检测效应。
- ``variants``  分组与流量比例。
- ``unit``  随机化单元（用户/设备/会话），默认 user。
- ``min_runtime_days`` 最短运行天数：防止「早上跑出显著结果就停」的窥视偏差。
"""

_VALID_UNITS = ("user", "device", "session")
_VALID_STATUS = ("draft", "running", "completed", "stopped")


@dataclass(frozen=True)
class Variant:
    """一个实验组。"""

    name: str
    weight: float = 0.5
    description: str = ""

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "Variant":
        return cls(
            name=str(raw["name"]),
            weight=float(raw.get("weight", 1.0)),
            description=str(raw.get("description", "")),
        )


@dataclass(frozen=True)
class ExperimentConfig:
    """实验配置。"""

    experiment_id: str
    name: str
    hypothesis: str
    status: str = "draft"
    start_date: str = ""
    end_date: str | None = None
    traffic_ratio: float = 1.0
    primary_metric: str = ""
    guardrail_metrics: tuple[str, ...] = ()
    variants: tuple[Variant, ...] = ()
    alpha: float = 0.05
    power: float = 0.8
    mde: float | None = None
    unit: str = "user"
    min_runtime_days: int = 7
    owner: str = "增长实验组"
    salt: str = ""
    notes: str = ""

    # ---- 校验 ----

    def validate(self) -> list[str]:
        """返回配置问题列表，空列表表示配置合法。"""
        problems: list[str] = []
        if not self.experiment_id:
            problems.append("缺少 experiment_id")
        if not self.hypothesis:
            problems.append("缺少假设：实验要验证的因果命题必须写清楚")
        if self.status not in _VALID_STATUS:
            problems.append(f"status 只能是 {'/'.join(_VALID_STATUS)}")
        if self.unit not in _VALID_UNITS:
            problems.append(f"unit 只能是 {'/'.join(_VALID_UNITS)}")
        if len(self.variants) < 2:
            problems.append("实验至少需要两个组别（含对照组）")
        names = [v.name for v in self.variants]
        if len(set(names)) != len(names):
            problems.append("组别名称不能重复")
        if self.variants and sum(v.weight for v in self.variants) <= 0:
            problems.append("组别权重之和必须大于 0")
        if not 0 < self.alpha < 1:
            problems.append("alpha 必须在 (0,1) 之间")
        if not 0 < self.power < 1:
            problems.append("power 必须在 (0,1) 之间")
        if self.mde is not None and self.mde <= 0:
            problems.append("MDE 必须为正数")
        if not self.primary_metric:
            problems.append("缺少主指标")
        if self.primary_metric in self.guardrail_metrics:
            problems.append("主指标不能同时是护栏指标")
        if self.start_date and self.end_date and self.start_date > self.end_date:
            problems.append("开始日期不能晚于结束日期")
        return problems

    @property
    def is_valid(self) -> bool:
        return not self.validate()

    @property
    def variant_weights(self) -> dict[str, float]:
        return {v.name: v.weight for v in self.variants}

    @property
    def control(self) -> str:
        """对照组名：优先取名为 control / 对照 的组，否则取第一个组。"""
        for v in self.variants:
            if v.name.lower() in ("control", "对照组", "base"):
                return v.name
        return self.variants[0].name if self.variants else "control"

    @property
    def treatment(self) -> str:
        """实验组名：对照组之外的第一个组。"""
        for v in self.variants:
            if v.name != self.control:
                return v.name
        return ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "experiment_id": self.experiment_id,
            "name": self.name,
            "hypothesis": self.hypothesis,
            "status": self.status,
            "start_date": self.start_date,
            "end_date": self.end_date,
            "traffic_ratio": self.traffic_ratio,
            "primary_metric": self.primary_metric,
            "guardrail_metrics": list(self.guardrail_metrics),
            "variants": [
                {"name": v.name, "weight": v.weight, "description": v.description}
                for v in self.variants
            ],
            "alpha": self.alpha,
            "power": self.power,
            "mde": self.mde,
            "unit": self.unit,
            "min_runtime_days": self.min_runtime_days,
            "owner": self.owner,
            "salt": self.salt,
            "notes": self.notes,
        }


def config_from_row(row: dict[str, Any]) -> ExperimentConfig:
    """从 experiments 表的一行构造配置。"""
    variants_raw = json.loads(row.get("variants_json") or "[]")
    guardrails_raw = json.loads(row.get("guardrail_metrics") or "[]")
    return ExperimentConfig(
        experiment_id=row["experiment_id"],
        name=row.get("name", ""),
        hypothesis=row.get("hypothesis", ""),
        status=row.get("status", "draft"),
        start_date=row.get("start_date", ""),
        end_date=row.get("end_date"),
        traffic_ratio=float(row.get("traffic_ratio", 1.0)),
        primary_metric=row.get("primary_metric", ""),
        guardrail_metrics=tuple(guardrails_raw),
        variants=tuple(Variant.from_dict(v) for v in variants_raw),
        alpha=float(row.get("alpha", 0.05)),
        power=float(row.get("power", 0.8)),
        mde=row.get("mde"),
        unit=row.get("unit", "user"),
        min_runtime_days=int(row.get("min_runtime_days", 7)),
        owner=row.get("owner", "增长实验组"),
        salt=row.get("salt", ""),
        notes=row.get("notes", ""),
    )


def load_config(experiment_id: str, conn: sqlite3.Connection | None = None) -> ExperimentConfig | None:
    """从数据库读取实验配置；不存在返回 None。"""
    own = conn is None
    conn = conn or get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM experiments WHERE experiment_id = ?", (experiment_id,)
        ).fetchone()
        return config_from_row(dict(row)) if row else None
    finally:
        if own:
            conn.close()


def list_configs(conn: sqlite3.Connection | None = None) -> list[ExperimentConfig]:
    """列出全部实验配置。"""
    own = conn is None
    conn = conn or get_connection()
    try:
        rows = conn.execute("SELECT * FROM experiments ORDER BY created_at DESC").fetchall()
        return [config_from_row(dict(r)) for r in rows]
    finally:
        if own:
            conn.close()


def save_config(config: ExperimentConfig, conn: sqlite3.Connection | None = None) -> str:
    """写入/更新实验配置，返回 experiment_id。"""
    problems = config.validate()
    if problems:
        raise ValueError("实验配置不合法：" + "；".join(problems))
    own = conn is None
    conn = conn or get_connection()
    try:
        conn.execute(
            "INSERT OR REPLACE INTO experiments (experiment_id, name, hypothesis, status, "
            "start_date, end_date, traffic_ratio, primary_metric, guardrail_metrics, alpha, power, "
            "mde, variants_json, owner, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, "
            "datetime('now'))",
            (
                config.experiment_id,
                config.name,
                config.hypothesis,
                config.status,
                config.start_date,
                config.end_date,
                config.traffic_ratio,
                config.primary_metric,
                json.dumps(list(config.guardrail_metrics), ensure_ascii=False),
                config.alpha,
                config.power,
                config.mde,
                json.dumps(
                    [
                        {"name": v.name, "weight": v.weight, "description": v.description}
                        for v in config.variants
                    ],
                    ensure_ascii=False,
                ),
                config.owner,
            ),
        )
        conn.commit()
        return config.experiment_id
    finally:
        if own:
            conn.close()
