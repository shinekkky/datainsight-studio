from __future__ import annotations

import json
import math
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

"""模型价格配置与成本估算（模块三 · 3.1）。

成本数字必须可追溯：
- 价格写在配置文件里，而不是散落在代码常量中；
- 每条价格带 source 与 effective_date；
- 明确标注 demo（演示价格），避免把示例数字当成供应商真实报价；
- 找不到价格时返回 cost=None，而不是用默认值悄悄算一个数字。

配置文件默认 `config/model_pricing.json`，可用环境变量 DI_MODEL_PRICING 覆盖。
"""

ROOT_DIR = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG_PATH = ROOT_DIR / "config" / "model_pricing.json"


@dataclass
class PriceEntry:
    input: float | None
    output: float | None
    cache_read: float | None = None
    source: str = "unknown"
    demo: bool = False
    effective_date: str | None = None

    @property
    def complete(self) -> bool:
        return self.input is not None and self.output is not None

    def to_dict(self) -> dict[str, Any]:
        return {
            "input": self.input,
            "output": self.output,
            "cache_read": self.cache_read,
            "source": self.source,
            "demo": self.demo,
            "effective_date": self.effective_date,
        }


@dataclass
class PricingConfig:
    currency: str
    unit: str
    effective_date: str | None
    note: str
    models: dict[str, PriceEntry]
    default: PriceEntry | None
    path: str

    @classmethod
    def load(cls, path: str | Path | None = None) -> "PricingConfig":
        config_path = Path(
            path or os.environ.get("DI_MODEL_PRICING") or DEFAULT_CONFIG_PATH
        )
        if not config_path.exists():
            return cls(
                currency="USD",
                unit="per_1m_tokens",
                effective_date=None,
                note="未找到价格配置文件；成本显示为未知。",
                models={},
                default=None,
                path=str(config_path),
            )
        raw = json.loads(config_path.read_text(encoding="utf-8"))
        models = {
            str(name): _entry(data, raw.get("effective_date"))
            for name, data in (raw.get("models") or {}).items()
        }
        default = _entry(raw["default"], raw.get("effective_date")) if raw.get("default") else None
        return cls(
            currency=raw.get("currency", "USD"),
            unit=raw.get("unit", "per_1m_tokens"),
            effective_date=raw.get("effective_date"),
            note=raw.get("note", ""),
            models=models,
            default=default,
            path=str(config_path),
        )

    def price_for(self, model: str | None) -> PriceEntry | None:
        if model and model in self.models:
            return self.models[model]
        if model:
            # 中转常带后缀（如 claude-opus-5-20260101），按最长前缀匹配
            for name in sorted(self.models, key=len, reverse=True):
                if model.startswith(name):
                    return self.models[name]
        return self.default

    @property
    def pricing_version(self) -> str:
        return self.effective_date or f"config:{Path(self.path).name}"

    def estimate(
        self,
        model: str | None,
        input_tokens: int,
        output_tokens: int,
        cache_read_tokens: int = 0,
    ) -> dict[str, Any]:
        entry = self.price_for(model)
        if entry is None or not entry.complete:
            return {
                "cost": None,
                "currency": self.currency,
                "price_source": "missing",
                "demo": False,
                "pricing_version": self.pricing_version,
                "used_default_price": False,
                "reason": f"模型 {model or '(unknown)'} 未配置价格",
            }
        used_default = bool(
            self.default is not None
            and entry is self.default
            and (not model or model not in self.models)
        )
        cost = (
            input_tokens / 1_000_000 * float(entry.input)
            + output_tokens / 1_000_000 * float(entry.output)
            + cache_read_tokens / 1_000_000 * float(entry.cache_read or 0)
        )
        return {
            "cost": round(cost, 8),
            "currency": self.currency,
            "price_source": entry.source,
            "demo": entry.demo,
            "unit": self.unit,
            "effective_date": entry.effective_date or self.effective_date,
            "pricing_version": self.pricing_version,
            "used_default_price": used_default,
            "reason": "",
        }


def _entry(data: dict[str, Any], effective_date: str | None) -> PriceEntry:
    def _num(value: Any) -> float | None:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return None
        number = float(value)
        if not math.isfinite(number) or number < 0:
            return None
        return number

    return PriceEntry(
        input=_num(data.get("input")),
        output=_num(data.get("output")),
        cache_read=_num(data.get("cache_read")),
        source=str(data.get("source") or "config"),
        demo=bool(data.get("demo")),
        effective_date=data.get("effective_date") or effective_date,
    )


def load_pricing(path: str | Path | None = None) -> PricingConfig:
    return PricingConfig.load(path)


def estimate_cost(
    model: str | None,
    input_tokens: int,
    output_tokens: int,
    cache_read_tokens: int = 0,
    *,
    config: PricingConfig | None = None,
) -> dict[str, Any]:
    return (config or load_pricing()).estimate(
        model, input_tokens, output_tokens, cache_read_tokens
    )
