# DataInsight Studio 产品文档

> 这组文档回答产品问题：**为谁做、解决什么、怎么设计、如何验收、效果如何。**
> 工程实现与架构说明见仓库根目录 README、[docs/PROTOTYPE.md](../PROTOTYPE.md)、
> [docs/interview.md](../interview.md) 与 V2 工程文档
> [agent_reliability.md](../technical/agent_reliability.md)、
> [agent_trace.md](../technical/agent_trace.md)、
> [cost_optimization.md](../technical/cost_optimization.md)、
> [evaluation_report_v2.md](../technical/evaluation_report_v2.md)。

## 先读这三条声明

1. **用户与场景是产品设计假设。** 本项目尚未完成正式用户访谈或可用性测试，文中的用户角色、痛点和优先级来自设计推理与项目复盘，不是经过验证的研究结论。
2. **数据是合成演示数据。** 所有分析结果、评测数字都是项目评测，不代表真实企业业务提升。
3. **"已实现 / 部分实现 / 规划中"分开标注。** 规划内容不会写成已完成的历史。

## 文档地图

| 文档 | 回答的问题 | 主要读者 |
|---|---|---|
| [user_research_and_requirements.md](user_research_and_requirements.md) | 目标用户是谁？他们在什么场景下遇到什么问题？需求优先级怎么定？ | 产品、面试官 |
| [personas.md](personas.md) | 三类用户的假设画像：目标、行为、痛点、频率、典型任务 | 产品、设计、面试官 |
| [product_user_flow.md](product_user_flow.md) | 用户从进入到拿到结论走哪条路径？失败、空结果、数据不足时怎么办？ | 产品、设计、研发 |
| [PRD_v1.0.md](PRD_v1.0.md) | V1.0 做什么、不做什么？每个页面的功能、交互、数据与验收标准是什么？ | 产品、设计、研发、验收 |
| [product_evaluation.md](product_evaluation.md) | 怎么证明产品可用、结论可信、体验可接受？当前证据能证明什么、不能证明什么？ | 产品、研发、面试官 |
| [scenario_walkthrough.md](scenario_walkthrough.md) | 模拟三类用户角色走三个任务，发现了哪些交互问题？ | 产品、设计、面试官 |
| [page_prd_consistency.md](page_prd_consistency.md) | 九个页面与 PRD 是否一致？哪些已补齐、哪些仍是差距？ | 产品、设计、验收 |
| [roadmap_and_iteration.md](roadmap_and_iteration.md) | 已经发生过哪些迭代？下一版准备做什么？哪些只是规划？ | 产品、面试官 |
| [../technical/agent_reliability.md](../technical/agent_reliability.md) | 结论为什么可信？SQL / 结果 / 证据三层怎么校验？ | 研发、面试官 |
| [../technical/agent_trace.md](../technical/agent_trace.md) | 怎么从 trace_id 还原执行步骤、失败原因与证据？ | 研发、面试官 |
| [../technical/cost_optimization.md](../technical/cost_optimization.md) | Token 花在哪？四项优化各自省了多少、口径是什么？ | 研发、面试官 |
| [../technical/evaluation_report_v2.md](../technical/evaluation_report_v2.md) | 60 条 Benchmark 与对照实验证明了什么、不能证明什么？ | 研发、面试官 |

## 推荐阅读顺序

- **面试前 10 分钟**：本页 → `user_research_and_requirements.md` 的"目标用户 / 三个场景 / 需求表" → `personas.md` 的三张假设画像 → `PRD_v1.0.md` 的"功能范围 / 验收标准" → `product_evaluation.md` 的"能证明 / 不能证明"。
- **评审或开发前**：`PRD_v1.0.md` 全文 → `product_user_flow.md` 的异常流程 → 对应页面的实现文件。
- **复盘时**：`roadmap_and_iteration.md` → `product_evaluation.md` 的评估记录表。

## 文档状态

| 文档 | 状态 | 最后更新 |
|---|---|---|
| user_research_and_requirements.md | 设计假设，待验证 | 2026-11-24 |
| personas.md | 假设画像，待访谈验证 | 2026-11-24 |
| product_user_flow.md | 主流程已实现；部分异常状态为规划 | 2026-11-24 |
| PRD_v1.0.md | V1.0 需求基线 | 2026-11-24 |
| product_evaluation.md | 项目评测记录；无真实用户测试 | 2026-11-24 |
| scenario_walkthrough.md | 模拟用户场景走查，不是真实用户可用性测试 | 2026-11-24 |
| page_prd_consistency.md | 逐页核查记录；差距单独列出 | 2026-11-24 |
| roadmap_and_iteration.md | 已发生 + 规划分开记录 | 2026-11-24 |
| ../technical/agent_reliability.md | V2 已实现；边界明确 | 2026-12-02 |
| ../technical/agent_trace.md | V2 已实现；单机 SQLite 场景 | 2026-12-02 |
| ../technical/cost_optimization.md | V2 已实现；价格为演示配置 | 2026-12-02 |
| ../technical/evaluation_report_v2.md | 已运行并保存原始结果 | 2026-12-02 |

## 企业级治理设计（Designed，未实现）

| 文档 | 内容 |
|---|---|
| [../technical/enterprise_governance_design.md](../technical/enterprise_governance_design.md) | 治理总览：RBAC、多租户、审计、实施阶段 |
| [../technical/rbac_permission_design.md](../technical/rbac_permission_design.md) | 角色、权限矩阵、数据范围、校验流程 |
| [../technical/multi_tenant_design.md](../technical/multi_tenant_design.md) | 租户模型、隔离方案、SQL Agent 绕过风险 |
| [../technical/audit_log_design.md](../technical/audit_log_design.md) | 审计表、事件清单、敏感信息策略 |

> 以上为设计文档，代码尚未实现；README 标注为 Designed。

## 与实现的对应关系

| 产品概念 | 实现位置 |
|---|---|
| 9 个页面（含执行 Trace） | [frontend/product/](../../frontend/product/) |
| 自然语言问答 v1/v2 | [backend/agents/sql_agent.py](../../backend/agents/sql_agent.py)、[llm_sql_agent.py](../../backend/agents/llm_sql_agent.py) |
| 指标口径单一事实源 | [backend/analysis/metrics_catalog.py](../../backend/analysis/metrics_catalog.py) |
| 异动 / 漏斗 / 留存 / 分层 / 实验 | [backend/agents/business_ops.py](../../backend/agents/business_ops.py) |
| 统一分析任务号 | [backend/analysis/tasks.py](../../backend/analysis/tasks.py) |
| 智能报告 | [backend/analysis/reports.py](../../backend/analysis/reports.py) |
| 产品埋点与反馈 | [backend/analysis/telemetry.py](../../backend/analysis/telemetry.py) |
| SQL 安全执行 | [backend/tools/sql_executor.py](../../backend/tools/sql_executor.py) |
| 评测集与一致性检查 | [evaluation/](../../evaluation/) |

> 旧文档 [docs/PRD.md](../PRD.md) 与 [docs/PRODUCT_EVALUATION.md](../PRODUCT_EVALUATION.md) 保留为设计过程稿；产品需求的权威版本以本目录 `PRD_v1.0.md` 为准。
