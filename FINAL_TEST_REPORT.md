# FINAL_TEST_REPORT — 最终测试与回归报告

> 环境：Windows 11 / Python 3.14.7 / pytest 9.1.1
> 数据库：`conftest.py` 通过 `DI_DB_PATH` 指向临时库
> 测试命令：`python -m pytest -q`（最终复跑使用 `-p no:cacheprovider` 避免 Windows 缓存目录告警）

## 1. 基线 vs 最终

| 阶段 | passed | failed | skipped | warnings | 耗时 |
|---|---:|---:|---:|---:|---:|
| 修改前基线（`b08c62f`） | 263 | 0 | 0 | 2 | 32.60s |
| 最终收尾后（历史快照） | 317 | 0 | 0 | 1 | 26.83s |
| 支付过滤语义加固后 | 339 | 0 | 0 | 1 | ~44s |
| 自连接别名安全加固后（最终） | 343 | 0 | 0 | 1 | ~34s |
| 原有 263 项回归 | 263 | 0 | 0 | — | — |

> 基线记录见 `FINAL_AUDIT_BASELINE.md`。317 为最终收尾任务结束时的历史快照；支付过滤语义校验新增 22 项（317→339），自连接别名安全补丁新增 4 项（339→343）。原有测试未删除、未跳过、未弱化断言。

## 2. 最终执行结果

```text
343 passed, 0 failed, 0 skipped, 1 warning in ~34s
```

> 317 为历史快照（`317 passed, 0 failed, 0 skipped, 1 warning in 26.83s`），保留以追溯最终收尾阶段；当前最终为 343。

剩余 warning：

- `starlette/testclient.py:53`：`anyio.abc.BlockingPortal` 别名弃用，第三方库告警，与项目代码无关。
- 使用默认 pytest cache 时还会出现 `.pytest_cache` 创建告警（Windows 路径/权限环境问题）；最终复跑用 `-p no:cacheprovider` 规避，不影响测试结果。

## 3. 分文件结果（每个文件单独进程运行）

| 测试文件 | passed | failed | skipped |
|---|---:|---:|---:|
| `tests/test_agent_reliability.py` | 30 | 0 | 0 |
| `tests/test_analysis_platform.py` | 4 | 0 | 0 |
| `tests/test_benchmark_and_experiments.py` | 14 | 0 | 0 |
| `tests/test_business_ops.py` | 7 | 0 | 0 |
| `tests/test_data_loader.py` | 5 | 0 | 0 |
| `tests/test_ecommerce_seed.py` | 3 | 0 | 0 |
| `tests/test_evidence_validation.py` | 41 | 0 | 0 |
| `tests/test_executor_and_llm.py` | 4 | 0 | 0 |
| `tests/test_limits_and_dispatch.py` | 8 | 0 | 0 |
| `tests/test_optimization.py` | 18 | 0 | 0 |
| `tests/test_product_layer.py` | 15 | 0 | 0 |
| `tests/test_rag.py` | 5 | 0 | 0 |
| `tests/test_scoring.py` | 7 | 0 | 0 |
| `tests/test_sql_agent.py` | 3 | 0 | 0 |
| `tests/test_sql_security.py` | 52 | 0 | 0 |
| `tests/test_structured_claims.py` | 8 | 0 | 0 |
| `tests/test_task_trace_telemetry.py` | 27 | 0 | 0 |
| `tests/test_tracing.py` | 11 | 0 | 0 |
| `tests/test_upload.py` | 7 | 0 | 0 |
| `tests/test_validation_semantics.py` | 74 | 0 | 0 |
| **合计** | **343** | **0** | **0** |

## 4. 顺序依赖与隔离检查

- 完整套件连续运行两次：均为 `343 passed`（317 为历史快照，保留在阶段表）。
- 20 个测试文件分别单独运行：全部通过（上表），未发现跨文件顺序依赖。
- 测试会话使用 `DI_DB_PATH` 临时库；仓库根目录未产生新的测试数据库文件。
- 未发现 `pytest.mark.skip` / `skipif`；skipped 为 0。
- 少数测试显式 monkeypatch `connection_module.DB_PATH` 到 `tmp_path`，用于验证“无数据 / 独立库”分支；monkeypatch 在测试后自动恢复。

## 5. 评测 / Benchmark

| 项目 | 命令 | 结果 | 说明 |
|---|---|---|---|
| NL2SQL v1 | `python -m evaluation.run_eval` | 6/6 | 仅规则可覆盖的 6 条；没有 key 不跑 LLM 16 条 |
| Benchmark Oracle | `tests/test_benchmark_and_experiments.py` | 60/60 | 期望 SQL 通过 SQL / 结果 / 证据可靠性层 |
| 故障检出 A/B | `tests/test_benchmark_and_experiments.py` | 通过 | 见 `evals/results/` 与测试 |
| 完整 60 条 LLM Benchmark | 未执行 | — | 需要真实 API key，按条计费；不能把 Oracle 60/60 写成 NL2SQL 正确率 |

## 6. 未执行的测试 / 验证

1. 真实 Anthropic API 调用（测试使用 fake client，不伪造真实模型结果）。
2. 完整 60 条 LLM Benchmark（无 key，未默认运行）。
3. 真实用户可用性测试（未招募真实用户）。
4. 生产级数据库权限 / 多租户 / 审计（功能未实现）。
5. CI：仓库没有 `.github/workflows/`，没有 CI 运行结果可报告。

## 7. 结论

- 本地自动化测试：**343/343 通过**。
- 原有 263 项测试全部保留并通过；317 为最终收尾阶段快照，仍保留在阶段表中。
- 新增测试累计 80 项（317 阶段 54 项 + 支付过滤 22 项 + 自连接别名 4 项），覆盖 Evidence 反例、结构化 Claim、指标三状态、SQL 边界、Trace/Task、成本口径、A/B 分母与退款口径、支付成功过滤真实 WHERE 校验与自连接别名安全。
- 测试数量与 README 已同步为 343；没有把本地测试冒充 CI 结果。
