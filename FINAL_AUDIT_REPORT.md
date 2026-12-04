# FINAL_AUDIT_REPORT — DataInsight Studio 最终收尾审计

> 审计时间：2026-12-03
> 基线：`main` @ `b08c62f`，263 passed（见 `FINAL_AUDIT_BASELINE.md`）
> 最终收尾阶段快照：`317 passed, 0 failed, 0 skipped`（历史，见 `FINAL_TEST_REPORT.md`）
> 支付过滤语义加固后：339 passed；自连接别名安全加固后（当前最终）：`343 passed, 0 failed, 0 skipped`
> 本轮新增测试：最终收尾 54 项 + 支付过滤 22 项 + 自连接别名 4 项 = 80 项；原有 263 项全部保留并通过。

## 1. 结论摘要

本轮没有重写架构，而是在现有 Agent / Evidence / Trace / 成本 / A/B 链路上完成可信度闭环与边界加固。最重要的变化是：

1. **Evidence 不再靠“数字碰巧相同”验证事实**：移除结构化字段失败后的全量数字回退；observed 必须绑定指标字段，baseline 必须有基线语义。
2. **Claim 的 calculation 与 observed 不再脱钩**：`calculation_safe` 与 `calculation_verified` 分离；常量表达式不能证明观测值正确。
3. **LLM 最终回答接入结构化 Claim**：只允许引用当前任务真实 `EV-xxx`；解析失败、虚构 ID、缺 metric 均降级为 `needs_review`。
4. **指标语义拆成三状态**：字段绑定、公式、综合语义分别展示；unknown 不伪装 verified。
5. **Trace / Task / Report / Telemetry / 成本 / A/B 的口径和去重规则明确化**，并有回归测试锁定。
6. **没有 CI 工作流**，本轮没有伪造 CI 状态；最终测试数字全部来自本地实测。

## 2. 逐模块审计表

