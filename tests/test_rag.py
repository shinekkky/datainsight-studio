from __future__ import annotations

from rag.knowledge import build_prompt_context, retrieve_context


def test_retrieve_matches_relevant_terms() -> None:
    ctx = retrieve_context("最近天津哪个品类的 GMV 最高？")
    terms = [e["term"] for e in ctx["glossary"]]
    # GMV、品类、城市、最高 都应该命中
    assert "GMV" in terms
    assert "品类" in terms
    assert "城市" in terms
    assert "最高" in terms


def test_retrieve_skips_irrelevant_question() -> None:
    ctx = retrieve_context("你好呀")
    assert ctx["glossary"] == []


def test_schema_always_in_context() -> None:
    # 单表必备：表结构总在上下文里，无论问题是什么
    ctx = retrieve_context("随便问点啥")
    assert "daily_metrics" in ctx["schema"]
    assert "category" in ctx["schema"]


def test_prompt_context_contains_both_sections() -> None:
    text = build_prompt_context("哪个品类的曝光最高？")
    assert "【数据库结构】" in text
    assert "【业务术语】" in text
    assert "曝光" in text  # 命中的术语


def test_each_glossary_entry_has_required_fields() -> None:
    ctx = retrieve_context("GMV")
    for entry in ctx["glossary"]:
        assert "term" in entry and entry["term"]
        assert "definition" in entry and entry["definition"]
        assert "keywords" in entry and entry["keywords"]
