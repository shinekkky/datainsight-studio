from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

# Windows 控制台默认 GBK，¥ 等字符会触发编码错误，强制 UTF-8
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

# 让脚本在任意目录下都能 import backend / evaluation
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# 加载 .env（ANTHROPIC_API_KEY / ANTHROPIC_BASE_URL / LLM_MODEL）
load_dotenv(Path(__file__).resolve().parents[1] / ".env")

from backend.agents.llm_sql_agent import LlmSqlAgent
from backend.agents.sql_agent import SqlAgent
from backend.database.connection import init_db
from backend.tools.sql_executor import run_query
from evaluation.cases import CASES
from evaluation.scoring import check_case


def evaluate(case: dict, result: dict) -> list[str]:
    """执行 case 的期望 SQL 拿期望结果集，与 agent 结果做比对 + 回答实体校验。"""
    expected_rows = run_query(case["expected_sql"]).rows
    return check_case(case, result, expected_rows)


def run_v1_suite() -> dict:
    """跑 v1 评测，返回结构化结果（含逐 case 明细、延迟），可直接落库。"""
    init_db()
    agent = SqlAgent()
    applicable = [c for c in CASES if "v1" in c["modes"]]
    cases = []
    total_latency = 0.0
    for c in applicable:
        start = time.perf_counter()
        result = agent.answer(c["question"])
        latency_ms = (time.perf_counter() - start) * 1000
        total_latency += latency_ms
        failures = evaluate(c, result)
        cases.append(
            {
                "case_id": c["id"],
                "passed": not failures,
                "failures": failures,
                "latency_ms": round(latency_ms, 1),
            }
        )
    return {
        "mode": "v1",
        "model": None,
        "num_cases": len(applicable),
        "passed": sum(1 for c in cases if c["passed"]),
        "cases": cases,
        "total_latency_ms": round(total_latency, 1),
        "input_tokens": 0,
        "output_tokens": 0,
        "cache_read_tokens": 0,
    }


def run_llm_suite() -> dict | None:
    """跑 LLM 评测；无 key 返回 None。返回结构同 run_v1_suite（含 token）。"""
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return None
    init_db()
    agent = LlmSqlAgent()
    applicable = [c for c in CASES if "llm" in c["modes"]]
    cases = []
    total_latency = 0.0
    total_in = total_out = total_cache = 0
    for c in applicable:
        start = time.perf_counter()
        try:
            result = agent.answer(c["question"])
        except Exception as e:  # noqa: BLE001
            cases.append(
                {"case_id": c["id"], "passed": False, "failures": [f"异常：{e}"], "latency_ms": None}
            )
            continue
        latency_ms = (time.perf_counter() - start) * 1000
        total_latency += latency_ms
        failures = evaluate(c, result)
        usage = result.get("usage") or {}
        total_in += usage.get("input_tokens") or 0
        total_out += usage.get("output_tokens") or 0
        total_cache += usage.get("cache_read_input_tokens") or 0
        cases.append(
            {
                "case_id": c["id"],
                "passed": not failures,
                "failures": failures,
                "latency_ms": round(latency_ms, 1),
            }
        )
    return {
        "mode": "llm",
        "model": agent.model,
        "num_cases": len(applicable),
        "passed": sum(1 for c in cases if c["passed"]),
        "cases": cases,
        "total_latency_ms": round(total_latency, 1),
        "input_tokens": total_in,
        "output_tokens": total_out,
        "cache_read_tokens": total_cache,
    }


def _print_suite(suite: dict) -> None:
    mode = suite["mode"]
    model = suite.get("model") or ""
    method = "分析一致性检查" if mode == "product" else "结果集比对"
    who = model or ("规则计算" if mode == "product" else "手写 SQL")
    print(f"=== 评测 {mode}（{who}，{suite['num_cases']} 条，{method}）===")
    for c in suite["cases"]:
        status = "PASS" if c["passed"] else "FAIL"
        print(f"[{status}] {c['case_id']}")
        for f in c["failures"]:
            print(f"        - {f}")
    print(
        f"{mode} 通过率：{suite['passed']}/{suite['num_cases']}"
        f"  耗时 {suite['total_latency_ms']:.0f}ms"
        + (f"  tokens in={suite['input_tokens']} out={suite['output_tokens']}" if mode == "llm" else "")
    )


def main() -> None:
    parser = argparse.ArgumentParser(
        description="SQL Agent 评测（结果集比对 / execution accuracy）+ 分析一致性评测"
    )
    parser.add_argument("--llm", action="store_true", help="同时评测 LLM 模式（需 ANTHROPIC_API_KEY，产生费用）")
    parser.add_argument("--product", action="store_true", help="同时跑分析一致性 / 报告完整性评测（免 key）")
    parser.add_argument("--save", action="store_true", help="评测结果落库到评测工作台（eval_runs）")
    args = parser.parse_args()

    v1 = run_v1_suite()
    _print_suite(v1)
    if args.save:
        from backend.evaluation.report import record_run

        v1["label"] = "v1 手写 SQL"
        record_run(v1)

    if args.product:
        from evaluation.product_cases import run_product_suite

        print()
        product = run_product_suite()
        _print_suite(product)
        if args.save:
            from backend.evaluation.report import record_run

            record_run(product)

    if args.llm:
        llm = run_llm_suite()
        if llm is None:
            print("\n跳过 LLM 评测：未设置 ANTHROPIC_API_KEY\n")
        else:
            print()
            _print_suite(llm)
            if args.save:
                from backend.evaluation.report import record_run

                llm["label"] = f"v2 LLM（{llm['model']}）"
                record_run(llm)


if __name__ == "__main__":
    main()
