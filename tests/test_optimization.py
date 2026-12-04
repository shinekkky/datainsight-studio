from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.api.main import app
from backend.database.connection import get_connection, init_db
from backend.optimization import cache_manager, context_manager, cost_tracker, router
from backend.optimization.model_pricing import PricingConfig, estimate_cost
from backend.optimization.prompt_compressor import (
    build_optimized_context,
    compress_context,
    estimate_tokens,
)


def setup_module(module) -> None:
    init_db()


# ---- 价格配置 ----

def test_pricing_estimates_from_config_and_marks_demo() -> None:
    result = estimate_cost("claude-opus-5", 1_000_000, 1_000_000)
    assert result["cost"] == pytest.approx(6.0)  # 1.0 input + 5.0 output
    assert result["demo"] is True
    assert result["price_source"]
    assert result["currency"] == "USD"


def test_pricing_unknown_model_uses_default_or_reports_missing(tmp_path: Path) -> None:
    config = PricingConfig.load(tmp_path / "missing.json")
    assert config.estimate("x", 10, 10)["cost"] is None
    assert config.estimate("x", 10, 10)["price_source"] == "missing"

    path = tmp_path / "pricing.json"
    path.write_text(
        json.dumps(
            {
                "currency": "CNY",
                "unit": "per_1m_tokens",
                "effective_date": "2026-01-01",
                "models": {},
                "default": {"input": 2, "output": 4, "source": "contract", "demo": False},
            }
        ),
        encoding="utf-8",
    )
    config = PricingConfig.load(path)
    result = config.estimate("unknown-model", 1_000_000, 1_000_000)
    assert result["cost"] == 6.0
    assert result["currency"] == "CNY"
    assert result["demo"] is False


# ---- 成本记录 ----

def test_cost_tracker_records_and_aggregates() -> None:
    cost_tracker.clear_calls()
    first = cost_tracker.record_call(
        trace_id="trace_cost_test",
        model="claude-opus-5",
        usage={"input_tokens": 1000, "output_tokens": 200, "cache_read_input_tokens": 300},
    )
    assert first["cost"] is not None
    cost_tracker.record_call(
        trace_id="trace_cost_test",
        model="unknown-model-with-default",
        usage={"input_tokens": 500, "output_tokens": 100},
    )
    report = cost_tracker.cost_report(days=30)
    assert report["calls"] == 2
    assert report["traces"] == 1
    assert report["input_tokens"] == 1500
    assert report["cache_read_tokens"] == 300
    assert report["avg_tokens_per_trace"] == 1800.0
    assert report["by_model"]
    assert report["pricing_note"]


def test_cost_tracker_counts_unknown_prices(tmp_path: Path) -> None:
    config = PricingConfig.load(tmp_path / "missing.json")
    cost_tracker.clear_calls()
    result = cost_tracker.record_call(
        trace_id="trace_unknown",
        model="no-price-model",
        usage={"input_tokens": 10, "output_tokens": 5},
        pricing=config,
    )
    assert result["cost"] is None
    report = cost_tracker.cost_report(days=30)
    assert report["unknown_price_calls"] == 1
    assert report["by_model"][0]["unknown_price_calls"] == 1


# ---- Prompt 压缩 ----

def test_prompt_compression_keeps_relevant_table_and_reports_savings() -> None:
    full = __import__("rag.knowledge", fromlist=["build_prompt_context"]).build_prompt_context(
        "最近 7 天 GMV 是多少？"
    )
    compressed = compress_context("最近 7 天 GMV 是多少？", full)
    assert compressed.compressed_chars < compressed.original_chars
    assert "daily_metrics" in compressed.kept_tables
    assert compressed.estimated_tokens_before >= compressed.estimated_tokens_after
    assert 0 < compressed.ratio <= 1
    assert "daily_metrics" in compressed.text
    # 非相关表只保留表名，不展开完整字段
    assert "ec_ads" in compressed.text or "ec_orders" in compressed.text


def test_prompt_context_uses_schema_cache_on_second_call() -> None:
    cache_manager.invalidate_all()
    first = build_optimized_context("最近 7 天 GMV 是多少？")
    second = build_optimized_context("最近 7 天 GMV 是多少？")
    assert first.schema_cache_hit is False
    assert second.schema_cache_hit is True
    assert second.text == first.text


def test_estimate_tokens_is_explicitly_heuristic() -> None:
    assert estimate_tokens("abcd") >= 1
    result = compress_context("GMV", "【数据库结构】\n表名：t\n字段：a")
    assert "估算" in result.to_dict()["note"]


# ---- 上下文裁剪 ----

def test_compact_rows_limits_rows_and_chars() -> None:
    rows = [{"id": i, "value": "x" * 50} for i in range(100)]
    sent, meta = context_manager.compact_rows(rows, max_rows=10, max_chars=1000)
    assert meta["original_rows"] == 100
    assert meta["sent_rows"] <= 10
    assert meta["omitted_rows"] >= 90
    assert meta["truncated"] is True

    text, meta2 = context_manager.tool_result_text(rows, max_rows=5)
    assert "只回传前" in text
    assert meta2["omitted_rows"] == 95


def test_trim_messages_keeps_first_question_and_recent_exchanges() -> None:
    messages = [{"role": "user", "content": "原始问题"}]
    for i in range(5):
        messages.append({"role": "assistant", "content": f"a{i}"})
        messages.append({"role": "user", "content": f"u{i}"})
    trimmed, meta = context_manager.trim_messages(messages, keep_exchanges=2)
    assert trimmed[0]["content"] == "原始问题"
    assert len(trimmed) == 5
    assert meta["dropped_messages"] == 6
    assert trimmed[-2]["content"] == "a4"


