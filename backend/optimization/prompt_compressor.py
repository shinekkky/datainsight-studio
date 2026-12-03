from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Any

from backend.optimization import cache_manager
from rag.knowledge import build_prompt_context

"""Prompt 压缩（模块三 · 优化一）。

原始做法：把全部表结构、全部术语、全部指标口径塞进 system prompt。
问题：上传表越多，prompt 越大，成本越高，模型被无关信息干扰的概率也越高。

压缩做法：
1. 先用指标中心匹配问题涉及的指标，拿到指标的数据源表；
2. 对 schema 按「表名 / 字段 / 显示名是否出现在问题中」打分，只保留相关表；
3. 未选中的表只保留表名清单，明确告诉模型「还有这些表」，而不是假装不存在；
4. 业务术语与指标口径本来就只注入命中的条目，保持不变；
5. 总长度超过预算时，先丢低分表，再硬截断并留下说明。

压缩是可解释的：返回保留了哪些表、丢了哪些表、字符前后对比与估算 token。
token 用字符数 / 2 估算（中英混合），明确标注是估算值，不冒充 tokenizer 结果。
"""

_SECTION_DB = "【数据库结构】"
_SECTION_GLOSSARY = "【业务术语】"
_SECTION_METRIC = "【指标口径】"
_CHARS_PER_TOKEN = 2.0


@dataclass
class CompressionResult:
    text: str
    original_chars: int
    compressed_chars: int
    kept_tables: list[str] = field(default_factory=list)
    dropped_tables: list[str] = field(default_factory=list)
    estimated_tokens_before: int = 0
    estimated_tokens_after: int = 0
    schema_cache_hit: bool = False
    note: str = ""

    @property
    def ratio(self) -> float:
        if not self.original_chars:
            return 0.0
        return round(self.compressed_chars / self.original_chars, 4)

    def to_dict(self) -> dict[str, Any]:
        return {
            "original_chars": self.original_chars,
            "compressed_chars": self.compressed_chars,
            "ratio": self.ratio,
            "estimated_tokens_before": self.estimated_tokens_before,
            "estimated_tokens_after": self.estimated_tokens_after,
            "kept_tables": self.kept_tables,
            "dropped_tables": self.dropped_tables,
            "schema_cache_hit": self.schema_cache_hit,
            "note": self.note or "token 为字符数 / 2 的估算值，不是 tokenizer 实测。",
        }


def estimate_tokens(text: str) -> int:
    return max(1, int(math.ceil(len(text or "") / _CHARS_PER_TOKEN)))


def _split_sections(context: str) -> dict[str, str]:
    sections: dict[str, list[str]] = {"db": [], "glossary": [], "metric": [], "other": []}
    current = "other"
    for line in (context or "").splitlines():
        if line.strip() == _SECTION_DB:
            current = "db"
            continue
        if line.strip() == _SECTION_GLOSSARY:
            current = "glossary"
            continue
        if line.strip() == _SECTION_METRIC:
            current = "metric"
            continue
        sections[current].append(line)
    return {key: "\n".join(lines).strip() for key, lines in sections.items()}


def _split_table_blocks(schema_text: str) -> list[dict[str, Any]]:
    blocks: list[dict[str, Any]] = []
    current: list[str] = []
    for line in (schema_text or "").splitlines():
        if line.startswith("表名：") and current:
            blocks.append(_table_block(current))
            current = [line]
        else:
            current.append(line)
    if current:
        blocks.append(_table_block(current))
    return [b for b in blocks if b["name"]]


def _table_block(lines: list[str]) -> dict[str, Any]:
    first = lines[0] if lines else ""
    name_match = re.match(r"表名：([^\s　（(]+)", first)
    name = name_match.group(1) if name_match else ""
    display_match = re.search(r"显示名：([^\s　]+)", first)
    columns: list[str] = []
    for line in lines:
        if line.startswith("字段："):
            columns = [
                c.strip().split()[0]
                for c in line[len("字段：") :].split(",")
                if c.strip()
            ]
    return {
        "name": name,
        "display": display_match.group(1) if display_match else "",
        "columns": columns,
        "text": "\n".join(lines).strip(),
    }


def _score_table(block: dict[str, Any], question: str, metric_tables: set[str]) -> int:
    q = (question or "").lower()
    score = 0
    if block["name"].lower() in q:
        score += 4
    if block["display"] and block["display"] in question:
        score += 3
    if block["name"] in metric_tables:
        score += 3
    for column in block["columns"]:
        if column.lower() in q:
            score += 2
    return score


def _metric_tables(question: str) -> set[str]:
    try:
        from backend.analysis.metrics_catalog import matched_metrics

        names: set[str] = set()
        for metric in matched_metrics(question, limit=4):
            source = str(metric.get("source") or "")
            # 数据源里常写「daily_metrics（派生）」或「user_orders / users」
            names.update(re.findall(r"[A-Za-z_][\w]*", source))
        return names
    except Exception:  # noqa: BLE001
        return set()


def compress_context(
    question: str,
    context: str,
    *,
    max_tables: int = 4,
    max_chars: int = 2200,
) -> CompressionResult:
    sections = _split_sections(context)
    blocks = _split_table_blocks(sections.get("db", ""))
    metric_tables = _metric_tables(question)

    scored = [
        (_score_table(block, question, metric_tables), index, block)
        for index, block in enumerate(blocks)
    ]
    scored.sort(key=lambda x: (-x[0], x[1]))
    keep_count = min(max_tables, len(scored))

    # 有相关表时只保留相关表；全都无关时保留前 max_tables，避免把上下文清空
    positive = [item for item in scored if item[0] > 0]
    chosen = scored[:keep_count] if positive else scored[: min(2, keep_count)]
    chosen.sort(key=lambda x: x[1])
    dropped = [block for _, index, block in scored if index not in {i for _, i, _ in chosen}]

    schema_lines = [block["text"] for _, _, block in chosen]
    if dropped:
        names = "、".join(block["name"] for block in dropped)
        schema_lines.append(f"其他可用表：{names}（未展开字段；如问题涉及请明确提问）")

    parts = [_SECTION_DB, "\n\n".join(schema_lines)]
    if sections.get("glossary"):
        parts += ["", _SECTION_GLOSSARY, sections["glossary"]]
    if sections.get("metric"):
        parts += ["", _SECTION_METRIC, sections["metric"]]
    text = "\n".join(parts).strip()

    note = ""
    if len(text) > max_chars:
        text = text[: max_chars - 30].rstrip() + "\n…（上下文已按预算截断）"
        note = f"压缩后仍超过 {max_chars} 字符，已截断。"

    return CompressionResult(
        text=text,
        original_chars=len(context or ""),
        compressed_chars=len(text),
        kept_tables=[block["name"] for _, _, block in chosen],
        dropped_tables=[block["name"] for block in dropped],
        estimated_tokens_before=estimate_tokens(context or ""),
        estimated_tokens_after=estimate_tokens(text),
        note=note,
    )


def build_optimized_context(
    question: str,
    *,
    max_tables: int = 4,
    max_chars: int = 2200,
) -> CompressionResult:
    """带 Schema Cache 的压缩上下文构建。"""
    raw, hit = cache_manager.get_or_build_schema(
        f"prompt::{question}", lambda: build_prompt_context(question)
    )
    result = compress_context(question, str(raw), max_tables=max_tables, max_chars=max_chars)
    result.schema_cache_hit = hit
    return result


def build_full_context(question: str) -> str:
    """基线版本：不压缩的完整上下文（用于对照实验）。"""
    return build_prompt_context(question)
