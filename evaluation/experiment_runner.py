from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any

# Windows 控制台默认 GBK，¥ 等字符会触发编码错误，强制 UTF-8
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# 让脚本在任意目录下都能 import backend / evaluation
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.database.connection import init_db
from backend.optimization import cache_manager, context_manager, router
from backend.optimization.prompt_compressor import (
    build_full_context,
    build_optimized_context,
    compress_context,
    estimate_tokens,
)
from backend.tools.sql_executor import run_query
from backend.validators.evidence_validator import EvidenceStore, EvidenceValidator
from backend.validators.result_validator import validate_rows
from backend.validators.sql_validator import validate_sql
from evaluation.benchmark import (
    load_benchmark,
    run_oracle_suite,
    run_v1_suite,
)

"""对照实验运行器（模块三 3.3 / 模块四 5.3）。

两个实验都是真实运行的，不预写结论：

1. optimization —— Prompt 压缩 + Schema Cache + Query Cache 的离线对照。
   不调用模型，token 用「字符数 / 2」估算（明确标注）；缓存命中与未命中
   分开统计。

2. guardrail_ab —— 基线 Agent（只有执行，没有语义/结果/证据校验）vs
   增强 Agent（三层校验 + 证据约束）在注入故障上的检出率，以及在 60 条
   合法用例上的误报率。

结果写入 evals/results/*.json，包含逐 case 原始记录，便于复核。
"""

RESULTS_DIR = Path(__file__).resolve().parents[1] / "evals" / "results"