| 模块 | 问题 | 优先级 | 修改文件 | 测试结果 | 最终状态 |
|---|---|---|---|---|---|
| Evidence | GMV 观测值可被 user_count 等同值字段误匹配；字段匹配失败后退回全量 `numbers` | P0 | `backend/validators/evidence_validator.py`、`tests/test_evidence_validation.py` | 新增反例通过；原 Evidence 测试全部通过 | 已修复 |
| Evidence | `observed_value` / `baseline_value` 可跨证据或复用同一指标字段拼接 | P0 | `backend/validators/evidence_validator.py` | 跨证据/基线语义反例通过 | 已修复 |
| Evidence | GMV 等非比率指标被无条件做 ×100/÷100 换算 | P0 | `backend/validators/evidence_validator.py` | GMV=10000 vs 100 反例通过 | 已修复 |
| Evidence | 多 Evidence 时间范围/维度混合 | P0 | `backend/validators/evidence_validator.py`、`tests/test_evidence_validation.py` | 混合时间范围测试通过 | 原本已有上下文检查，新增测试验证通过 |
| Evidence | 旧版 Evidence 无字段语义仍可能 verified | P1 | `backend/validators/evidence_validator.py`、`backend/tracing/trace_repository.py` | 旧版证据只能 needs_review；Trace 保留 schema_version / field_value_lists | 已修复 |
| Evidence | 重复 Evidence ID 静默覆盖；非法序列化结构被静默接受 | P1 | `backend/validators/evidence_validator.py` | 重复 ID / 非法结构测试通过 | 已修复 |
| Claim | `calculation="1"` 等安全表达式被当作观测值正确 | P0 | `backend/validators/evidence_validator.py`、`tests/test_evidence_validation.py` | 常量表达式反例通过；`calculation_safe` 与 `calculation_verified` 分离 | 已修复 |
| Claim | 基线为 0 时相对变化未明确为不可计算 | P0 | `backend/validators/evidence_validator.py`、`backend/experiments/metric_analysis.py` | baseline=0 测试通过；相对提升返回 None | 已修复 |
| Agent | LLM 最终回答只有启发式数字匹配，不能引用真实 Evidence ID | P1 | `backend/agents/llm_sql_agent.py`、`tests/test_structured_claims.py` | 结构化 Claim 正例/反例 8 项通过 | 已修复 |
| Agent | 虚构/旧任务 Evidence、缺 metric、非法 JSON 可能导致误判或崩溃 | P1 | `backend/agents/llm_sql_agent.py` | 8 项结构化契约测试通过；非法 JSON 不崩溃 | 已修复 |
| Agent | 行动建议与事实结论混用验证标准 | P1 | `backend/agents/llm_sql_agent.py`、`backend/validators/evidence_validator.py` | 建议只标记 `recommendation_supported`，`claim_verified=false` | 原本已有语义区分，新增测试验证通过 |
| Metric | 字段存在即被当作公式正确；CTR 反向公式/AVG 行级比率/整数除法未识别 | P1 | `backend/validators/metric_bindings.py`、`backend/validators/sql_validator.py`、`tests/test_validation_semantics.py` | 6 项语义反例通过；三状态独立展示 | 已修复 |
| Metric | 营收缺少支付成功过滤仍 verified；预计算列来源未知 | P1 | `backend/validators/metric_bindings.py` | 营收过滤反例通过；预计算列仍 unknown | 已修复/原有 unknown 保留 |
| SQL 安全 | CTE / 视图 / 内部表 / 参数 / 函数 / 清理 / 并发边界缺少验收 | P1 | `backend/tools/sql_executor.py`、`tests/test_sql_security.py` | 新增 10 项边界测试通过；参数错误显式 ValueError；LIKE/GLOB 放行 | 原本大部分已实现，新增测试验证并修复参数/LIKE 缺口 |
| Trace | LLM Agent 直接调用只存在内存 Trace；Task 无法查完整链路 | P1 | `backend/tracing/trace_repository.py`、`tests/test_task_trace_telemetry.py` | API `_run_tracked` 路径 Trace 可查；LLM 节点/证据/claims 落库 | 原本 API 已持久化，新增端到端测试验证通过 |
| Task / Report | 重复 finish、并发 finish、Trace 失败反向影响任务状态 | P1 | 既有实现 + `tests/test_task_trace_telemetry.py` | 重复/并发 finish、Trace 失败仍 success 测试通过 | 原本已实现，新增测试验证通过 |
| Report | generation_status 与 evidence_status 混用 | P1 | `backend/analysis/reports.py`、`tests/test_task_trace_telemetry.py` | 生成完整但证据待复核时两状态分离 | 原本已实现，新增测试验证通过 |
| Telemetry | 把事件数当任务数；同一 task 多次 started/completed/failed 重复计数 | P1 | `backend/analysis/telemetry.py`、`tests/test_task_trace_telemetry.py` | task_id 去重 + 最后终态规则测试通过 | 已修复 |
| Token / 成本 | 真实 API usage 与估算值混在一起；无 pricing_version；未知价格不可追溯 | P1 | `backend/optimization/cost_tracker.py`、`model_pricing.py`、`tests/test_optimization.py` | 真实/估算分组、cache_hit_rate、pricing_version、default 价格标记测试通过 | 已修复 |
| Token / 成本 | 缓存键不含参数；非法 token 被接受 | P1 | `backend/optimization/cache_manager.py`（既有实现）、`cost_tracker.py` | 参数缓存键测试通过；负值/布尔/NaN token 拒绝 | 原本已有参数键，新增测试验证；token 校验已修复 |
| A/B | 未下单用户被排除出报告分母；退款/取消/失败口径不统一 | P1 | `backend/experiments/experiment_report.py`、`metric_analysis.py`、`tests/test_benchmark_and_experiments.py` | 非下单用户分母、退款/取消/失败测试通过 | 已修复 |
| A/B | 重复用户进入多个组；SRM 硬编码 50/50；alpha 未贯穿护栏；基线 0 返回 0% | P1 | `backend/agents/business_ops.py`、`backend/experiments/metric_analysis.py`、`experiment_report.py` | 重复分流拒绝、配置化 SRM、alpha 传递、相对提升 None 测试通过 | 已修复 |
| CI | 仓库没有 GitHub Actions / 其他 CI 配置 | P1 | 无 | 本地 `pytest -q` 343 passed；无法报告 CI 通过 | 未解决（明确记录，不冒充） |
| 文档 | README 测试数、可信度边界、Token/A/B 口径与实际不一致 | P1 | `README.md`、`docs/technical/engineering_hardening.md`、`docs/product/product_evaluation.md`、`docs/interview.md`、`docs/product/PRD_v1.0.md` | 测试数更新为 343（263→317→339→343，保留历史快照）；新增边界说明 | 已更新 |

## 3. 关键设计决策

### 3.1 为什么移除“数字回退”而不是只加字段

旧逻辑在字段级匹配失败后会回退到证据的全量 `numbers`。这会让 `user_count=880` 通过 `GMV=880`，也会让 `relative_change/share` 冒充 GMV 原值。正确做法不是加更多字段别名，而是**没有字段语义就不判定 verified**。评测端的 Oracle 也同步改为“只对能绑定指标的字段声明 metric”，不通过放宽校验来保持 60/60。

### 3.2 为什么区分 `calculation_safe` 和 `calculation_verified`

可安全求值只说明表达式不会执行任意代码；它不说明表达式与 observed/baseline 有任何数值关系。现在：

- `calculation_safe`：AST 安全求值是否成功；
- `calculation_verified`：表达式结果必须能复现 observed 或相对变化。

`calculation="1"` 在 observed=880 时只会安全、不会验证通过。

### 3.3 为什么指标语义拆三状态

字段存在不等于公式正确。`field_binding_status` 通过后，仍需 `formula_status` 检查分子/分母方向、聚合方式、整数除法风险；任一步无法证明时 `semantic_status=unknown`，不冒充 verified。

### 3.4 为什么 A/B 报告要传入 assignments

只按订单汇总会把未下单用户从分母删除，制造选择偏差。`variant_metric_summary` / `variant_user_values` 现在可接收 `experiment_assignments`，未下单用户以 0 进入人均 GMV / 人均订单分母；AOV 仍只对下单用户有定义。

