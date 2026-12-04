# DataInsight Studio

> **面向业务团队的智能数据分析与决策工作台。**
> 自然语言取数 · 指标口径知识库 · 异动/漏斗/留存/分层 · A/B 实验评估 · 智能报告 · 效果评测

![Python](https://img.shields.io/badge/python-3.10+-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688)
![SQLite](https://img.shields.io/badge/DB-SQLite-003B57)
![Tests](https://img.shields.io/badge/tests-343%20passed-brightgreen)
![Product](https://img.shields.io/badge/product-9%20pages%20%2F%204%20modules-0f8b8d)
![Eval](https://img.shields.io/badge/eval-v1%206%2F6%20%C2%B7%20benchmark%2060-6b4fbb)
![V2](https://img.shields.io/badge/V2-reliability%20%2F%20trace%20%2F%20cost%20%2F%20eval-0f8b8d)

---

## 这不是一个只会在终端里跑 SQL 的 Demo

DataInsight Studio 从一个 SQL Agent 项目出发，升级成一套**完整的产品方案**：
它回答"谁、在什么场景、为什么需要、怎么验证效果"，并把取数、分析、实验、报告串成一条闭环。

**一句话**：让不会写 SQL 的业务人员，用自然语言把数据查出来、分析清楚、验证结论，并生成可复核的报告。

> 数据为合成演示数据；所有评测结果均为项目评测，**不代表真实企业业务提升**。

---

## 1. 产品定位

### 目标用户

> 以下是产品设计假设，尚未完成真实用户访谈或可用性测试；详见 [docs/product/user_research_and_requirements.md](docs/product/user_research_and_requirements.md)。

| 用户角色 | 主要需求 | 目前遇到的问题 |
|---|---|---|
| 业务运营人员 | 查看经营情况、发现异常、分析原因 | 不熟悉 SQL，临时取数依赖数据人员 |
| 业务分析人员 | 指标分析、漏斗、留存、实验评估 | 分析流程分散，指标口径不统一 |
| 业务管理者 | 查看经营结论、了解问题、辅助决策 | 需要反复查看报表，缺乏分析证据 |

### 用户需求与产品方案

| 用户需求 | 用户痛点 | 产品解决方案 | 优先级 |
|---|---|---|---|
| 快速获取经营指标 | 需要反复找数据人员取数 | 自然语言数据问答 | P0 |
| 理解指标口径 | 不同报表口径可能不一致 | 指标中心与口径说明 | P0 |
| 发现业务异常 | 只能看到指标变化，难以定位原因 | 异动诊断 | P0 |
| 分析用户转化 | 漏斗分析需要手动处理数据 | 漏斗分析模块 | P1 |
| 评估实验效果 | 缺少统计检验和护栏分析 | A/B 实验模块 | P1 |
| 输出业务结论 | 分析结果分散，难以沉淀 | 智能报告 | P1 |

> P0 是首个版本必须解决的核心需求，P1 是重要增强功能。

---

## 2. 产品信息架构（4 个模块 / 9 个页面）

| 模块 | 解决什么 | 页面 | 核心能力 |
|---|---|---|---|
| **01 数据洞察工作台** | 一打开就知道经营怎么样、哪里要关注 | 工作台首页 | 经营总览、KPI、趋势、异常提醒、快捷入口、最近分析 |
| **02 智能数据分析** | 不会 SQL 也能取数并理解口径 | 智能问答 | 自然语言问答、指标口径、SQL 查询、结果解释 |
| **03 业务分析工具** | 把"查数"升级为"分析清楚" | 指标分析、A/B 实验 | 异动诊断、漏斗、留存、分层、多维、实验评估 |
| **04 分析资产管理** | 结论能沉淀、口径能统一、质量可度量 | 指标中心、智能报告、评测与质量、执行 Trace | 口径单一事实源、分析历史、报告、埋点、评测与可审计链路 |

### 01 数据洞察工作台

- **经营总览**：GMV / 订单 / 转化率 / 客单价，环比 + 趋势。
- **异常提醒**：指标异动、变化幅度、影响维度。
- **数据范围**：数据周期、来源、质量说明，避免"只看到一个数字"。
- **入口与回溯**：智能问答、异动诊断、漏斗、A/B、报告；最近分析可回看。

### 02 智能数据分析

- 自然语言 → SQL：v1 规则模板（免 key）+ v2 LLM Tool Calling（需 key）。
- 生成 SQL 前检索**表结构 + 指标口径 + 业务术语**，减少"查对数据、答错口径"。
- 回答基于真实查询结果，展示 SQL、执行过程、结果行、口径定义，可反馈、可加入报告草稿。
- 安全基线（演示环境）：只读 SELECT；DDL/DML 拒绝；5s 超时；200 行截断。
- 不能回答时明确说明：信息不足 / 数据不足 / 查询失败 / 不支持，并给出可点击的补充问法或调整建议，不编造结论。

### 03 业务分析工具

- **异动诊断**：把总变化拆解到城市、品类、城市×品类，贡献额之和恒等于总变化。
- **转化漏斗**：曝光 → 点击 → 下单，定位最大损耗环节。
- **留存复购**：Cohort 留存热力图、复购率、活跃天数分布。
- **用户/商家分层**：GMV 三档、帕累托集中度。
- **多维对比**：指标 × 城市/品类。
- **A/B 实验**：Welch t 检验、alpha 配置化、95% CI、MDE、SRM、护栏与决策建议；实验窗口、退款/取消订单、小样本与额外 variant 均有处理。

> 分析结果统一回答五个问题：变化是什么、集中在哪里、哪些因素可能相关、证据是什么、下一步做什么；相关不写成因果。

### 04 分析资产管理

- **指标中心**：统一口径的单一事实源，同时服务页面、RAG、报告与评测。
- **分析历史**：查询、诊断、漏斗、留存、分层、实验、报告共用统一任务号，可回溯到关联记录。
- **智能报告**：三类模板、结构化章节、每条建议绑定证据、Markdown 导出。
- **评测与质量**：NL2SQL 结果集评测、分析一致性检查、60 条 Benchmark、故障检出 A/B、埋点与反馈看板。
- **执行 Trace**：按 trace_id 还原节点、耗时、输入输出摘要、失败原因、重试与结论证据。

> 数据管理（CSV 上传 + 动态 schema）作为支撑能力，服务以上四个模块。

### V2 工程升级（四个模块）

| 模块 | 已实现 |
|---|---|
| **Agent 可靠性与可信度** | SQL 三层校验（只读/范围/口径）+ SQLite authorizer 执行层约束；指标语义按 SQLite 实际读取的表/列校验；结果质量校验；证据分级校验；执行状态机 |
| **Evidence / Claim 可信度闭环** | Evidence 持久化字段语义（`schema_version` / `field_value_lists`）；observed 必须绑定 claim.metric 字段；baseline 只能来自显式基线字段；禁止无字段语义的全量数字回退；旧版证据只能 `needs_review` |
| **指标语义三状态** | `field_binding_status` / `formula_status` / `semantic_status` 分离；CTR 方向、AVG(行级比率)、整数除法风险、营收支付成功过滤、预计算列来源未知均不冒充 verified |
| **LLM 结构化 Claim** | 最终回答附 `claims` 代码块，引用当前任务真实 `EV-xxx`；接入现有 `EvidenceValidator`；事实/建议分开；虚构/旧任务 Evidence、缺失 metric、非法 JSON 一律 `needs_review` |
| **执行链路可追溯** | `agent_traces / agent_trace_steps / agent_evidence` 三张表、task_id ↔ trace_id、失败节点留痕、证据上下文（指标/时间/维度/过滤）持久化、Trace 页面 |
| **Token 成本优化** | 配置化价格、调用级成本记录、Prompt 压缩、上下文裁剪、Schema/Query 两级缓存、规则优先路由；`usage_source=api/estimated/missing` 与 `pricing_version` 可追溯 |
| **Agent 效果评测** | 60 条 Benchmark（6 类 × 10）、五维评测、优化前后对照实验、故障检出 A/B |

### 核心用户流程

```mermaid
flowchart LR
  U["业务问题"] --> Q["自然语言提问 / 选择场景"]
  Q --> C{"时间、指标、维度是否完整?"}
  C -- "否" --> R["提示补充信息，不猜默认口径"]
  C -- "是" --> S["生成只读 SQL 并执行"]
  S --> V{"数据足够且验证通过?"}
  V -- "否" --> N["说明数据不足 / 证据不足，不下结论"]
  V -- "是" --> E["结论 + 证据 + 数据范围"]
  E --> A["下钻分析 / A/B 实验 / 生成报告"]
  A --> H["保存分析历史与反馈"]
```

### 实现状态说明

| 类别 | 内容 |
|---|---|
| ✅ Implemented（已实现） | 9 个页面、NL2SQL v1/v2、结构化 Claim 校验、经营分析、指标中心、统一分析任务号、智能报告（生成状态与证据状态分离）、执行 Trace、成本与缓存观测、60 条 Benchmark、343 项测试 |
| 🟡 Designed（设计完成，未实现） | **RBAC — Designed**、**Multi-tenancy — Designed**、**Audit logging — Designed**；三类角色与权限矩阵、假设画像、四模块信息架构 |
| 🔴 Planned（规划） | 真实数据源连接、真实用户可用性测试、字段级权限 / 查询成本治理 / 数据库只读账号 |

> 权限 / 多租户 / 审计目前只有设计文档（[docs/technical/](docs/technical/)），代码和数据模型尚未改造；
> README 与 PRD 不把它们写成已实现。

---

## 3. 产品截图

| 工作台首页 | 智能问答 |
|---|---|
| ![工作台首页](docs/images/home.png) | ![智能问答](docs/images/ask.png) |

| 指标分析 · 异动诊断 | A/B 实验 |
|---|---|
| ![异动诊断](docs/images/analysis-anomaly.png) | ![A/B 实验](docs/images/experiment.png) |

| 指标中心 · 口径详情 | 智能报告 · 可追溯 |
|---|---|
| ![指标中心](docs/images/metric-detail.png) | ![智能报告](docs/images/report.png) |

| 指标分析 · 转化漏斗 | 评测与质量 |
|---|---|
| ![转化漏斗](docs/images/analysis-funnel.png) | ![评测与质量](docs/images/quality.png) |

> 截图由可运行的 `/product/` 原型生成（1280px 桌面端），支持深色模式（`docs/images/home-dark.png`）。
> 「执行 Trace」页为新增页面（瀑布图 + 证据表），未截图；其余页面截图与 Figma 交接说明见 [docs/PROTOTYPE.md](docs/PROTOTYPE.md)。

---

## 4. 快速开始

```bash
pip install -r requirements.txt
python main.py
```

打开：

- **http://127.0.0.1:8020/product/** —— 产品工作台（推荐）
- http://127.0.0.1:8020/business —— 旧版经营分析技术页
- http://127.0.0.1:8020/ecommerce —— 电商经营诊断
- http://127.0.0.1:8020/legacy/sql-agent —— 旧版 SQL Agent 对比页

### 原型模式

直接打开 `frontend/product/index.html`：不启动后端也能点击核心页面，使用 `mock.js` 的演示数据。
顶部徽标会显示"原型模式 · 本地模拟数据"。

### LLM 模式（可选）

复制 `.env.example` 为 `.env`：

```bash
ANTHROPIC_API_KEY=你的key
ANTHROPIC_BASE_URL=中转地址   # 直连官方可留空
LLM_MODEL=模型名              # 可选
```

不配 key 时，v1 规则模式、经营分析、实验、报告、评测全部可用；v2 会返回明确提示。

---

## 5. 产品与工程文档

### 产品文档（建议先看）

| 文档 | 内容 |
|---|---|
| [docs/product/README.md](docs/product/README.md) | 产品文档地图与阅读顺序 |
| [docs/product/user_research_and_requirements.md](docs/product/user_research_and_requirements.md) | 目标用户、三个场景、需求优先级、待验证假设 |
| [docs/product/personas.md](docs/product/personas.md) | 三类用户的假设画像卡片（明确标注未经过访谈验证） |
| [docs/product/product_user_flow.md](docs/product/product_user_flow.md) | 主流程、系统不该回答的情况、六类异常流程、状态机 |
| [docs/product/PRD_v1.0.md](docs/product/PRD_v1.0.md) | 11 章 PRD：背景、目标、角色、场景、范围、功能、交互、数据、非功能、验收、风险 |
| [docs/product/product_evaluation.md](docs/product/product_evaluation.md) | 四层评估体系、结果记录表、能证明 / 不能证明 |
| [docs/product/scenario_walkthrough.md](docs/product/scenario_walkthrough.md) | 模拟用户场景走查（Scenario Walkthrough）：三任务、发现问题、优化建议（非真实用户可用性测试） |
| [docs/product/page_prd_consistency.md](docs/product/page_prd_consistency.md) | 八个页面与 PRD 逐页核查：已一致项、本轮补齐项、仍存在的差距 |
| [docs/product/roadmap_and_iteration.md](docs/product/roadmap_and_iteration.md) | 已发生迭代（对应 commit）与规划版本 |

### 治理设计（Designed，未实现）

| 文档 | 内容 | 状态 |
|---|---|---|
| [docs/technical/enterprise_governance_design.md](docs/technical/enterprise_governance_design.md) | 企业级治理总览：RBAC、多租户、审计、实施阶段 | Designed |
| [docs/technical/rbac_permission_design.md](docs/technical/rbac_permission_design.md) | 角色、功能权限矩阵、数据范围、校验流程、403 交互 | Designed |
| [docs/technical/multi_tenant_design.md](docs/technical/multi_tenant_design.md) | 租户模型、隔离方案、SQL Agent 绕过风险、缓存 / 导出隔离 | Designed |
| [docs/technical/audit_log_design.md](docs/technical/audit_log_design.md) | 审计表、事件清单、写入流程、敏感信息策略 | Designed |

> 这些是设计文档，不代表产品已支持企业级权限、多租户或审计。代码与数据模型尚未改造。

### 设计与工程文档

| 文档 | 内容 |
|---|---|
| [FINAL_AUDIT_BASELINE.md](FINAL_AUDIT_BASELINE.md) | ★ 2026-12 最终收尾：修改前基线（分支、依赖、263 tests） |
| [FINAL_AUDIT_REPORT.md](FINAL_AUDIT_REPORT.md) | ★ 2026-12 最终收尾：逐模块问题、修复状态与证据 |
| [FINAL_TEST_REPORT.md](FINAL_TEST_REPORT.md) | ★ 2026-12 最终收尾：基线 / 最终 / 新增 / 回归测试结果 |
| [docs/technical/engineering_hardening.md](docs/technical/engineering_hardening.md) | ★ 2026-12：P0 修复、链路贯通、测试与边界 |
| [docs/technical/agent_reliability.md](docs/technical/agent_reliability.md) | ★ V2：SQL 三层校验、结果校验、证据校验、执行状态机 |
| [docs/technical/agent_trace.md](docs/technical/agent_trace.md) | ★ V2：Trace 数据模型、任务关联、失败追踪、Trace 页面 |
| [docs/technical/cost_optimization.md](docs/technical/cost_optimization.md) | ★ V2：价格配置、四项优化、60 条对照实验与口径 |
| [docs/technical/evaluation_report_v2.md](docs/technical/evaluation_report_v2.md) | ★ V2：Benchmark 60、五维评测、故障检出 A/B、能证明/不能证明 |
| [docs/PROTOTYPE.md](docs/PROTOTYPE.md) | 原型说明、页面规格、交互状态、设计系统、Figma 交接清单 |
| [docs/METRICS.md](docs/METRICS.md) | 指标口径知识库：定义、公式、来源、负责人、口径坑位 |
| [docs/PRODUCT_EVALUATION.md](docs/PRODUCT_EVALUATION.md) | 评估方法详细版：离线评测、一致性评测、可用性测试脚本 |
| [docs/interview.md](docs/interview.md) | 面试技术讲解：架构、关键决策、高频问答 |
| [docs/PRD.md](docs/PRD.md) | 历史 PRD 稿（v0.9），保留设计过程；权威版本见产品文档中的 PRD v1.0 |

---

## 6. 效果评估（项目评测，非真实业务）

### 6.1 NL2SQL 正确率

`evaluation/cases.py` 提供 16 条「问题 → 期望 SQL」测试集，使用**结果集比对**
（execution accuracy，同 Spider 思路），而不是 SQL 文本匹配。

```bash
python -m evaluation.run_eval          # 只评 v1（免 key）
python -m evaluation.run_eval --llm    # 含 LLM（需 key）
```

| 模式 | case | 通过 | 正确率 |
|---|---:|---:|---:|
| v1 手写 SQL（适用 6 条） | 6 | 6 | 100% |
| v2 LLM（16 条） | 16 | 需 key | — |

> 16 条是项目内测试集，不能外推为"任意问题 100% 正确"。

### 6.2 分析结果准确率（一致性口径）

`evaluation/product_cases.py` 校验 10 项可验证性质：

贡献度守恒、漏斗单调、分层占比、A/B 完整分流样本/CI/SRM/护栏/决策一致性、
报告章节与生成/证据状态、建议证据、指标口径完整性、产品指标契约。

```bash
python -m evaluation.run_eval --product
curl -X POST 'http://127.0.0.1:8020/api/eval/run?mode=product'
```

当前结果：**10 / 10 通过**。

> 这是"结论自洽、可复核"的检查，不是人工逐条标注的准确率；人工金标集列入下一步。

### 6.3 产品指标

「评测与质量」页面实时展示：

| 指标 | 口径 |
|---|---|
| 任务完成率 | `completed / max(started, finished)`；无样本返回 `null` |
| SQL 生成 / 校验 / 执行 | 三个阶段分别计数；SQL 执行成功率 = 成功执行 / 确实生成 SQL 的请求 |
| 结果校验失败数 | `result_validation_failed` 独立埋点 |
| 平均任务耗时 | 完成事件的 `duration_ms` 均值；无样本 `null` |
| CSAT | 反馈 1-5 分均值；无反馈返回 `null`，不显示 0 |
| 报告生成成功率 | success / attempts |
| Token / 成本 | 从 `agent_traces` 实际模型调用记录聚合；无 token 记录时 `has_data=false` |
| 功能使用分布 | 按模块统计完成任务 |
| 有用率 | helpful / 有反馈 |

> 演示环境事件量小，指标用于验证埋点链路与口径，不代表真实用户表现。
> 所有无样本指标返回 `null` 并带 `has_data`，不会把「没有数据」伪装成 0%。
> 可用性测试方案见 [docs/PRODUCT_EVALUATION.md](docs/PRODUCT_EVALUATION.md)，**尚未招募真实用户，不报告测试结果**。

### 6.4 V2 工程评测（真实运行结果，2026-12-02）

60 条 Benchmark（6 类场景 × 10 条，期望 SQL 结果集比对）：

| 评测 | 结果 | 说明 |
|---|---:|---|
| 可靠性层（期望 SQL） | 60 / 60 | SQL / 结果 / 证据三层全部接受合法分析 |
| 规则 Agent v1 | 0 / 60 | 规则只覆盖 2 个意图；低分是能力边界，不是评测 bug |
| 故障检出 A/B · 语义/结果/证据 | 基线 0% → 增强 100% | 注入 9 个故障，全部拦截 |
| 故障检出 A/B · 安全类 | 100% → 100% | 旧只读正则已能拦截，不计为新增能力 |
| 合法用例误报 | 0 / 60 | 新增校验没有误杀正常分析 |
| Prompt 压缩（估算） | 59,686 → 26,465 tokens | 完整上下文节省 55.66%，不调用模型 |
| 上下文裁剪探针（200 行明细） | 19,653 → 1,994 tokens | 节省 89.85%；60 条聚合查询本身未触发裁剪 |
| Schema / Query Cache 第二轮 | 100% / 100% | 命中与 token 节省分开统计 |

```bash
python evals/build_benchmark.py                # 生成 60 条
python -m evaluation.experiment_runner --suite all
```

> token 为字符数 / 2 的估算值；价格配置带 demo 标记，不代表供应商报价；
> LLM 完整 60 条未默认运行（按条计费），支持 `--suite llm --limit N` 抽样。
> 详细口径与能证明 / 不能证明见 [docs/technical/evaluation_report_v2.md](docs/technical/evaluation_report_v2.md)。

---

## 7. 架构

### 产品模块架构（三层）

```mermaid
flowchart TB
  subgraph L1["用户交互层"]
    A1["数据洞察工作台"] --- A2["智能问答"]
    A2 --- A3["业务分析工具"]
    A3 --- A4["A/B 实验"]
    A4 --- A5["智能报告"]
  end
  subgraph L2["产品能力层"]
    B1["指标语义与口径"] --- B2["自然语言查询"]
    B2 --- B3["异动诊断"]
    B3 --- B4["漏斗 / 留存 / 分层"]
    B4 --- B5["实验评估"]
    B5 --- B6["报告与质量评估"]
  end
  subgraph L3["技术支撑层"]
    C1["数据源（CSV / SQLite）"] --- C2["只读 SQL 执行"]
    C2 --- C3["RAG 检索"]
    C3 --- C4["埋点与日志"]
    C4 --- C5["测试与评测"]
  end
  L1 --> L2 --> L3
```

### 调用链

```text
产品前端 /product/（9 个页面，零依赖 SVG/HTML 图表）
   │  fetch /api/*
   ▼
FastAPI（backend/api/main.py）
   ├── 智能问答
   │     ├── v1 SqlAgent（skill 注册表 → 参数化 SQL）
   │     ├── v2 LlmSqlAgent（Tool Calling，手工 agent loop，trace 可观察）
   │     │     └── RAG：表结构 + 业务术语 + 指标口径（压缩 + 缓存）
   │     └── /api/sql-agent/auto（规则优先，覆盖不了才调模型）
   ├── 可靠性层 validators（SQL 三层校验 / 结果校验 / 证据校验）
   ├── 执行状态机 agents/pipeline.py（节点 + 耗时 + 失败 + 重试）
   ├── 执行 Trace tracing/（agent_traces / steps / evidence）
   ├── 成本与优化 optimization/（价格配置 / 调用记录 / 压缩 / 缓存 / 路由）
   ├── 经营分析 BusinessOpsAgent（规则计算，可解释）
   │     ├── overview / anomaly / funnel / retention / dimension
   │     ├── segments（用户/商家）
   │     └── experiment（Welch t + CI + SRM + 护栏 + 决策）
   ├── 统一任务 analysis_tasks（task_id 关联历史 / 报告 / Trace）
   ├── 智能报告 reports.py（结构化章节 + 证据校验 + Markdown + 落库）
   ├── 指标中心 metrics_catalog.py（单一事实源）
   ├── 产品埋点 telemetry.py（事件 + 反馈 + 指标聚合）
   ├── 评测工作台 eval_runs + evals/benchmark_60.json
   └── 数据管理 upload.py（CSV 自动建表 + 类型推断）
   ▼
SQLite（data/processed/life_platform.db）
   ├── daily_metrics（112 行，日期×城市×品类）
   ├── users / shops / user_orders（合成明细）
   ├── analysis_tasks / analysis_history / reports（任务、历史、报告）
   └── 上传表（u_*）
```

### 关键设计决策

- **"SQL 从哪来"是唯一可替换点**：v1 规则与 v2 LLM 共享同一条执行链路。
- **SQL 执行唯一入口**：`backend/tools/sql_executor.py`，SQLite authorizer 强制只读 + 表授权 + 超时 + 行数上限。
- **分析用规则而非 LLM 黑盒**：结论必须能追到具体计算。
- **贡献度守恒**：城市/品类/交叉维度贡献额之和 = 总变化，有测试锁定。
- **实验先验证有效性**：SRM → 显著性 → 护栏 → 决策，而不是只看提升。
- **报告不让 LLM 自由写**：结构化章节 + 每条建议有证据。
- **任务号不是报告别名**：`analysis_tasks` 是独立实体，查询 / 诊断 / 漏斗 / 留存 / 分层 / 实验 / 报告共用同一 task_id，并关联历史或报告记录。
- **口径单一事实源**：指标中心同时服务页面、RAG、报告、评测。
- **测试与开发库隔离**：pytest 使用 `DI_DB_PATH` 临时库，不污染评测工作台。

### 统一分析任务号（Implemented）

| 能力 | 当前状态 |
|---|---|
| 报告编号 `RPT-...` | ✅ 已实现（报告元信息） |
| 查询 / 异动 / 漏斗 / 留存 / 分层 / 实验历史 | ✅ 已实现（`analysis_history.task_id`） |
| 所有分析类型共用 `task_id` | ✅ 已实现（`analysis_tasks`） |
| 报告 ↔ 分析记录关联 | ✅ 双向：`reports.task_id` / `analysis_tasks.report_id` |
| 任务与权限 / 多租户 / 审计结合 | 🔴 Planned |

> 任务号不是报告编号的别名：`analysis_tasks` 是独立实体，报告与分析历史引用同一个 `task_id`；
> 总览看板数据不写入任务账本，避免每次打开首页产生噪音任务。

---

## 8. API

```text
# 智能问答
GET  /api/sql-agent/query?question=...     # v1 手写 SQL
GET  /api/sql-agent/llm?question=...       # v2 LLM（需 key）
GET  /api/sql-agent/auto?question=...      # 规则优先，覆盖不了才调模型
GET  /api/sql-agent/schema

# 执行 Trace
GET  /api/traces?limit=50&status=&days=7
GET  /api/traces/{trace_id}
DELETE /api/traces/{trace_id}

# Token 成本 / 缓存 / Prompt 压缩
GET  /api/cost/report?days=30
GET  /api/cost/pricing
GET  /api/cache/stats?days=7
POST /api/cache/clear
GET  /api/optimization/prompt?question=...

# 60 条 Benchmark / 对照实验
GET  /api/benchmark
POST /api/benchmark/run?mode=oracle|v1|llm&limit=
POST /api/experiments/optimization
POST /api/experiments/guardrail
GET  /api/experiments/results/{name}

# 经营分析
GET  /api/business/overview
GET  /api/business/anomaly?metric=gmv&current_days=3&baseline_days=3
GET  /api/business/funnel?days=7&dimension=city
GET  /api/business/retention?days=7
GET  /api/business/dimension?metric=gmv&dimension=city
GET  /api/business/segments/users
GET  /api/business/segments/shops
GET  /api/business/experiment

# 指标口径
GET  /api/metrics
GET  /api/metrics/{key}

# 智能报告
POST /api/reports/generate?type=weekly&metric=gmv
GET  /api/reports
GET  /api/reports/{id}
GET  /api/reports/{id}/markdown
DELETE /api/reports/{id}

# 统一分析任务
GET  /api/tasks
GET  /api/tasks/{task_id}

# 产品埋点与反馈
POST /api/product/events
POST /api/product/feedback
GET  /api/product/metrics?days=30
GET  /api/product/feedback?limit=20

# 评测工作台
GET  /api/eval/runs
GET  /api/eval/runs/{id}
POST /api/eval/run?mode=v1|llm|product

# 数据管理
POST /api/data/upload
GET  /api/data/tables
GET  /api/data/schema?table=...
DELETE /api/data/tables/{name}
POST /api/data/scrape                      # 待开发占位（501）

# 分析历史
GET  /api/analysis/history
GET  /api/analysis/history/{id}
DELETE /api/analysis/history
```

---

## 9. 目录结构

```text
data/
├── raw/                       # 原始 CSV
└── processed/                 # 运行时 SQLite（gitignored）
backend/
├── api/main.py                # FastAPI：产品 API + 页面路由
├── agents/
│   ├── sql_agent.py           # v1 规则 SQL Agent
│   ├── llm_sql_agent.py       # v2 LLM Tool Calling Agent
│   ├── business_ops.py        # 经营分析：总览/异动/漏斗/留存/分层/实验
│   └── base.py                # 统一 AgentResponse
├── analysis/
│   ├── metrics_catalog.py     # 指标口径知识库
│   ├── reports.py             # 智能报告（含证据校验）
│   ├── tasks.py               # 统一分析任务实体（task_id ↔ trace_id）
│   ├── telemetry.py           # 产品埋点与反馈
│   └── history.py             # 分析历史
├── validators/                # ★ V2 可靠性层
│   ├── sql_validator.py       # 只读 / 范围 / 指标口径三层校验
│   ├── result_validator.py    # 空结果 / 越界 / 漏斗 / 贡献守恒
│   ├── evidence_validator.py  # 结论 ↔ 证据绑定与数值复核
│   └── metric_bindings.py     # 指标 ↔ SQL 字段规则
├── tracing/trace_repository.py # ★ V2 执行 Trace 持久化
├── optimization/              # ★ V2 成本与性能
│   ├── model_pricing.py       # 配置化价格与成本估算
│   ├── cost_tracker.py        # 调用级成本记录与聚合
│   ├── prompt_compressor.py   # 相关 schema 压缩
│   ├── context_manager.py     # 工具结果 / 多轮上下文裁剪
│   ├── cache_manager.py       # Schema / Query 缓存 + 数据版本失效
│   └── router.py              # 规则优先的模型调用策略
├── tools/sql_executor.py      # 只读 SQL 唯一执行入口（接入校验器）
├── skills/                    # v1 skill 注册表
├── database/                  # connection / schema / seed / upload
├── evaluation/report.py       # 评测工作台
└── mcp/server.py              # MCP server
config/model_pricing.json      # 模型价格配置（含 demo 标记）
evals/
├── benchmark_60.json          # ★ 60 条 Benchmark
├── build_benchmark.py         # 生成 benchmark
└── results/                   # 对照实验原始结果
frontend/
├── product/                   # ★ 产品工作台（9 页，可独立打开）
│   ├── index.html
│   ├── app.css
│   ├── app.js
│   ├── charts.js
│   └── mock.js
├── sql_agent.html             # 旧版 SQL Agent 对比页
├── business.html              # 旧版经营分析页
└── ecommerce.html             # 电商诊断
evaluation/
├── cases.py                   # 16 条 NL2SQL case
├── scoring.py                 # 结果集比对
├── run_eval.py                # 评测 CLI
└── product_cases.py           # 10 项分析一致性检查
rag/knowledge.py               # 表结构 + 术语 + 指标口径检索
prototype/                     # Figma 交接：design-tokens.json + 5 张 SVG 画板
docs/
├── product/                   # ★ 产品文档：用户研究 / 流程 / PRD / 评估 / 迭代
│   ├── README.md
│   ├── user_research_and_requirements.md
│   ├── personas.md
│   ├── product_user_flow.md
│   ├── PRD_v1.0.md
│   ├── product_evaluation.md
│   ├── scenario_walkthrough.md
│   ├── page_prd_consistency.md
│   └── roadmap_and_iteration.md
├── technical/                  # 治理设计（Designed，未实现）
│   ├── enterprise_governance_design.md
│   ├── rbac_permission_design.md
│   ├── multi_tenant_design.md
│   └── audit_log_design.md
├── PRD.md                     # 历史 PRD 稿（v0.9）
├── PROTOTYPE.md
├── PRODUCT_EVALUATION.md
├── METRICS.md
└── interview.md
tests/                         # 343 个测试
main.py                        # uvicorn 入口（端口 8020）
```

---

## 10. 测试

```bash
pytest -q
# 343 passed
```

> 测试数演进（均为本地 `pytest -q` 实测，非 CI）：263（最终收尾基线）→ 317（收尾后支付过滤/语义/Trace 等加固）→ 343（支付成功过滤真实 WHERE 校验 + 自连接别名安全）。历史基线见 `FINAL_AUDIT_BASELINE.md` 与 `FINAL_TEST_REPORT.md`。

覆盖：

- SQL Agent v1（意图、SQL、参数、回答）
- 执行器安全：authorizer 只读、CTE / JOIN / 子查询 / 逗号连接 / 方括号标识符、内部表、超时、行数上限
- LLM Agent 缺 key / 错误处理 / 校验拦截（fake client）
- RAG 检索与上下文
- 评测结果集比对
- 经营分析：贡献守恒、漏斗单调、分层、完整分流 A/B、报告
- 统一分析任务：任务生命周期、超时回收、task_id 关联历史 / 报告 / Trace
- 产品埋点、反馈、指标聚合、无样本返回 null、Token 统计
- 新增 API 契约
- 数据上传与动态 schema
- **可靠性层**：指标语义（别名伪装 / 比率分子分母 / 公式方向）、结果区间 / NaN / 截断 / 空漏斗 / 缺失统计量
- **Evidence**：指标 / 时间 / 维度上下文、observed / baseline 复核、计算表达式限制、序列化恢复、启发式抽取不冒充 verified
- **Evidence 反例**：GMV 与 user_count 同值不误匹配、GMV 不做 ×100/÷100、baseline 必须有基线语义、旧版证据不冒充可信、重复 Evidence ID 拒绝覆盖、非法结构拒绝
- **结构化 Claim**：真实 Evidence ID 可验证、虚构 ID / 错误指标 / 缺时间范围 / 缺 metric 不通过、非法 JSON 不崩溃、建议只标记证据关联
- **指标语义**：字段绑定 / 公式 / 语义三状态分离、CTR 别名方向、AVG(行级比率)、整数除法风险、营收支付成功过滤、未知指标传递
- **支付过滤语义**：`revenue`/`arpu` 必须在顶层 WHERE 有 `pay_status='success'`；`failed`/`!=`/SELECT/GROUP BY/JOIN ON/CTE/子查询/自连接别名不匹配均不通过；多表按贡献金额字段分别校验
- **SQL 安全**：CTE / 视图 / 内部表 / 参数绑定 / 函数白名单 / 超时清理 / 连接关闭 / 并发隔离
- **Trace**：步骤与证据落库、证据上下文与 `schema_version` / `field_value_lists`、LLM task↔trace、失败节点、报告证据链、持久化失败可观测
- **成本与缓存**：真实 vs 估算 usage、pricing_version、缓存键含参数、缓存失效、上下文裁剪、规则路由
- **A/B**：未下单用户分母、退款/取消/支付失败、配置化 SRM、基线为 0 的相对提升、重复分流用户、alpha 贯穿护栏
- **Benchmark 60**：60 条期望 SQL、可靠性层 60/60、故障检出 A/B、误报 0

测试使用 `DI_DB_PATH` 指向临时库，不会污染开发库与评测工作台。**当前仓库没有 CI 工作流**，以上为本地 `pytest -q` 结果；不得把静态徽章当作 CI 状态。

---

## 11. 已知边界（主动说明）

- 数据为合成演示数据（7 天 × 4 城 × 4 品类 + 120 用户明细），不代表真实业务。
- 演示数据为静态快照，按 T+1 口径会显示"数据延迟"，这是数据可信度功能的真实状态，不是故障。
- 目标用户、场景与优先级是**产品设计假设**，尚未完成真实用户访谈；详见 [docs/product/user_research_and_requirements.md](docs/product/user_research_and_requirements.md)。
- 已实现：数据更新时间 / 数据状态、问答"信息不足 / 数据不足"状态、指标口径版本与静态登记记录（不是真实版本历史）、分析"五问"结构、统一分析任务号、报告追溯信息。
- 统一任务号覆盖查询 / 诊断 / 漏斗 / 留存 / 分层 / 实验 / 报告，并把 task_id 写入分析历史与报告；尚未与权限、多租户、审计结合。
- 仍在规划：登录 / 权限 / 多租户、真实数据源连接、真实用户可用性测试、字段级权限与查询成本治理。
- 16 条 NL2SQL case 是项目内测试集，不是公开 benchmark。
- 分析一致性检查证明"结论自洽"，不等于"符合业务真值"。
- 可用性测试方案已完成；已执行**模拟用户场景走查**（Scenario Walkthrough：开发者按预设脚本操作，见 [docs/product/scenario_walkthrough.md](docs/product/scenario_walkthrough.md)），但**尚未招募真实用户执行可用性测试**，文档中不报告虚构用户数据。
- RBAC / 多租户 / 审计日志目前只有设计文档（**Designed**），代码与数据模型尚未实现；详见 [docs/technical/](docs/technical/)。
- SQL 安全：当前执行层使用 **SQLite authorizer** 强制只读（拒绝写入 / DDL / ATTACH / PRAGMA / 内部系统表），前置再有表授权、关键字、单语句与指标口径校验，并带超时和行数上限。它仍不是生产级安全体系：没有字段级权限、行级权限、查询成本治理，也不能替代数据库只读账号；这些在 Planned 中。
- Evidence 校验区分 `evidence_matched / calculation_verified / claim_verified / needs_review`。LLM Agent 优先解析最终回答中的结构化 `claims` 代码块，并只允许引用当前任务的 `EV-xxx`；结构化解析失败时回退启发式数字抽取，启发式 `verified` 恒为 0，不会把「数字碰巧相同」称为结论准确率。旧版 Evidence（无 `schema_version` / 字段语义）只能 `needs_review`。
- 指标语义拆成 `field_binding_status / formula_status / semantic_status`。字段绑定通过不等于公式正确；无法确认公式时返回 `unknown`，不冒充 `verified`。当前公式校验是轻量文本级规则，不是完整 SQL AST / 指标编译器。
- A/B 实验以 `experiment_assignments` 的全部随机分流用户为分母（含未下单用户）；退款按 `refund_amount` 扣减，取消/支付失败订单不计成交；SRM 按实验配置的分流比例判断。演示数据在当前样本下主指标提升不显著，因此决策为「继续观测」，这是统计结论而非功能故障。真实实验还需检查曝光口径、埋点漏报与多重比较。
- 报告生成状态（`generation_status`）与证据状态（`evidence_status`）分开返回；证据校验失败的结论标记为 `needs_review`，不会伪装成全部可信。
- **当前没有 GitHub Actions / 其他 CI 配置**；README 的测试徽章是静态数字，不是 CI 实时状态。最终验收以本地 `pytest -q` 结果为准。
- 指标目录中的 `change_history` 是静态登记记录，不是从版本库生成的真实变更历史。
- V2 成本数字使用 `config/model_pricing.json` 的**演示价格**；没有真实供应商账单，不能证明真实费用下降。每条调用记录 `usage_source`（`api` 真实返回 / `estimated` 字符估算 / `missing` 未取得）与 `pricing_version`；未知模型若走配置的 `default` 价格，会标记 `used_default_price`，不当作模型专属报价。
- Prompt 压缩的 token 节省为字符估算，不是 tokenizer 实测；压缩可能丢掉问题未提及但实际需要的表，压缩器会返回 `dropped_tables` 供人工检查。缓存命中率（`cache_hit_rate`）与 Prompt 压缩估算分开统计，不混成「模型 token 下降」。
- Query Cache 键包含 SQL 与参数，并在读取时校验数据版本指纹；当前没有多租户/用户隔离，未来接入真实多租户时必须把租户信息加入缓存键。
- 证据校验只证明「结论与查询结果一致」，不证明业务因果；LLM 结构化 Claim 解析失败时会回退启发式抽取，启发式可能漏检且永远不会标为 verified。
- 60 条 Benchmark 中 LLM 模式未默认全量运行（按条计费）；仓库内结果不代表 LLM 在全部 60 条上的表现。
- 本期未做登录、权限、多租户、审计。
- 演示环境埋点样本小，指标仅用于验证链路。
- 爬取采集为 501 占位，体现需求分期。

---

## 12. 下一步

1. 执行小规模可用性测试（3-5 名目标用户 × 3 个预设任务），用真实完成率/耗时/SEQ 替换方案。
2. 接入真实脱敏数据，重跑口径与评测。
3. RAG 换向量检索 + SQL few-shot，扩充 100+ case。
4. 评测工作台接入 LLM 版本对比（需 key）。
5. 报告模板自定义与定时推送。
6. 权限、多租户、审计与 SQL AST 安全加固；把统一任务号接入权限与租户过滤。
7. 统计方法扩展：CUPED、分层抽样、多重比较校正。
8. 配置真实模型价格，跑完整 60 条 LLM A/B，用真实 token / 账单替换当前估算。
9. 将当前 `claims` 代码块升级为 tool_use 结构化提交，并在 Evidence 中补齐 SQL 时间范围/维度元数据，减少对启发式兜底的依赖。