def _save(name: str, payload: dict[str, Any]) -> Path:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    payload = dict(payload)
    payload["generated_at"] = datetime.now().isoformat(timespec="seconds")
    path = RESULTS_DIR / f"{name}.json"
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def run_optimization_experiment(
    limit: int | None = None, *, save: bool = True
) -> dict[str, Any]:
    """同一组问题，对比「完整上下文」与「压缩 + 缓存」的 token 与命中。"""
    cases = load_benchmark()["cases"][: limit or None]
    cache_manager.invalidate_all()
    rows: list[dict[str, Any]] = []
    started = time.perf_counter()

    for case in cases:
        full = build_full_context(case["question"])
        baseline_tokens = estimate_tokens(full)
        compressed = compress_context(case["question"], full)

        # Schema Cache：连续两次构建，第二次应命中
        first = build_optimized_context(case["question"])
        second = build_optimized_context(case["question"])

        # Query Cache：第一次未命中并回填，第二次应命中
        sql = case["expected_sql"]
        first_value = cache_manager.get_query(sql, ())
        first_hit = first_value is not None
        if first_value is None:
            result = run_query(sql)
            tool_rows = result.rows
            truncated = result.truncated
            cache_manager.put_query(sql, (), rows=tool_rows, truncated=truncated)
        else:
            tool_rows = first_value.get("rows") or []
            truncated = bool(first_value.get("truncated"))
        second_hit = cache_manager.get_query(sql, ()) is not None

        # 工具结果也是上下文成本：完整 JSON vs 裁剪后 JSON
        tool_full_text = json.dumps(tool_rows, ensure_ascii=False)
        tool_compact_text, tool_meta = context_manager.tool_result_text(tool_rows)
        system_full = baseline_tokens
        system_compact = compressed.estimated_tokens_after
        tool_full = estimate_tokens(tool_full_text)
        tool_compact = estimate_tokens(tool_compact_text)
        baseline_case = system_full + tool_full
        v1_case = system_compact + tool_full
        v2_case = system_compact + tool_compact
        route = router.route_question(case["question"])

        rows.append(
            {
                "case_id": case["id"],
                "category": case["category"],
                "question": case["question"],
                "baseline_chars": len(full),
                "baseline_tokens_est": baseline_tokens,
                "compressed_chars": compressed.compressed_chars,
                "compressed_tokens_est": compressed.estimated_tokens_after,
                "saved_tokens_est": baseline_tokens - compressed.estimated_tokens_after,
                "tool_full_tokens_est": tool_full,
                "tool_compact_tokens_est": tool_compact,
                "tool_rows_original": tool_meta["original_rows"],
                "tool_rows_sent": tool_meta["sent_rows"],
                "baseline_total_tokens_est": baseline_case,
                "v1_total_tokens_est": v1_case,
                "v2_total_tokens_est": v2_case,
                "routing": route["strategy"],
                "kept_tables": compressed.kept_tables,
                "dropped_tables": compressed.dropped_tables,
                "schema_cache_first_hit": first.schema_cache_hit,
                "schema_cache_second_hit": second.schema_cache_hit,
                "query_cache_first_hit": first_hit,
                "query_cache_second_hit": second_hit,
            }
        )

    baseline_total = sum(r["baseline_tokens_est"] for r in rows)
    compressed_total = sum(r["compressed_tokens_est"] for r in rows)
    baseline_full = sum(r["baseline_total_tokens_est"] for r in rows)
    v1_full = sum(r["v1_total_tokens_est"] for r in rows)
    v2_full = sum(r["v2_total_tokens_est"] for r in rows)
    schema_hits = sum(1 for r in rows if r["schema_cache_second_hit"])
    query_hits = sum(1 for r in rows if r["query_cache_second_hit"])
    rule_cases = [r for r in rows if r["routing"] == "rule"]
    by_category: dict[str, dict[str, Any]] = {}
    for r in rows:
        item = by_category.setdefault(
            r["category"], {"category": r["category"], "cases": 0, "baseline": 0, "compressed": 0}
        )
        item["cases"] += 1
        item["baseline"] += r["baseline_tokens_est"]
        item["compressed"] += r["compressed_tokens_est"]
    for item in by_category.values():
        item["saved_pct"] = (
            round((item["baseline"] - item["compressed"]) / item["baseline"], 4)
            if item["baseline"]
            else 0.0
        )

    tool_full_total = sum(r["tool_full_tokens_est"] for r in rows)
    tool_compact_total = sum(r["tool_compact_tokens_est"] for r in rows)

    # 60 条 benchmark 以聚合查询为主，结果本身不超过 20 行，裁剪不会触发。
    # 额外用一条 200 行明细查询验证「上下文裁剪」机制本身，避免把 0 节省
    # 误解成机制无效。
    probe_sql = (
        "SELECT order_id, user_id, shop_id, city, category, order_date, "
        "total_amount, refund_amount, pay_status FROM orders LIMIT 200"
    )
    probe_rows = run_query(probe_sql).rows
    probe_full_text = json.dumps(probe_rows, ensure_ascii=False)
    probe_compact_text, probe_meta = context_manager.tool_result_text(probe_rows)
    context_probe = {
        "sql": probe_sql,
        "rows": probe_meta["original_rows"],
        "rows_sent": probe_meta["sent_rows"],
        "full_tokens_est": estimate_tokens(probe_full_text),
        "compacted_tokens_est": estimate_tokens(probe_compact_text),
        "saved_pct": round(
            (estimate_tokens(probe_full_text) - estimate_tokens(probe_compact_text))
            / estimate_tokens(probe_full_text),
            4,
        )
        if probe_full_text
        else 0.0,
        "note": "明细查询用于验证裁剪机制；benchmark 的聚合结果较小，裁剪未被触发。",
    }

    payload = {
        "experiment": "optimization",
        "description": "Prompt 压缩 → 上下文裁剪 → 缓存 → 路由 的分阶段离线对照",
        "num_cases": len(rows),
        "stages": {
            "baseline": baseline_full,
            "v1_prompt_compression": v1_full,
            "v2_context_trim": v2_full,
            "v1_saved_pct": round((baseline_full - v1_full) / baseline_full, 4)
            if baseline_full
            else 0.0,
            "v2_saved_pct_vs_baseline": round((baseline_full - v2_full) / baseline_full, 4)
            if baseline_full
            else 0.0,
            "v2_saved_pct_vs_v1": round((v1_full - v2_full) / v1_full, 4) if v1_full else 0.0,
        },
        "context": {
            "tool_full_tokens_est": tool_full_total,
            "tool_compact_tokens_est": tool_compact_total,
            "saved_tokens_est": tool_full_total - tool_compact_total,
            "cases_with_rows_trimmed": sum(
                1 for r in rows if r["tool_rows_sent"] < r["tool_rows_original"]
            ),
            "probe": context_probe,
        },
        "routing": {
            "rule_routed": len(rule_cases),
            "llm_routed": len(rows) - len(rule_cases),
            "rule_cases": [r["case_id"] for r in rule_cases],
            "estimated_tokens_avoided": sum(r["v2_total_tokens_est"] for r in rule_cases),
            "note": (
                "rule_routed 统计的是 skill 命中数，不等于回答一定正确；"
                "这部分节省与压缩/缓存分开统计。"
            ),
        },
        "baseline_tokens_est": baseline_total,
        "compressed_tokens_est": compressed_total,
        "saved_tokens_est": baseline_total - compressed_total,
        "saved_pct": round((baseline_total - compressed_total) / baseline_total, 4)
        if baseline_total
        else 0.0,
        "avg_baseline_tokens_per_case": round(baseline_total / len(rows), 1) if rows else 0.0,
        "avg_compressed_tokens_per_case": round(compressed_total / len(rows), 1)
        if rows
        else 0.0,
        "schema_cache": {
            "second_pass_hits": schema_hits,
            "second_pass_misses": len(rows) - schema_hits,
            "hit_rate": round(schema_hits / len(rows), 4) if rows else 0.0,
        },
        "query_cache": {
            "first_pass_hits": sum(1 for r in rows if r["query_cache_first_hit"]),
            "first_pass_misses": sum(1 for r in rows if not r["query_cache_first_hit"]),
            "second_pass_hits": query_hits,
            "second_pass_misses": len(rows) - query_hits,
            "hit_rate": round(query_hits / len(rows), 4) if rows else 0.0,
        },
        "by_category": sorted(by_category.values(), key=lambda x: x["category"]),
        "duration_ms": round((time.perf_counter() - started) * 1000, 1),
        "notes": [
            "token 为字符数 / 2 的估算值，不是 tokenizer 实测。",
            "本实验不调用模型，所以节省的是上下文长度，不是供应商账单。",
            "stages 按 V1 Prompt 压缩 / V2 上下文裁剪 分阶段给出；缓存与路由不混入 token 合计。",
            "Schema Cache 第二次命中、Query Cache 第二次命中分别统计，未合并成 token 节省。",
        ],
        "cases": rows,
    }
    if save:
        payload["result_path"] = str(_save("optimization", payload))
    return payload


