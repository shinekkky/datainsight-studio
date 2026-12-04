# 工程化加固记录（2026-12）

> 记录一次全项目审计后的 P0 修复、链路贯通与验收口径。
> 代码：`backend/`、`tests/`；测试命令：`pytest -q`。

## 1. 审计基线

- 基线测试：120 passed（改造前）。
- 当前测试：343 passed（含新增 SQL 安全、指标语义、Evidence、结构化 Claim、A/B、Task/Trace/Telemetry、Data Loader、支付成功过滤真实 WHERE 校验、自连接别名安全用例）。
  - 263：最终收尾前基线；317：最终收尾阶段历史快照；339：支付过滤语义加固后；343：自连接别名安全加固后。
- 改造原则：保留现有架构与 API 主契约；修复真实缺陷；新增能力必须接入真实调用链；不以删除测试或放宽断言换取通过。

## 2. P0 修复

### 2.1 SQL 执行层安全

- `backend/tools/sql_executor.py` 在真实执行时安装 SQLite `authorizer`：
  - 只放行 `SELECT / READ / FUNCTION / RECURSIVE`；
  - 拒绝写入、DDL、ATTACH、DETACH、PRAGMA；
  - 表读取必须在授权清单内；直接读取 `sqlite_master` / `_meta_tables` 一律拒绝；
  - 递归 CTE 名由 SQL 文本显式声明后放行。
- 前置 `SQLValidator` 保留为结构化诊断；authorizer 是最终执行约束。
- `max_rows` / `timeout_seconds` 做边界校验；超时抛 `QueryTimeoutError`；连接、游标、progress handler、authorizer 在 finally 清理。

### 2.2 指标语义

- `metric_bindings.py` 不再匹配 SQL 文本或 `SELECT ... AS` 别名，而是用
  `EXPLAIN + authorizer` 收集 SQLite **实际读取的表和列**。
- 比率指标检查分子/分母字段与公式方向（必须包含除法，分子在前）；预计算列缺少来源元数据时返回 `unknown`，不强行通过。
- 一个 question 同时包含多个指标时逐个校验，避免只检查第一个。

### 2.3 结果校验

- `relative_lift` 不再限制 0–1；负变化合法。
- p 值、CTR/CVR/share、百分数字段分别区间校验。
- NaN / Infinity、空漏斗、缺失分群占比、缺失实验统计量、截断均进入 reliability。

### 2.4 A/B 实验

- 以 `experiment_assignments` 的全部随机分流用户为样本，`LEFT JOIN` 成功支付订单。
- 未下单用户 GMV / 订单数为 0，留在分母中；SRM 使用完整样本。
- 订单限定在实验窗口内；退款从 GMV 扣除，取消订单排除；额外 variant 不会被静默丢弃。
- alpha/置信水平从实验配置读取；使用 Welch t 检验；小样本（每组 <30）或退化样本不给出 ship 结论。
- 缺少分流表时返回 `insufficient_data`，不伪造完整样本。
- 当前演示数据主指标提升不显著，决策为 `hold`；这是统计结论，不是功能失败。

### 2.5 Evidence

- 四级状态：`evidence_matched / calculation_verified / claim_verified / needs_review`。
- Evidence 带指标、时间范围、维度、过滤条件、数值样本；可序列化恢复。
- 计算式限制长度、AST 节点数、括号深度、数值大小、乘方指数；拒绝 NaN / Infinity / 除零。
- LLM 最终回答优先解析结构化 `claims`，引用当前任务真实 `EV-xxx`；解析失败/缺字段才回退 `claims_from_text` 启发式匹配，启发式 `verified` 恒为 0，不能当作结论准确率。
- Trace 的 `agent_evidence` 持久化验证上下文，而不只是摘要。

### 2.6 报告

- `generation_status` 与 `evidence_status` 分离；事实结论与行动建议分开统计。
- 报告写入与任务收尾使用同一事务；Trace 失败写入 `trace_persisted=false` /
  `trace_persist_error` 并记录事件。
- 必需章节按 `report_type` 校验；空数据、缺失 p 值、无效 task_id 明确失败。
- 报告编号精确到毫秒+微秒片段；Markdown 表格处理竖线与换行。

## 3. 链路贯通

用户请求 → Task（start/finish/超时回收）→ Agent → SQL 校验（含指标语义）
→ 只读执行 → 结果校验 → Evidence/Claim → 回答/报告 → History → Trace
（含证据上下文）→ Telemetry → 返回。

- Task 只允许合法终态，重复 finish 不覆盖终态；长期 running 自动标记 timeout。
- History 区分“没有结果”与“结果为空”，限制超大 result_json。
- Telemetry 自动记录 task / SQL 生成 / 校验 / 执行 / 结果校验 / 报告 / 模型调用 / 反馈；
  无样本指标返回 `null`，不伪装 0%；同一 task 的重复 started/completed 事件按 task_id 去重。

## 4. 不能声称的能力

- 不是生产级权限体系：没有字段级/行级权限、查询成本治理、数据库只读账号。
- 不是真实业务数据：所有数值来自合成演示数据。
- Evidence 校验只证明“结论与查询结果一致”，不证明业务因果。
- Benchmark 60/60 是可靠性层接受期望 SQL，不代表任意问题的 NL2SQL 正确率。
- LLM Agent 需要 API key；离线测试使用 fake client，未默认运行真实模型评测。


## 5. 最终收尾（2026-12-03）

- Evidence 增加 `schema_version` / `field_value_lists`；移除「字段匹配失败回退全量数字」通道；旧版证据只能 `needs_review`。
- Claim 增加 `calculation_safe`；`calculation_verified` 必须完成数值复现；baseline 只能来自显式基线语义。
- LLM Agent 最终回答支持结构化 `claims` 代码块，接入现有 `EvidenceValidator`；虚构/旧任务 Evidence、错误指标、缺失 metric、非法 JSON 均降级为 `needs_review`。
- 指标绑定拆分为 `field_binding_status` / `formula_status` / `semantic_status`；新增 CTR 别名方向、AVG(行级比率)、整数除法、营收支付成功过滤检查。
- SQL 执行新增参数绑定错误显式化、LIKE/GLOB 白名单、连接/进度处理器清理、并发与 CTE/视图边界测试。
- Trace 证据保留 `schema_version` / `field_value_lists`；LLM 任务可通过 task_id 查询完整 Trace。
- 成本记录新增 `usage_source` / `pricing_version` / `used_default_price`；报告新增 `cache_hit_rate`、真实/估算 usage 分组。
- A/B 报告用户级分母包含未下单用户；退款/取消/支付失败统一口径；SRM 按配置分流比例；基线为 0 的相对提升返回不可计算。
- **没有 CI 工作流**；343 项结果为本地 `pytest -q` 实测，不能写成 CI 通过。
