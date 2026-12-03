# Agent 执行链路可追溯

> 代码：`backend/tracing/trace_repository.py`、`backend/agents/pipeline.py`
> 前端：`frontend/product/app.js` → 「执行 Trace」页
> 测试：`tests/test_tracing.py`

## 1. 目标

把黑盒的 Agent 推理改造成可审计的执行事实，而不是展示模型隐藏思维链：

- 做了什么（节点、工具调用）
- 花了多久（节点耗时、总耗时）
- 在哪失败（失败节点、错误原因、是否重试）
- 结论绑定哪次查询（证据 → claim）
- 与哪个统一任务号关联（task_id）

## 2. 数据模型

### agent_traces

一次分析的整体信息：`trace_id`、`task_id`、`user_query`、`status`、
`model`、起止时间、总耗时、总 token、估算成本、证据总数/已验证数、
最终回答、错误、`meta_json`（含结论 claims）。

### agent_trace_steps

每个节点一行：`step_index`、`step_name`、`status`、输入/输出摘要、
`duration_ms`、`token_usage`、`retry_count`、`error_message`。

### agent_evidence

`(trace_id, evidence_id)` 联合主键：来源 SQL、结果摘要、观测/基线值、
指标、时间范围、维度、过滤条件、数值样本与 `verification_status`
（verified / unverified / unreferenced / referenced_by_recommendation）、
关联 step。

> 证据 ID 如 `EV-001` 只在单次任务内唯一，跨任务用
> `trace_id + evidence_id` 定位。证据上下文以 JSON 列持久化，恢复后可
> 重新执行 claim 校验，而不是只剩一段摘要。

## 3. 关联关系

```text
analysis_tasks.task_id
   ├── trace_id  ──►  agent_traces
   │                    ├── agent_trace_steps
   │                    └── agent_evidence
   ├── history_id ──►  analysis_history
   └── report_id  ──►  reports
```

`analysis_tasks` 增加 `trace_id` 列（老库自动 ALTER 补列）。
任何分析完成后，任务详情同时返回 `trace`。

## 4. 失败追踪

以下情况都会留下可解释记录：

| 场景 | 记录位置 |
|---|---|
| SQL 语义 / 安全校验失败 | `sql_validation` 节点 failed + 模型修正轮次 |
| SQL 执行报错 / 超时 | `sql_execution` 节点 failed + error_message |
| 模型调用超时 / 网络错误 | `llm_call` 节点 failed，整条 trace failed |
| 结果违反业务约束 | `result_validation` 节点 failed + 具体 check |
| 报告生成失败 | 报告 Trace 的 `analysis_execution` 节点 failed |
| 请求参数非法（如漏斗维度） | `_run_tracked` 记录 failed trace 后再抛错 |

## 5. API

```text
GET    /api/traces?limit=50&status=&days=7   # 列表 + 近 7 天摘要
GET    /api/traces/{trace_id}                # 节点 + 证据 + 任务
DELETE /api/traces/{trace_id}
GET    /api/tasks/{task_id}                  # 含关联 trace
```

摘要包括：总数、成功率、平均耗时、总 token、失败节点分布。

## 6. 前端页面

「执行 Trace」页：

- 左侧最近执行列表（状态、问题、耗时、证据数）；
- 右侧详情：任务号、总耗时、节点数、tokens、证据校验通过数；
- 瀑布图：按实际发生顺序，条形长度 = 节点耗时占比；
- 每个节点下展示输入/输出摘要、失败原因、重试次数；
- 结论与证据表：claim → evidence_ids → 已复核/待复核；
- 查询证据表：来源 SQL、结果摘要、观测/基线、复核状态。

## 7. 隐私与体积

- 只保存摘要（≤180 字），不保存完整结果集；
- 不保存模型思维链，只保存工具调用与可观测输出；
- 证据表保存结果摘要、必要数值与验证上下文，不复制原始行；
- Trace 写入失败不阻断分析结果，但会写入 `trace_persisted=false`、
  `trace_persist_error` 并记录 `trace_persist_failed` 事件，便于发现
  「执行成功但不可追溯」的状态。

## 8. 验收

测试覆盖：

- 成功 trace 的 steps / evidence 落库与读取；
- 失败节点保留 error_message；
- 任务详情能通过 `trace_id` 找到整条链路；
- v1 查询包含 intent / sql_validation / sql_execution / conclusion；
- 业务参数错误会产生 failed trace；
- 报告 trace 包含 `evidence_validation` 节点，证据状态与 claim 一致；
- 证据上下文（指标 / 时间 / 维度 / 过滤 / 数值）持久化后可读回；
- Trace 写入失败会出现在结果字段与产品事件中，不静默吞掉。

边界：

- 随机抽取 20 次任务还原链路是人工验收口径，仓库内以自动化测试覆盖同类断言；
- 跨进程 / 分布式链路未实现（单机 SQLite 场景）；
- `agent_trace_steps.token_usage` 只有模型调用节点有值，规则分析为 null。