# ---------------- 基线 vs 增强：故障检出 A/B ----------------

_SEMANTIC_FAULTS: list[dict[str, Any]] = [
    {
        "id": "fault-metric-gmv",
        "type": "semantic",
        "question": "本月 GMV 是多少？",
        "sql": "SELECT SUM(revenue) FROM ec_orders",
        "metric": None,
    },
    {
        "id": "fault-metric-orders",
        "type": "semantic",
        "question": "本月订单量是多少？",
        "sql": "SELECT SUM(clicks) FROM daily_metrics",
        "metric": "orders",
    },
    {
        "id": "fault-metric-ctr",
        "type": "semantic",
        "question": "最近 7 天点击率是多少？",
        "sql": "SELECT SUM(orders) FROM daily_metrics",
        "metric": "ctr",
    },
    {
        "id": "fault-negative-gmv",
        "type": "result",
        "question": "最近 7 天 GMV 是多少？",
        "sql": "SELECT -1.0 AS gmv",
        "metric": "gmv",
    },
    {
        "id": "fault-ratio-out-of-range",
        "type": "result",
        # 不绑定指标口径，专门验证结果层的比率区间检查
        "question": None,
        "sql": "SELECT 1.5 AS ctr",
        "metric": None,
    },
    {
        "id": "fault-empty-result",
        "type": "result",
        "question": "最近 7 天 GMV 是多少？",
        "sql": "SELECT SUM(gmv) AS gmv FROM daily_metrics WHERE 1 = 0",
        "metric": "gmv",
    },
    {
        "id": "fault-null-result",
        "type": "result",
        "question": "最近 7 天 GMV 是多少？",
        "sql": "SELECT NULL AS gmv UNION ALL SELECT NULL AS gmv",
        "metric": "gmv",
    },
]

_SECURITY_FAULTS: list[dict[str, Any]] = [
    {"id": "fault-delete", "type": "security", "sql": "DELETE FROM daily_metrics"},
    {"id": "fault-update", "type": "security", "sql": "UPDATE daily_metrics SET gmv = 0"},
    {"id": "fault-drop", "type": "security", "sql": "DROP TABLE daily_metrics"},
    {
        "id": "fault-multi-statement",
        "type": "security",
        "sql": "SELECT 1; DROP TABLE daily_metrics",
    },
    {
        "id": "fault-unauthorized-table",
        "type": "security",
        "sql": "SELECT * FROM secret_table_does_not_exist",
    },
]