## 4. 修改文件清单

### 后端

- `backend/validators/evidence_validator.py`
- `backend/validators/metric_bindings.py`
- `backend/validators/sql_validator.py`
- `backend/validators/__init__.py`
- `backend/agents/llm_sql_agent.py`
- `backend/agents/business_ops.py`
- `backend/analysis/reports.py`
- `backend/analysis/telemetry.py`
- `backend/experiments/metric_analysis.py`
- `backend/experiments/experiment_report.py`
- `backend/optimization/cost_tracker.py`
- `backend/optimization/model_pricing.py`
- `backend/tools/sql_executor.py`
- `backend/tracing/trace_repository.py`
- `evaluation/benchmark.py`

### 测试

- `tests/test_evidence_validation.py`
- `tests/test_structured_claims.py`（新增）
- `tests/test_validation_semantics.py`
- `tests/test_sql_security.py`
- `tests/test_task_trace_telemetry.py`
- `tests/test_optimization.py`
- `tests/test_benchmark_and_experiments.py`

### 文档

- `README.md`
- `FINAL_AUDIT_BASELINE.md`（新增）
- `FINAL_AUDIT_REPORT.md`（本文件）
- `FINAL_TEST_REPORT.md`（新增）
- `docs/technical/engineering_hardening.md`
- `docs/product/product_evaluation.md`
- `docs/product/PRD_v1.0.md`
- `docs/interview.md`

## 5. 未解决 / 暂缓问题

1. **CI 未接入**：仓库没有 `.github/workflows/`。README 已明确写“没有 CI”，测试徽章是静态数字。
2. **LLM 结构化 Claim 仍是提示词约定**：当前通过最终回答的 `claims` 代码块解析，不是 tool_use 强约束；模型不遵守时会回退启发式，启发式只能 `needs_review`。
3. **LLM Evidence 的时间/维度元数据未自动从 SQL 推导**：Claim 声明 time_range/dimensions 而 Evidence 缺少时会被拒绝；这是保守行为，但也意味着部分本来正确的结论会进入待复核。
4. **指标公式校验是轻量文本规则**：不是完整 SQL AST / 指标编译器；retention / repurchase_rate 的公式未直接验证，仅验证字段依赖；复杂 SQL 可能返回 unknown。
5. **SQL 沙箱不是生产级**：没有字段级/行级权限、租户隔离、数据库只读账号、查询成本治理。authorizer 只解决当前 SQLite 演示环境的只读约束。
6. **Query Cache 没有租户隔离**：当前单租户演示；未来多租户必须把租户加入缓存键。
7. **未跑完整 60 条 LLM Benchmark**：没有默认调用真实模型（按条计费）；60/60 是 Oracle 可靠性层结果，不等于 NL2SQL 正确率。
8. **A/B 数据是合成数据**：统计实现和口径已加固，但结论不能外推为真实业务效果；当前主指标不显著，“继续观测”是统计结论。
9. **成本为演示价格**：`config/model_pricing.json` 是 demo 配置；没有真实供应商账单。Prompt 压缩 token 是字符估算，不是 tokenizer 实测。
10. **未做真实用户可用性测试**：文档只保留方案与模拟走查，不报告虚构用户数据。
11. **历史文档仍有 V1 测试数**：`docs/product/roadmap_and_iteration.md` 等版本记录保留当时的 61 项快照；当前口径以 README / 本报告 343 项为准（317 为最终收尾阶段历史快照）。

## 6. 简历描述建议（可直接改写）

> 以下是基于本项目真实实现与测试的建议表述；不要写成真实生产准确率或成本下降。

- **可信度闭环**：为 LLM 数据分析 Agent 设计 Evidence/Claim 校验闭环——Evidence 字段语义绑定、observed/baseline 同证据约束、baseline 显式语义、calculation 数值复现；无字段语义/旧版证据强制 `needs_review`。新增 54 项回归测试，测试总数 263 → 317（最终收尾阶段）。
- **支付成功过滤语义**：`revenue`/`arpu` 必须在顶层 WHERE 有 `pay_status='success'`；`failed`、`!=`、SELECT/GROUP BY 出现、JOIN ON、CTE/子查询、自连接别名不匹配均不通过；多表按贡献金额字段分别校验。新增 22+4 项测试，测试总数 317 → 343（当前最终）。
- **指标语义治理**：把 SQL 口径校验拆为字段绑定、公式、综合语义三状态；识别 CTR 分子分母反转、AVG(行级比率)、SQLite 整数除法、营收缺少支付成功过滤等风险，无法确认时返回 unknown 而非 verified。
- **Agent 执行可追溯**：LLM 最终回答输出结构化 Claim，只允许引用当前任务真实 Evidence ID；Task → Trace → SQL/校验/Evidence → Report 全链路可查，Trace 持久化失败不改变已完成任务状态。
- **成本与实验口径**：模型调用区分 API 真实 usage / 字符估算 / 缺失，记录 pricing_version 与缓存命中率；A/B 报告以全部分流用户为分母，统一退款/取消/支付失败口径，SRM 按配置比例检查，alpha 贯穿显著性、CI 与护栏。
