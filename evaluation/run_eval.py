from __future__ import annotations

import argparse
import os
import sys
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
from evaluation.cases import CASES


def check(case: dict, result: dict, mode: str) -> list[str]:
    """返回失败原因列表；空列表表示通过。

    answer_contains：两种模式都校验（语义正确性）。
    sql_contains：只在 v1 校验（手写 SQL 形态固定）；LLM 的 SQL 形态可变，不校验。
    """
    failures = []
    answer = result.get("answer", "") or ""
    sql = result.get("sql", "") or ""
    for needle in case.get("answer_contains", []):
        if needle not in answer:
            failures.append(f"answer 缺少「{needle}」")
    if mode == "v1":
        for needle in case.get("sql_contains", []):
            if needle not in sql:
                failures.append(f"sql 缺少「{needle}」")
    return failures


def run_v1() -> None:
    init_db()
    agent = SqlAgent()
    applicable = [c for c in CASES if "v1" in c["modes"]]
    print(f"=== 评测 v1（手写 SQL，{len(applicable)} 条）===")
    passed = 0
    for c in applicable:
        result = agent.answer(c["question"])
        failures = check(c, result, "v1")
        status = "PASS" if not failures else "FAIL"
        if not failures:
            passed += 1
        print(f"[{status}] {c['id']}  {c['question']}")
        for f in failures:
            print(f"        - {f}")
        if failures:
            print(f"        answer: {result.get('answer')}")
            print(f"        sql: {result.get('sql')}")
    print(f"v1 通过率：{passed}/{len(applicable)}\n")


def run_llm() -> None:
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("跳过 LLM 评测：未设置 ANTHROPIC_API_KEY\n")
        return
    init_db()
    agent = LlmSqlAgent()
    applicable = [c for c in CASES if "llm" in c["modes"]]
    print(f"=== 评测 LLM（{agent.model}，{len(applicable)} 条，会产生真实 API 费用）===")
    passed = 0
    for c in applicable:
        try:
            result = agent.answer(c["question"])
        except Exception as e:  # noqa: BLE001
            print(f"[FAIL] {c['id']}  {c['question']}\n        异常：{e}")
            continue
        failures = check(c, result, "llm")
        status = "PASS" if not failures else "FAIL"
        if not failures:
            passed += 1
        print(f"[{status}] {c['id']}  {c['question']}")
        for f in failures:
            print(f"        - {f}")
        if failures:
            print(f"        answer: {result.get('answer')}")
            print(f"        sql: {result.get('sql')}")
        usage = result.get("usage", {})
        print(f"        tokens: in={usage.get('input_tokens')} out={usage.get('output_tokens')}")
    print(f"LLM 通过率：{passed}/{len(applicable)}\n")


def main() -> None:
    parser = argparse.ArgumentParser(description="SQL Agent 评测")
    parser.add_argument("--llm", action="store_true", help="同时评测 LLM 模式（需 ANTHROPIC_API_KEY，产生费用）")
    args = parser.parse_args()
    run_v1()
    if args.llm:
        run_llm()


if __name__ == "__main__":
    main()