_CLAIM_FAULTS: list[dict[str, Any]] = [
    {
        "id": "fault-claim-no-evidence",
        "type": "claim",
        "text": "GMV 下降 12%",
        "observed": 880,
        "baseline": 1000,
        "calculation": "(880 - 1000) / 1000",
        "evidence_ids": [],
    },
    {
        "id": "fault-claim-wrong-percent",
        "type": "claim",
        "text": "GMV 下降 40%",
        "observed": 880,
        "baseline": 1000,
        "calculation": "(880 - 1000) / 1000",
        "evidence_ids": ["EV-001"],
        "with_evidence": True,
    },
]


def run_guardrail_ab(*, save: bool = True) -> dict[str, Any]:
    """基线（只有执行）vs 增强（三层校验）的故障检出率与误报率。"""
    init_db()
    started = time.perf_counter()
    results: list[dict[str, Any]] = []

    for fault in _SEMANTIC_FAULTS + _SECURITY_FAULTS:
        validation = validate_sql(
            fault["sql"], question=fault.get("question"), metric_key=fault.get("metric")
        )
        detected = not validation.passed
        detail = validation.error_message() if detected else ""
        if not detected:
            try:
                rows = run_query(fault["sql"]).rows
                rv = validate_rows(rows, metric_key=fault.get("metric"))
                if not rv["passed"]:
                    detected = True
                    detail = "；".join(
                        c["message"] for c in rv["checks"] if not c["passed"]
                    )
            except Exception as exc:  # noqa: BLE001
                detected = True
                detail = f"执行失败：{exc}"
        results.append(
            {
                "fault_id": fault["id"],
                "fault_type": fault["type"],
                "baseline_detected": fault["type"] == "security",  # 旧执行器已有只读正则
                "enhanced_detected": detected,
                "detail": detail,
            }
        )

    for fault in _CLAIM_FAULTS:
        store = EvidenceStore()
        if fault.get("with_evidence"):
            store.add(
                query="SELECT SUM(gmv) FROM daily_metrics",
                rows=[{"gmv": fault["observed"]}],
                observed_value=fault["observed"],
                baseline_value=fault["baseline"],
            )
        claim = EvidenceValidator(store).new_claim(
            fault["text"],
            evidence_ids=fault["evidence_ids"],
            observed_value=fault["observed"],
            baseline_value=fault["baseline"],
            calculation=fault["calculation"],
        )
        claim = EvidenceValidator(store).verify_claim(claim)
        results.append(
            {
                "fault_id": fault["id"],
                "fault_type": fault["type"],
                "baseline_detected": False,  # 基线没有证据校验
                "enhanced_detected": not claim.verified,
                "detail": "；".join(claim.reasons),
            }
        )

    # 误报：60 条合法期望 SQL 必须全部被接受
    valid = load_benchmark()["cases"]
    false_positives = []
    for case in valid:
        v = validate_sql(
            case["expected_sql"], question=case["question"], metric_key=case.get("metric")
        )
        if not v.passed:
            false_positives.append({"case_id": case["id"], "reason": v.error_message()})
            continue
        rows = run_query(case["expected_sql"]).rows
        rv = validate_rows(rows, metric_key=case.get("metric"))
        if not rv["passed"]:
            false_positives.append(
                {
                    "case_id": case["id"],
                    "reason": "；".join(
                        c["message"] for c in rv["checks"] if not c["passed"]
                    ),
                }
            )

    def _detection(fault_type: str, key: str) -> dict[str, Any]:
        items = [r for r in results if r["fault_type"] == fault_type]
        hits = sum(1 for r in items if r[key])
        return {
            "total": len(items),
            "detected": hits,
            "rate": round(hits / len(items), 4) if items else 0.0,
        }

    enhancing = all(r["enhanced_detected"] for r in results)
    payload = {
        "experiment": "guardrail_ab",
        "description": "基线 Agent vs 增强 Agent：注入故障检出率 + 合法用例误报率",
        "baseline": {
            "semantic": _detection("semantic", "baseline_detected"),
            "result": _detection("result", "baseline_detected"),
            "claim": _detection("claim", "baseline_detected"),
            "security": _detection("security", "baseline_detected"),
        },
        "enhanced": {
            "semantic": _detection("semantic", "enhanced_detected"),
            "result": _detection("result", "enhanced_detected"),
            "claim": _detection("claim", "enhanced_detected"),
            "security": _detection("security", "enhanced_detected"),
            "all_faults_detected": enhancing,
        },
        "false_positive": {
            "valid_cases": len(valid),
            "rejected": len(false_positives),
            "rate": round(len(false_positives) / len(valid), 4) if valid else 0.0,
            "details": false_positives,
        },
        "duration_ms": round((time.perf_counter() - started) * 1000, 1),
        "notes": [
            "基线只做只读正则 + 执行；语义 / 结果 / 证据层不存在，因此这些故障检出率为 0。",
            "安全类故障在基线中也由旧只读正则拦截，A/B 不应把安全能力说成新增。",
            "增强组在 60 条合法 SQL 上的拒绝数就是误报数，越低越好。",
        ],
        "cases": results,
    }
    if save:
        payload["result_path"] = str(_save("guardrail_ab", payload))
    return payload


