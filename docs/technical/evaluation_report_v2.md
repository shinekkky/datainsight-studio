# Agent 效果评测报告（V2）

> Benchmark：`evals/benchmark_60.json`（由 `evals/build_benchmark.py` 生成）
> 运行器：`evaluation/benchmark.py`、`evaluation/experiment_runner.py`
> 原始结果：`evals/results/`
> 测试：`tests/test_benchmark_and_experiments.py`

## 1. Benchmark 设计

6 类场景 × 10 条，共 60 条：

| 场景 | 数量 | 测试目标 |
|---|---:|---|
| 基础指标查询 | 10 | GMV、订单、客单、CTR、CVR、曝光、点击 |
| 多表关联分析 | 10 | orders / shops / users / payments / order_items |
| 时间趋势分析 | 10 | 日趋势、峰谷、累计、两期对比 |
| 异常归因 | 10 | 相对变化、城市/品类/交叉贡献、守恒 |
| 用户行为分析 | 10 | 漏斗、复购、分层、DAU、商家集中度 |
| 复杂业务问题 | 10 | 实验 lift / SRM / 护栏、多指标对比、占比 |

每条 case 带一条**可执行期望 SQL**。评测用结果集比对（execution accuracy），
不比对 SQL 文本；种子数据变化后 benchmark 依然成立。

评测维度：

| 维度 | 判定 |
|---|---|
| Requirement Understanding | Agent 是否进入 ok 状态（离线语义判断不可得时为 None） |
| SQL Correctness | 实际结果集是否包含期望结果集 |
| Factual Accuracy | 事实结论的事实字段是否通过证据校验（行动建议单独统计，不混算） |
| Completeness | 是否有结果与回答 |
| Traceability | 是否有 trace_id + ≥3 个节点 |
| 工程指标 | 成功率、幻觉率、平均延迟、token、重试 |

## 2. 运行结果（2026-12-02，合成演示数据）

### 2.1 可靠性层（期望 SQL）

| 指标 | 结果 |
|---|---:|
| case | 60 |
| 通过 | 60 / 60 |
| SQL 校验通过 | 100% |
| 结果质量通过 | 100% |
| 证据校验通过 | 100% |
| 误报 | 0 |

说明：这一组不调用模型，不代表 NL2SQL 正确率；它证明质量保障层不会
误杀合法分析。

### 2.2 规则 Agent v1

| 指标 | 结果 |
|---|---:|
| case | 60 |
| 通过 | 1 / 60 |
| Requirement Understanding | 8.33% |
| SQL Correctness | 1.67% |
| Completeness | 8.33% |
| Traceability | 10% |

解释：规则模式只覆盖 2 个固定意图，60 条 benchmark 中绝大多数返回
`unsupported` / `needs_clarification`。这是**能力边界**，不是评测 bug；
项目原有的 16 条 v1 专用 case 仍是 16/16。60 条 benchmark 的主要服务对象
是 LLM 模式与可靠性层。

### 2.3 LLM Agent

未在本仓库默认运行完整 60 条：LLM 按条计费，且会消耗真实额度。
支持抽样运行：

```bash
python -m evaluation.experiment_runner --suite llm --limit 5
```

API：`POST /api/benchmark/run?mode=llm&limit=5`（需 `ANTHROPIC_API_KEY`）。
结果写入 `evals/results/benchmark_llm.json`，并标注「抽样，不可外推」。

### 2.4 基线 vs 增强：故障检出 A/B

注入 14 个故障：

| 故障类型 | 基线检出 | 增强检出 |
|---|---:|---:|
| 指标口径错误（3） | 0% | 100% |
| 结果异常（负值/越界/空/NULL，4） | 0% | 100% |
| 结论无证据 / 百分比不符（2） | 0% | 100% |
| 安全拦截（写操作/多语句/未授权表，5） | 100% | 100% |

合法用例误报：**0 / 60**。

解释：

- 基线只做只读正则 + 执行，语义 / 结果 / 证据层不存在；
- 安全类故障在基线中已有正则拦截，A/B 不把已有的安全能力说成新增；
- 增强组在 60 条合法 SQL 上拒绝数为 0，说明新增校验没有牺牲正常分析。

## 3. 工程指标（来自埋点 / 模型调用）

- 任务完成率、SQL 执行成功率、报告成功率、CSAT：见「评测与质量」页面；
- 每次模型调用 token / 延迟 / 估算成本：见 `/api/cost/report`；
- Trace 成功率、失败节点分布：见 `/api/traces`；
- 缓存命中 / 未命中：见 `/api/cache/stats`，与 token 节省分开统计。

## 4. 如何复现

```bash
# 重新生成 benchmark
python evals/build_benchmark.py

# 全部实验（可靠性层 / v1 / 优化对照 / 故障 A/B）
python -m evaluation.experiment_runner --suite all

# 单项
python -m evaluation.experiment_runner --suite oracle
python -m evaluation.experiment_runner --suite v1
python -m evaluation.experiment_runner --suite optimization
python -m evaluation.experiment_runner --suite guardrail
```

结果文件包含逐 case 原始记录、失败原因与运行时间。

## 5. 能证明 / 不能证明

能证明：

- 三层校验能接受 60/60 合法分析，且能拦截注入的语义 / 结果 / 证据故障；
- 报告事实结论可以逐条绑定到查询证据并通过数值复核；行动建议单独标记为
  `recommendation_supported`，不冒充已验证事实；
- 启发式自然语言抽取只做数字匹配，`verified` 恒为 0，不作为结论准确率；
- Prompt 压缩在 60 条问题上把估算上下文从 59,686 降到 26,465 tokens（−55.66%）；
- 200 行明细查询的上下文裁剪估算节省 89.85%；60 条聚合查询本身未触发裁剪；
- 缓存第二轮命中可稳定复现，且与 token 节省分开统计。

不能证明：

- 不能证明真实业务提升或真实用户满意度；
- 不能证明任意问题上的 NL2SQL 正确率；
- 不能证明 LLM 在全部 60 条上的表现（未默认运行）；
- 证据校验只证明「结论与查询结果一致」，不证明业务因果。
