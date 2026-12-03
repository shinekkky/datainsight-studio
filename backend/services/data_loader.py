from __future__ import annotations

import csv
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

"""CSV 数据加载（电商演示数据）。

安全与质量约束：
- 路径白名单：只允许 data/raw 下的 .csv 文件，拒绝绝对路径、`..` 穿越；
- 数值列出现非法值 / NaN / Infinity 时记为 None，并计入诊断，不静默变成 0；
- 必需字段缺失直接报错；
- 主键重复、空值数量写入诊断摘要，供数据质量页面展示。

这里不引入 Spark/Flink：演示数据是静态 CSV，标准库足够。
"""

ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = (ROOT_DIR / "data" / "raw").resolve()


@dataclass(frozen=True)
class DataBundle:
    products: list[dict[str, Any]]
    orders: list[dict[str, Any]]
    traffic: list[dict[str, Any]]
    ads: list[dict[str, Any]]
    reviews: list[dict[str, Any]]


@dataclass
class CsvDiagnostics:
    name: str
    row_count: int = 0
    null_cells: int = 0
    invalid_numeric: int = 0
    duplicate_keys: int = 0
    missing_fields: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "row_count": self.row_count,
            "null_cells": self.null_cells,
            "invalid_numeric": self.invalid_numeric,
            "duplicate_keys": self.duplicate_keys,
            "missing_fields": self.missing_fields,
            "errors": self.errors,
            "ok": not self.missing_fields and not self.errors,
        }


NUMERIC_FIELDS = {
    "cost_price",
    "sale_price",
    "stock",
    "safety_stock",
    "lead_time_days",
    "quantity",
    "revenue",
    "refund_amount",
    "impressions",
    "clicks",
    "conversions",
    "spend",
    "revenue_from_ads",
    "rating",
}

REQUIRED_FIELDS: dict[str, tuple[str, ...]] = {
    "products.csv": ("product_id", "product_name", "cost_price", "sale_price"),
    "orders.csv": ("order_id", "product_id", "quantity", "revenue"),
    "traffic.csv": ("product_id", "impressions", "clicks"),
    "ads.csv": ("campaign_id", "product_id", "spend"),
    "reviews.csv": ("review_id", "product_id", "rating"),
}

PRIMARY_KEYS: dict[str, str] = {
    "products.csv": "product_id",
    "orders.csv": "order_id",
    "ads.csv": "campaign_id",
    "reviews.csv": "review_id",
}


def _resolve_csv(name: str) -> Path:
    """把文件名限制在 DATA_DIR 内，阻止路径穿越与任意文件读取。"""
    if not name or Path(name).name != name or name.startswith(("~", "/", "\\")):
        raise ValueError(f"非法数据文件名：{name!r}")
    if not name.lower().endswith(".csv"):
        raise ValueError("只允许读取 .csv 文件")
    path = (DATA_DIR / name).resolve()
    try:
        path.relative_to(DATA_DIR)
    except ValueError as exc:
        raise ValueError(f"文件不在数据目录白名单内：{name}") from exc
    if not path.is_file():
        raise FileNotFoundError(f"数据文件不存在：{name}")
    return path


def _coerce_value(key: str, value: str, diag: CsvDiagnostics) -> Any:
    value = (value or "").strip()
    if key in NUMERIC_FIELDS:
        if value == "":
            diag.null_cells += 1
            return None
        try:
            number = float(value)
        except ValueError:
            diag.invalid_numeric += 1
            return None
        if not math.isfinite(number):
            diag.invalid_numeric += 1
            return None
        return int(number) if number.is_integer() else number
    if value == "":
        diag.null_cells += 1
    return value


def read_csv_with_diagnostics(name: str) -> tuple[list[dict[str, Any]], CsvDiagnostics]:
    """读取单个 CSV，同时返回数据质量诊断。"""
    path = _resolve_csv(name)
    diag = CsvDiagnostics(name=name)
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as file:
            reader = csv.DictReader(file)
            fieldnames = list(reader.fieldnames or [])
            required = REQUIRED_FIELDS.get(name, ())
            diag.missing_fields = [col for col in required if col not in fieldnames]
            if diag.missing_fields:
                diag.errors.append(f"缺少必需字段：{', '.join(diag.missing_fields)}")
                return [], diag
            rows: list[dict[str, Any]] = []
            for row in reader:
                rows.append({key: _coerce_value(key, value, diag) for key, value in row.items()})
    except UnicodeDecodeError as exc:
        raise ValueError(f"CSV 编码不是有效 UTF-8：{name}") from exc
    diag.row_count = len(rows)

    key = PRIMARY_KEYS.get(name)
    if key:
        seen: set[Any] = set()
        for row in rows:
            value = row.get(key)
            if value in (None, ""):
                continue
            if value in seen:
                diag.duplicate_keys += 1
                diag.errors.append(f"主键 {key} 存在重复值：{value}")
            seen.add(value)
    return rows, diag


def read_csv(name: str) -> list[dict[str, Any]]:
    """兼容入口：只返回行数据；诊断信息用 read_csv_with_diagnostics。"""
    rows, diag = read_csv_with_diagnostics(name)
    if diag.errors:
        # 必需字段缺失 / 主键重复都属于结构性问题，不能带着错误继续加载。
        raise ValueError("；".join(diag.errors))
    return rows


def load_data_with_report() -> tuple[DataBundle, list[dict[str, Any]]]:
    """加载全部演示数据，并返回逐文件质量摘要。"""
    names = ("products.csv", "orders.csv", "traffic.csv", "ads.csv", "reviews.csv")
    loaded: dict[str, list[dict[str, Any]]] = {}
    diagnostics: list[dict[str, Any]] = []
    for name in names:
        rows, diag = read_csv_with_diagnostics(name)
        loaded[name] = rows
        diagnostics.append(diag.to_dict())
    bundle = DataBundle(
        products=loaded["products.csv"],
        orders=loaded["orders.csv"],
        traffic=loaded["traffic.csv"],
        ads=loaded["ads.csv"],
        reviews=loaded["reviews.csv"],
    )
    return bundle, diagnostics


def load_data() -> DataBundle:
    return load_data_with_report()[0]