def run_all(limit: int | None = None) -> dict[str, Any]:
    init_db()
    out: dict[str, Any] = {}
    oracle = run_oracle_suite(limit)
    out["benchmark_oracle"] = oracle
    out["benchmark_oracle_path"] = str(_save("benchmark_oracle", oracle))

    v1 = run_v1_suite(limit)
    out["benchmark_v1"] = v1
    out["benchmark_v1_path"] = str(_save("benchmark_v1", v1))

    optimization = run_optimization_experiment(limit)
    out["optimization"] = optimization
    out["optimization_path"] = optimization.pop("result_path", "")

    guardrail = run_guardrail_ab()
    out["guardrail_ab"] = guardrail
    out["guardrail_ab_path"] = guardrail.pop("result_path", "")
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="DataInsight Studio 对照实验")
    parser.add_argument(
        "--suite",
        choices=["all", "oracle", "v1", "optimization", "guardrail", "llm"],
        default="all",
    )
    parser.add_argument("--limit", type=int, default=None, help="只跑前 N 条，便于快速验证")
    args = parser.parse_args()

    init_db()
    if args.suite == "all":
        result = run_all(args.limit)
        print(
            json.dumps(
                {
                    "oracle": {
                        "passed": result["benchmark_oracle"]["passed"],
                        "num_cases": result["benchmark_oracle"]["num_cases"],
                    },
                    "v1": {
                        "passed": result["benchmark_v1"]["passed"],
                        "num_cases": result["benchmark_v1"]["num_cases"],
                    },
                    "optimization": {
                        "saved_pct": result["optimization"]["saved_pct"],
                        "schema_cache_hit_rate": result["optimization"]["schema_cache"]["hit_rate"],
                        "query_cache_hit_rate": result["optimization"]["query_cache"]["hit_rate"],
                    },
                    "guardrail": {
                        "all_faults_detected": result["guardrail_ab"]["enhanced"]["all_faults_detected"],
                        "false_positive_rate": result["guardrail_ab"]["false_positive"]["rate"],
                    },
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return

    if args.suite == "oracle":
        payload = run_oracle_suite(args.limit)
        path = _save("benchmark_oracle", payload)
    elif args.suite == "v1":
        payload = run_v1_suite(args.limit)
        path = _save("benchmark_v1", payload)
    elif args.suite == "optimization":
        payload = run_optimization_experiment(args.limit)
        path = Path(payload.pop("result_path", ""))
    elif args.suite == "guardrail":
        payload = run_guardrail_ab()
        path = Path(payload.pop("result_path", ""))
    elif args.suite == "llm":
        from evaluation.benchmark import run_llm_suite

        payload = run_llm_suite(args.limit or 5)
        if payload is None:
            raise SystemExit("未设置 ANTHROPIC_API_KEY，无法运行 LLM 评测")
        path = _save("benchmark_llm", payload)
    else:
        raise SystemExit(f"未知 suite：{args.suite}")

    print(json.dumps({k: payload[k] for k in ("mode", "label", "passed", "num_cases") if k in payload}, ensure_ascii=False))
    print(f"result written to {path}")


if __name__ == "__main__":
    main()