# ---- 查询缓存与失效 ----

def test_query_cache_hit_and_data_version_invalidation() -> None:
    cache_manager.invalidate_all()
    conn = get_connection()
    try:
        conn.execute("DROP TABLE IF EXISTS cache_probe")
        conn.execute("CREATE TABLE cache_probe (id INTEGER PRIMARY KEY, v TEXT)")
        conn.execute("INSERT INTO cache_probe (v) VALUES ('a')")
        conn.commit()
    finally:
        conn.close()

    sql = "SELECT * FROM cache_probe"
    assert cache_manager.get_query(sql, ()) is None
    cache_manager.put_query(sql, (), rows=[{"id": 1, "v": "a"}])
    hit = cache_manager.get_query(sql, ())
    assert hit is not None and hit["cached"] is True

    conn = get_connection()
    try:
        conn.execute("INSERT INTO cache_probe (v) VALUES ('b')")
        conn.commit()
    finally:
        conn.close()
    assert cache_manager.get_query(sql, ()) is None, "数据变化后缓存必须失效"

    conn = get_connection()
    try:
        conn.execute("DROP TABLE cache_probe")
        conn.commit()
    finally:
        conn.close()
    cache_manager.invalidate_all()


def test_cache_stats_separate_hits_and_misses() -> None:
    report = cache_manager.cache_report(days=1)
    assert "by_kind" in report
    assert "in_memory" in report
    assert "命中结果不计入模型 token 节省" in report["note"]


# ---- 模型调用策略 ----

def test_router_prefers_rules_for_known_questions() -> None:
    rule = router.route_question("哪个城市的 GMV 最高？")
    assert rule["strategy"] == "rule"
    assert rule["requires_llm"] is False

    llm = router.route_question("帮我看看昨天为什么退款率上升")
    assert llm["strategy"] == "llm"
    assert llm["requires_llm"] is True


# ---- API ----

def test_optimization_api_endpoints(monkeypatch) -> None:
    with TestClient(app) as client:
        auto = client.get("/api/sql-agent/auto?question=哪个城市的 GMV 最高？").json()
        assert auto["status"] == "ok"
        assert auto["optimization"]["routing"]["strategy"] == "rule"
        assert auto["trace_id"]

        # 规则未覆盖 + 无 key：明确返回 unsupported，而不是偷偷失败
        monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
        unsupported = client.get("/api/sql-agent/auto?question=分析一下退款率的季度趋势").json()
        assert unsupported["status"] == "unsupported"
        assert unsupported["optimization"]["routing"]["strategy"] == "llm"

        pricing = client.get("/api/cost/pricing").json()
        assert pricing["unit"] == "per_1m_tokens"
        assert pricing["models"]

        cost = client.get("/api/cost/report?days=30").json()
        assert "avg_tokens_per_trace" in cost
        assert "unknown_price_calls" in cost

        stats = client.get("/api/cache/stats").json()
        assert "by_kind" in stats
        assert client.post("/api/cache/clear").status_code == 200

        prompt = client.get("/api/optimization/prompt?question=最近 7 天 GMV 是多少？").json()
        assert prompt["optimized"]["compressed_chars"] <= prompt["baseline"]["chars"]
        assert prompt["estimated_token_saved"] >= 0


# ---- 最终收尾：真实 usage / 估算 / 价格版本 ----

def test_cost_report_separates_real_and_estimated_usage() -> None:
    cost_tracker.clear_calls()
    cost_tracker.record_call(
        trace_id="trace_usage",
        model="claude-opus-5",
        usage={"input_tokens": 1000, "output_tokens": 200, "cache_read_input_tokens": 300},
        usage_source="api",
    )
    cost_tracker.record_call(
        trace_id="trace_usage",
        model="claude-opus-5",
        usage={"input_tokens": 500, "output_tokens": 100, "cache_read_input_tokens": 0},
        usage_source="estimated",
    )
    report = cost_tracker.cost_report(days=30)
    assert report["model_call_count"] == 2
    assert report["total_input_tokens"] == 1500
    assert report["total_output_tokens"] == 300
    assert report["total_cache_read_tokens"] == 300
    assert report["usage_sources"] == {"api": 1, "estimated": 1}
    assert report["cache_hit_rate"] == pytest.approx(300 / 1800, abs=1e-4)
    assert report["pricing_version"]
    assert report["pricing_versions"]


def test_record_call_rejects_invalid_tokens() -> None:
    for usage in (
        {"input_tokens": -1},
        {"output_tokens": True},
        {"cache_read_input_tokens": float("nan")},
    ):
        with pytest.raises(ValueError):
            cost_tracker.record_call(
                trace_id="trace_bad", model="claude-opus-5", usage=usage
            )


def test_unknown_model_price_is_marked_as_default_source() -> None:
    result = estimate_cost("never-configured-model", 1_000_000, 0)
    # 当前配置显式提供 default 兜底；必须标记为 default，不能伪装成模型专属价格。
    assert result["used_default_price"] is True
    assert result["pricing_version"]
    assert result["price_source"]


def test_query_cache_key_separates_parameters() -> None:
    cache_manager.invalidate_all()
    sql = "SELECT ? AS x"
    cache_manager.put_query(sql, ("a",), rows=[{"x": "a"}])
    assert cache_manager.get_query(sql, ("a",)) is not None
    assert cache_manager.get_query(sql, ("b",)) is None
    cache_manager.invalidate_all()


def test_prompt_compression_tokens_are_labeled_estimated() -> None:
    result = compress_context("GMV", "【数据库结构】\n表名：t\n字段：a")
    payload = result.to_dict()
    assert "估算" in payload["note"]
    assert "estimated_tokens_before" in payload
    assert "estimated_tokens_after" in payload
