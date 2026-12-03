# DataInsight Studio · 代码上传包

> 生成时间：2026-12-02T16:26:02
> 项目：DataInsight Studio（Python + FastAPI + SQLite，V2 工程升级）
> 说明：原清单中的 `app/` 目录在本项目中对应 `backend/`；本包按两批清单导出。
> 不包含：`.env`、数据库文件、`__pycache__`、前端静态资源、图片。

## 目录映射

| 清单路径 | 本项目路径 |
|---|---|
| `app/agents/` | `backend/agents/` |
| `app/services/` | `backend/analysis/`、`backend/services/`、`backend/experiments/` |
| `app/core/` | `backend/tools/`、`backend/validators/`、`backend/optimization/`、`backend/tracing/` |
| `app/evaluation/` | `backend/evaluation/`、`evaluation/`、`evals/` |
| `tests/` | `tests/` |

---

# 第一批：核心代码


## 1. 项目说明


### `README.md`

- 行数：628 ｜ 大小：31610 bytes ｜ 语言：markdown

````markdown
# DataInsight Studio

> **面向业务团队的智能数据分析与决策工作台。**
> 自然语言取数 · 指标口径知识库 · 异动/漏斗/留存/分层 · A/B 实验评估 · 智能报告 · 效果评测

![Python](https://img.shields.io/badge/python-3.10+-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688)
![SQLite](https://img.shields.io/badge/DB-SQLite-003B57)
![Tests](https://img.shields.io/badge/tests-120%20passed-brightgreen)
![Product](https://img.shields.io/badge/product-9%20pages%20%2F%204%20modules-0f8b8d)
![Eval](https://img.shields.io/badge/eval-NL2SQL%2016%2F16%20%C2%B7%20benchmark%2060-6b4fbb)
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
- **A/B 实验**：双侧 z 检验、p 值、95% CI、MDE、SRM、护栏与决策建议。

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
| **Agent 可靠性与可信度** | SQL 三层校验（只读/范围/口径）、结果质量校验、结论证据校验、执行状态机 |
| **执行链路可追溯** | `agent_traces / agent_trace_steps / agent_evidence` 三张表、task_id ↔ trace_id、失败节点留痕、Trace 页面 |
| **Token 成本优化** | 配置化价格、调用级成本记录、Prompt 压缩、上下文裁剪、Schema/Query 两级缓存、规则优先路由 |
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
| ✅ Implemented（已实现） | 9 个页面、NL2SQL v1/v2、经营分析、指标中心、统一分析任务号、智能报告（含证据校验）、执行 Trace、成本与缓存观测、60 条 Benchmark、120 项测试 |
| 🟡 Designed（设计完成，未实现） | **RBAC — Designed**、**Multi-tenancy — Designed**、**Audit logging — Designed**；三类角色与权限矩阵、假设画像、四模块信息架构 |
| 🔴 Planned（规划） | 真实数据源连接、真实用户可用性测试、生产级 SQL AST 安全 |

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
| v1 手写 SQL | 16 | 16 | 100% |
| v2 LLM | 16 | 需 key | — |

> 16 条是项目内测试集，不能外推为"任意问题 100% 正确"。

### 6.2 分析结果准确率（一致性口径）

`evaluation/product_cases.py` 校验 10 项可验证性质：

贡献度守恒、漏斗单调、分层占比、实验显著性/CI/SRM/护栏、报告章节、
建议证据、指标口径完整性、产品指标契约。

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
| 任务完成率 | `completed / max(started, finished)` |
| SQL 执行成功率 | 成功 SQL / 确实生成 SQL 的请求；未命中规则不计入分母 |
| 平均任务耗时 | 完成事件的 `duration_ms` 均值 |
| CSAT | 反馈 1-5 分均值；无反馈显示 — |
| 报告生成成功率 | success / attempts |
| 功能使用分布 | 按模块统计完成任务 |
| 有用率 | helpful / 有反馈 |

> 演示环境事件量小，指标用于验证埋点链路与口径，不代表真实用户表现。
> 可用性测试方案见 [docs/PRODUCT_EVALUATION.md](docs/PRODUCT_EVALUATION.md)，**尚未招募真实用户，不报告测试结果**。

### 6.4 V2 工程评测（真实运行结果，2026-12-02）

60 条 Benchmark（6 类场景 × 10 条，期望 SQL 结果集比对）：

| 评测 | 结果 | 说明 |
|---|---:|---|
| 可靠性层（期望 SQL） | 60 / 60 | SQL / 结果 / 证据三层全部接受合法分析 |
| 规则 Agent v1 | 1 / 60 | 规则只覆盖 2 个意图；低分是能力边界，不是评测 bug |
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
   │     └── experiment（z 检验 + CI + SRM + 护栏 + 决策）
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
- **SQL 执行唯一入口**：`backend/tools/sql_executor.py`，只读 + 超时 + 行数上限。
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
tests/                         # 120 个测试
main.py                        # uvicorn 入口（端口 8020）
```

---

## 10. 测试

```bash
pytest -q
# 120 passed
```

覆盖：

- SQL Agent v1（意图、SQL、参数、回答）
- 执行器安全（只读、超时、行数上限）
- LLM Agent 缺 key / 错误处理 / 校验拦截（fake client）
- RAG 检索与上下文
- 评测结果集比对
- 经营分析：贡献守恒、漏斗单调、分层、实验、报告
- 统一分析任务：任务生命周期、task_id 关联历史 / 报告 / Trace
- 产品埋点、反馈、指标聚合
- 新增 API 契约
- 数据上传与动态 schema
- **可靠性层**：SQL 三层校验、结果异常、证据伪造 / 百分比不符
- **Trace**：步骤与证据落库、失败节点、任务关联、报告证据链
- **成本与缓存**：价格配置、成本聚合、缓存失效、上下文裁剪、规则路由
- **Benchmark 60**：60 条期望 SQL、可靠性层 60/60、故障检出 A/B、误报 0

测试使用 `DI_DB_PATH` 指向临时库，不会污染开发库与评测工作台。

---

## 11. 已知边界（主动说明）

- 数据为合成演示数据（7 天 × 4 城 × 4 品类 + 120 用户明细），不代表真实业务。
- 演示数据为静态快照，按 T+1 口径会显示"数据延迟"，这是数据可信度功能的真实状态，不是故障。
- 目标用户、场景与优先级是**产品设计假设**，尚未完成真实用户访谈；详见 [docs/product/user_research_and_requirements.md](docs/product/user_research_and_requirements.md)。
- 已实现：数据更新时间 / 数据状态、问答"信息不足 / 数据不足"状态、指标口径版本与变更历史、分析"五问"结构、统一分析任务号、报告追溯信息。
- 统一任务号覆盖查询 / 诊断 / 漏斗 / 留存 / 分层 / 实验 / 报告，并把 task_id 写入分析历史与报告；尚未与权限、多租户、审计结合。
- 仍在规划：登录 / 权限 / 多租户、真实数据源连接、真实用户可用性测试、生产级 SQL AST 安全。
- 16 条 NL2SQL case 是项目内测试集，不是公开 benchmark。
- 分析一致性检查证明"结论自洽"，不等于"符合业务真值"。
- 可用性测试方案已完成；已执行**模拟用户场景走查**（Scenario Walkthrough：开发者按预设脚本操作，见 [docs/product/scenario_walkthrough.md](docs/product/scenario_walkthrough.md)），但**尚未招募真实用户执行可用性测试**，文档中不报告虚构用户数据。
- RBAC / 多租户 / 审计日志目前只有设计文档（**Designed**），代码与数据模型尚未实现；详见 [docs/technical/](docs/technical/)。
- SQL 安全属于演示环境的基础防护，不构成生产级 SQL 安全体系：当前是只读校验（表授权 + 关键字 + 单语句）+ 超时 + 行数上限，没有字段级权限，也不校验查询成本。后续计划引入 AST 解析、字段白名单、数据库只读账号与资源限制。
- V2 成本数字使用 `config/model_pricing.json` 的**演示价格**；没有真实供应商账单，不能证明真实费用下降。
- Prompt 压缩的 token 节省为字符估算，不是 tokenizer 实测；压缩可能丢掉问题未提及但实际需要的表，压缩器会返回 `dropped_tables` 供人工检查。
- 证据校验只证明「结论与查询结果一致」，不证明业务因果；LLM 自由文本结论采用启发式抽取，可能漏检。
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
9. 把证据校验扩展到 LLM 结构化 `submit_analysis` 工具，减少启发式抽取漏检。
````


## 2. Agent 运行逻辑


### `backend/agents/__init__.py`

- 行数：0 ｜ 大小：0 bytes ｜ 语言：python

```python

```


### `backend/agents/base.py`

- 行数：49 ｜ 大小：2013 bytes ｜ 语言：python

```python
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

"""所有 SQL Agent 的统一返回格式。

v1 手写规则与 v2 LLM 返回的字典键完全一致（缺省字段取默认值），
API 层、前端、评测脚本只需面向这一套结构编程：

- question / mode / answer：问题、来源（v1|llm）、最终回答
- status：ok | needs_clarification | insufficient_data | unsupported | failed
- missing / suggestions：信息不足时缺什么、可以怎么问
- intent / sql / params：v1 的规则匹配信息（v2 下 intent/params 为空）
- rows / truncated：最后一次查询的行数据与截断标记
- steps：v2 的 agent 循环 trace（v1 为空列表）
- model / usage：v2 的模型与 token 统计
- reliability：三层校验结果（SQL / 结果 / 证据），见 backend/validators
- trace：状态机节点记录（节点、耗时、摘要、失败原因、重试次数）
- claims：回答中的结论与证据绑定（无结论时为空）
- optimization：Prompt 压缩 / 上下文裁剪 / 缓存 / 路由的本次效果
- error：失败原因（成功时为 None）
"""


@dataclass
class AgentResponse:
    question: str
    mode: str
    answer: str = ""
    status: str = "ok"
    missing: list[str] = field(default_factory=list)
    suggestions: list[str] = field(default_factory=list)
    intent: str | None = None
    sql: str | None = None
    params: list[Any] = field(default_factory=list)
    rows: list[dict[str, Any]] = field(default_factory=list)
    truncated: bool = False
    steps: list[dict[str, Any]] = field(default_factory=list)
    model: str | None = None
    usage: dict[str, Any] | None = None
    reliability: dict[str, Any] | None = None
    trace: dict[str, Any] | None = None
    claims: list[dict[str, Any]] = field(default_factory=list)
    optimization: dict[str, Any] | None = None
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
```


### `backend/agents/sql_agent.py`

- 行数：269 ｜ 大小：12124 bytes ｜ 语言：python

```python
from __future__ import annotations

import re
from typing import Any

from backend.agents.base import AgentResponse
from backend.agents.pipeline import PipelineTrace
from backend.optimization import cache_manager
from backend.skills.local_life_skills import SKILL_REGISTRY, match_skill
from backend.tools.sql_executor import run_query
from backend.validators.evidence_validator import EvidenceStore, EvidenceValidator
from backend.validators.metric_bindings import primary_metric_for_question
from backend.validators.sql_validator import validate_sql

# 信息不足时用于提示的示例问法（不新增能力，只帮助用户把问题问完整）
_EXAMPLE_QUESTIONS = [
    "最近 7 天各城市 GMV 排名？",
    "最近天津哪个品类的 GMV 最高？",
    "哪个城市 GMV 最高？",
]
_METRIC_HINTS = ("gmv", "订单", "转化", "点击", "曝光", "客单", "留存", "复购", "实验", "指标")
_CITIES = ("天津", "北京", "上海", "广州")


def _missing_info(question: str) -> list[str]:
    """轻量的信息完整性检查：只判断问法里有没有时间 / 维度，不做意图识别扩展。"""
    missing: list[str] = []
    has_time = bool(
        re.search(r"(最近|过去|本周|上周|今天|昨天|本月|上月|\d+\s*(天|周|月))", question)
    )
    if not has_time:
        missing.append("时间范围")
    if (
        not any(city in question for city in _CITIES)
        and "城市" not in question
        and "品类" not in question
    ):
        missing.append("城市/品类")
    if not any(word in question for word in ("城市", "品类", "维度", "趋势", "对比", "排名")):
        missing.append("分析维度")
    return missing


class SqlAgent:
    """第一版 SQL Agent：问题 →（skill 注册表派发）→ SQL → SQLite 执行 → 组回答。

    设计目标是让「SQL 从哪来」成为唯一可替换点：第一版由 SKILL_REGISTRY 里
    各 skill 自带的问题模式派发到参数化 SQL 模板，第二版把同一处换成 LLM 即可，
    run_query 与组回答逻辑不动。新增 v1 能力 = 在 skills 里注册一个新 skill。
    """

    def answer(self, question: str) -> dict[str, Any]:
        """对外入口：无论成功、澄清还是失败，都带上状态机 trace。"""
        question = (question or "").strip()
        trace = PipelineTrace(question)
        try:
            result = self._answer(question, trace)
        except Exception as exc:  # noqa: BLE001 - 未预期异常也要留下可解释记录
            trace.finish("failed")
            return AgentResponse(
                question=question,
                mode="v1",
                status="failed",
                error=str(exc),
                suggestions=["换一种问法", "缩小时间或维度范围"],
                trace=trace.to_dict(),
            ).to_dict()
        status = result.get("status")
        trace.finish("success" if status == "ok" else status)
        result["trace"] = trace.to_dict()
        return result

    def _answer(self, question: str, trace: PipelineTrace) -> dict[str, Any]:
        with trace.stage("intent", input_summary=question) as st:
            skill = match_skill(question)
            st.output(f"命中 skill：{skill['intent']}" if skill else "未命中 skill")

        if skill is None:
            supported = "、".join(s.description for s in SKILL_REGISTRY.values())
            if not question:
                return AgentResponse(
                    question=question,
                    mode="v1",
                    status="needs_clarification",
                    missing=["问题描述"],
                    suggestions=_EXAMPLE_QUESTIONS,
                    answer="请先描述你想分析的业务问题，例如：最近 7 天各城市 GMV 排名？",
                ).to_dict()
            if any(hint in question.lower() for hint in _METRIC_HINTS):
                missing = _missing_info(question)
                if not missing:
                    # 信息已经齐全，但规则模式没有对应 skill：诚实说明能力边界，
                    # 而不是继续要求用户"补充信息"。
                    if any(k in question for k in ("转化", "留存", "复购", "趋势")):
                        answer = (
                            "规则模式目前只覆盖 GMV 排行类问题，暂不支持转化率 / 留存 / 趋势类问答。"
                            "可以到「指标分析」查看下单转化率、转化漏斗与留存，或切换到 LLM 模式 v2。"
                        )
                    else:
                        answer = (
                            "当前规则模式没有匹配到这个问题的查询模板。"
                            "可以换用下方示例问法，或到「指标分析」查看标准化分析结果。"
                        )
                    return AgentResponse(
                        question=question,
                        mode="v1",
                        status="unsupported",
                        suggestions=_EXAMPLE_QUESTIONS,
                        answer=answer,
                    ).to_dict()
                missing_text = "、".join(missing) if missing else "更明确的指标 / 维度"
                return AgentResponse(
                    question=question,
                    mode="v1",
                    status="needs_clarification",
                    missing=missing,
                    suggestions=_EXAMPLE_QUESTIONS,
                    answer=(
                        f"这个问题还缺一些信息：{missing_text}。"
                        "补全后我才能生成可靠的查询，而不是猜一个范围。"
                    ),
                ).to_dict()
            return AgentResponse(
                question=question,
                mode="v1",
                status="unsupported",
                suggestions=_EXAMPLE_QUESTIONS,
                answer=f"抱歉，第一版只支持这些问题：{supported}",
            ).to_dict()

        metric_key = primary_metric_for_question(question)
        trace.record_node("sql_generation", input_summary=skill["intent"], output_summary=skill["sql"])
        validation = validate_sql(skill["sql"], question=question, metric_key=metric_key)
        trace.record_node(
            "sql_validation",
            status="success" if validation.passed else "failed",
            input_summary=skill["sql"],
            output_summary=validation.to_dict(),
        )
        reliability: dict[str, Any] = {
            "sql_validation": {**validation.to_dict(), "sql": skill["sql"]},
            "blocked_sql": 0 if validation.passed else 1,
            "evidence": None,
            "overall": "not_applicable",
        }
        if not validation.passed:
            # 规则模板理论上都应通过；不通过说明模板/口径绑定有 bug，宁可失败不可带病执行
            return AgentResponse(
                question=question,
                mode="v1",
                status="failed",
                intent=skill["intent"],
                sql=skill["sql"],
                params=list(skill["params"]),
                error=validation.error_message(),
                suggestions=["换一种问法", "联系数据团队核对指标口径"],
                answer="这条 SQL 未通过可靠性校验，因此没有执行。",
                reliability=reliability,
            ).to_dict()

        optimization: dict[str, Any] = {
            "strategy": "rule",
            "query_cache": {"hits": 0, "misses": 0},
        }
        try:
            cached = cache_manager.get_query(skill["sql"], skill["params"])
            if cached is not None:
                optimization["query_cache"]["hits"] += 1
                rows = cached.get("rows") or []
                truncated = bool(cached.get("truncated"))
                trace.record_node(
                    "sql_execution",
                    status="success",
                    input_summary=skill["sql"],
                    output_summary=f"查询缓存命中，{len(rows)} 行（未重复执行 SQL）",
                )
            else:
                optimization["query_cache"]["misses"] += 1
                with trace.stage("sql_execution", input_summary=skill["sql"]) as st:
                    result = run_query(skill["sql"], skill["params"])
                    st.output(
                        f"{len(result.rows)} 行，{result.elapsed_ms:.1f}ms，"
                        f"truncated={result.truncated}"
                    )
                rows = result.rows
                truncated = result.truncated
                cache_manager.put_query(
                    skill["sql"],
                    skill["params"],
                    rows=rows,
                    truncated=truncated,
                    elapsed_ms=result.elapsed_ms,
                )
        except Exception as exc:  # noqa: BLE001 - 把执行异常转成可展示的失败状态
            return AgentResponse(
                question=question,
                mode="v1",
                status="failed",
                intent=skill["intent"],
                sql=skill["sql"],
                params=list(skill["params"]),
                error=str(exc),
                suggestions=["换一种问法", "缩小时间或维度范围"],
                answer="这次查询没有执行成功，原因见下方错误说明。",
                reliability=reliability,
            ).to_dict()

        answer_text = self._compose_answer(question, skill, rows)
        status = "ok" if rows else "insufficient_data"
        with trace.stage("conclusion", input_summary=skill["intent"]) as st:
            st.output(answer_text)
        store = EvidenceStore()
        claims: list[dict[str, Any]] = []
        with trace.stage("evidence_validation", input_summary=f"{len(rows)} 行结果") as st:
            if rows:
                store.add(query=skill["sql"], rows=rows, result_summary=f"返回 {len(rows)} 行")
            evidence_report = EvidenceValidator(store).claims_from_text(answer_text, metric=metric_key)
            st.output(
                f"conclusion {evidence_report['total']} 条，"
                f"verified {evidence_report['verified']} 条"
            )
            claims = evidence_report["claims"]
        reliability["evidence"] = evidence_report
        reliability["evidence_items"] = store.to_dict()
        reliability["overall"] = (
            "trusted"
            if status == "ok" and not evidence_report.get("unverified")
            else "not_applicable"
        )

        return AgentResponse(
            question=question,
            mode="v1",
            status=status,
            suggestions=[] if rows else ["放宽时间范围", "换一个城市或品类"],
            intent=skill["intent"],
            sql=skill["sql"],
            params=list(skill["params"]),
            rows=rows,
            truncated=truncated,
            answer=answer_text,
            reliability=reliability,
            claims=claims,
            optimization=optimization,
        ).to_dict()

    def _compose_answer(
        self, question: str, skill: dict[str, Any], rows: list[dict[str, Any]]
    ) -> str:
        if not rows:
            return "查询到 0 行结果，当前数据无法支持结论。可以放宽时间范围或减少筛选条件。"

        if skill["intent"] == "top_category_by_gmv":
            city = skill["params"][0]
            top = rows[0]
            return (
                f"在最近这段时间，{city} GMV 最高的品类是「{top['category']}」，"
                f"合计 GMV 为 ¥{top['total_gmv']:,.2f}。"
            )

        if skill["intent"] == "total_gmv_by_city":
            top = rows[0]
            return f"GMV 最高的城市是「{top['city']}」，合计 ¥{top['total_gmv']:,.2f}。"

        return str(rows[0])


# 便于 API 层一次性拿到可支持的意图列表
SUPPORTED_INTENTS = list(SKILL_REGISTRY.keys())
```


### `backend/agents/llm_sql_agent.py`

- 行数：447 ｜ 大小：20124 bytes ｜ 语言：python

```python
from __future__ import annotations

import os
import time
from typing import Any

import anthropic

from backend.agents.base import AgentResponse
from backend.agents.pipeline import PipelineTrace
from backend.optimization import cache_manager, context_manager, cost_tracker
from backend.optimization.prompt_compressor import build_optimized_context
from backend.tools.sql_executor import (
    DEFAULT_MAX_ROWS,
    QueryTimeoutError,
    UnsafeQueryError,
    run_query,
)
from backend.validators.evidence_validator import EvidenceStore, EvidenceValidator
from backend.validators.metric_bindings import primary_metric_for_question
from backend.validators.result_validator import validate_rows
from backend.validators.sql_validator import validate_sql

"""第二版 LLM SQL Agent（已接入可靠性校验与执行状态机）。

链路：
    用户问题
      → 意图 / 指标口径识别（metric_bindings + metrics_catalog）
      → Schema / 术语 / 口径检索（RAG）
      → LLM 生成 SQL
      → SQL 三层校验（只读 / 范围 / 口径）——不通过则不执行，把原因回喂模型修正
      → 执行（唯一入口 run_query，只读 + 超时 + 行数上限）
      → 结果质量校验（空结果 / NULL / 数值越界）
      → 结论生成
      → 结论证据校验（回答中的数字必须能在本次查询结果中找到）

每个节点写入 PipelineTrace；响应里同时返回 reliability（校验结论）与 claims
（结论 ↔ 证据绑定）。这样「Agent 说得对不对」不再只能靠肉眼判断。
"""

DEFAULT_MODEL = "claude-opus-5"

# 暴露给 LLM 的工具：在 SQLite 上跑只读 SQL
RUN_SQL_TOOL: dict[str, Any] = {
    "name": "run_sql",
    "description": (
        "在 SQLite 数据库上执行只读 SELECT 查询，返回结果行（JSON）。"
        "可能有多张表（内置 daily_metrics 与用户上传的表，表名见 system 上下文），可跨表 JOIN。"
        "只允许 SELECT，禁止任何写操作。"
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "sql": {
                "type": "string",
                "description": "SQLite 查询语句，仅 SELECT。用 ? 作参数占位不可用，直接把值写进 SQL。",
            }
        },
        "required": ["sql"],
        "additionalProperties": False,
    },
}

SYSTEM_PROMPT_TEMPLATE = """你是一个数据查询 SQL Agent。

数据库里可能有内置表（本地生活平台 daily_metrics）和用户上传的任意数据表。你的任务：
把用户的自然语言问题翻译成 SQL，用 run_sql 工具在 SQLite 上执行，然后基于返回结果用中文回答用户。

规则：
1. 只能用 run_sql 工具，且只能执行只读 SELECT。
2. 一次调用一个查询；拿到结果后直接基于真实数据回答，不要编造数字。
3. 回答要简洁、给出具体数值，例如「GMV 最高的是酒店，合计 ¥332,800」。
4. 如果一次查询不够，可以多轮调用工具，也可以跨表 JOIN。
5. 上下文里给出了所有可用表的表名和列结构，SQL 里用上下文给出的表名。
6. 回答中的每一个数字都必须来自 run_sql 的真实返回结果；不要估算、补全或使用记忆中的数字。
7. 如果查询结果不足以支撑结论，明确说明「数据不足」，不要用推测代替数据。

{context}"""


def _usage(u: Any) -> tuple[int, int, int]:
    return (
        getattr(u, "input_tokens", 0) or 0,
        getattr(u, "output_tokens", 0) or 0,
        getattr(u, "cache_read_input_tokens", 0) or 0,
    )


class LlmSqlAgent:
    """LLM 驱动的 SQL Agent。需要 ANTHROPIC_API_KEY。"""

    def __init__(self, model: str | None = None) -> None:
        self.model = model or os.environ.get("LLM_MODEL") or DEFAULT_MODEL
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            raise RuntimeError(
                "未设置 ANTHROPIC_API_KEY。第二版 LLM Agent 需要它；第一版手写 SQL 仍可用。"
            )
        # 支持第三方 Anthropic 兼容中转：设了 ANTHROPIC_BASE_URL 就走它
        base_url = os.environ.get("ANTHROPIC_BASE_URL")
        client_kwargs: dict[str, Any] = {"api_key": api_key}
        if base_url:
            client_kwargs["base_url"] = base_url
        self.client = anthropic.Anthropic(**client_kwargs)

    def answer(self, question: str, max_steps: int = 6) -> dict[str, Any]:
        """对一个问题跑完整 agent 循环，返回 trace + 最终回答 + 可靠性报告。"""
        question = (question or "").strip()
        trace = PipelineTrace(question)
        evidence_store = EvidenceStore()
        evidence_validator = EvidenceValidator(evidence_store)
        reliability: dict[str, Any] = {
            "sql_validations": [],
            "result_validations": [],
            "blocked_sql": 0,
            "evidence": None,
            "overall": "not_applicable",
        }

        # ---- 意图 + 指标口径 ----
        with trace.stage("intent", input_summary=question) as st:
            metric_key = primary_metric_for_question(question)
            st.output(f"命中指标口径：{metric_key}" if metric_key else "未命中指标口径")

        # ---- RAG：schema / 术语 / 口径（Prompt 压缩 + Schema Cache）----
        with trace.stage("schema_retrieval", input_summary=question) as st:
            compression = build_optimized_context(question)
            context = compression.text
            st.output(
                f"上下文 {compression.original_chars} → {compression.compressed_chars} 字符"
                f"（保留表：{', '.join(compression.kept_tables) or '无'}；"
                f"schema cache {'命中' if compression.schema_cache_hit else '未命中'}）"
            )

        system_prompt = SYSTEM_PROMPT_TEMPLATE.format(context=context)
        optimization: dict[str, Any] = {
            "strategy": "llm",
            "prompt_compression": compression.to_dict(),
            "context": {
                "dropped_messages": 0,
                "compacted_results": 0,
                "omitted_rows": 0,
            },
            "query_cache": {"hits": 0, "misses": 0},
        }
        total_cost = 0.0
        unknown_cost_calls = 0
        pricing_demo = False
        pricing_currency: str | None = None
        messages: list[dict[str, Any]] = [{"role": "user", "content": question}]
        steps: list[dict[str, Any]] = []
        total_input = total_output = total_cache_read = 0
        last_sql: str | None = None
        last_rows: list[dict[str, Any]] = []
        last_truncated = False
        executed_any = False
        response: Any = None

        for step in range(max_steps):
            # 多轮工具调用只保留最近 3 轮，首轮用户问题始终保留
            messages, trim_meta = context_manager.trim_messages(messages, keep_exchanges=3)
            optimization["context"]["dropped_messages"] += trim_meta["dropped_messages"]
            with trace.stage("llm_call", input_summary=f"第 {step + 1} 轮") as st:
                call_started = time.perf_counter()
                try:
                    response = self.client.messages.create(
                        model=self.model,
                        max_tokens=4096,
                        system=system_prompt,
                        tools=[RUN_SQL_TOOL],
                        messages=messages,
                    )
                except Exception as exc:  # noqa: BLE001 - 模型超时/网络错误要留痕
                    st.output(f"模型调用失败：{exc}")
                    trace.finish("failed")
                    return AgentResponse(
                        question=question,
                        mode="llm",
                        status="failed",
                        model=self.model,
                        error=f"模型调用失败：{exc}",
                        suggestions=["稍后重试", "切回规则模式 v1"],
                        reliability=self._finalize_reliability(reliability, "failed"),
                        trace=trace.to_dict(),
                        steps=steps,
                        optimization=optimization,
                    ).to_dict()
                latency_ms = (time.perf_counter() - call_started) * 1000
                inp, out, cache = _usage(response.usage)
                call = cost_tracker.record_call(
                    trace_id=trace.trace_id,
                    model=self.model,
                    usage={
                        "input_tokens": inp,
                        "output_tokens": out,
                        "cache_read_input_tokens": cache,
                    },
                    latency_ms=round(latency_ms, 1),
                )
                if call.get("cost") is None:
                    unknown_cost_calls += 1
                else:
                    total_cost += float(call["cost"])
                pricing_demo = pricing_demo or bool(call.get("demo"))
                pricing_currency = call.get("currency") or pricing_currency
                st.output(
                    f"stop_reason={response.stop_reason}，tokens in/out={inp}/{out}，"
                    f"cost={call.get('cost') if call.get('cost') is not None else '未配置价格'}"
                )
            total_input += inp
            total_output += out
            total_cache_read += cache

            text_parts = [b.text for b in response.content if getattr(b, "type", "") == "text"]
            tool_use_blocks = [b for b in response.content if getattr(b, "type", "") == "tool_use"]
            tool_uses = [{"name": b.name, "input": b.input} for b in tool_use_blocks]

            if response.stop_reason != "tool_use":
                trace.record_node(
                    "conclusion",
                    input_summary=f"第 {step + 1} 轮模型输出",
                    output_summary="".join(text_parts),
                )
                steps.append(
                    {"step": step, "assistant_text": "".join(text_parts), "tool_uses": []}
                )
                break

            tool_results = []
            result_blocks = []
            for block in tool_use_blocks:
                sql = (block.input or {}).get("sql", "")
                trace.record_node("sql_generation", input_summary="LLM tool_use", output_summary=sql)

                # ---- 第一层/第二层/第三层：SQL 校验 ----
                validation = validate_sql(sql, question=question, metric_key=metric_key)
                reliability["sql_validations"].append({**validation.to_dict(), "sql": sql})
                if not validation.passed:
                    reliability["blocked_sql"] += 1
                    trace.record_node(
                        "sql_validation",
                        status="failed",
                        input_summary=sql,
                        output_summary=validation.error_message(),
                    )
                    trace.record_node(
                        "error_repair",
                        input_summary="SQL 未通过校验",
                        output_summary="已把失败原因回喂模型，要求修正后重试",
                    )
                    result_str = (
                        "SQL 校验未通过，查询未执行。请修正后重试："
                        f"{validation.error_message()}"
                    )
                    tool_results.append(
                        {"sql": sql, "result": result_str, "row_count": 0, "blocked": True}
                    )
                    result_blocks.append(
                        {"type": "tool_result", "tool_use_id": block.id, "content": result_str}
                    )
                    continue

                trace.record_node(
                    "sql_validation",
                    status="success",
                    input_summary=sql,
                    output_summary=(
                        f"通过；{len(validation.warnings)} 条范围建议"
                        + (
                            "；" + "；".join(w.message for w in validation.warnings)
                            if validation.warnings
                            else ""
                        )
                    ),
                )

                # ---- SQL 执行（唯一入口；Query Cache 命中则跳过执行）----
                row_count = 0
                block_rows: list[dict[str, Any]] | None = None
                cached = cache_manager.get_query(sql, ())
                try:
                    if cached is not None:
                        optimization["query_cache"]["hits"] += 1
                        block_rows = cached.get("rows") or []
                        last_sql = sql
                        last_rows = block_rows
                        last_truncated = bool(cached.get("truncated"))
                        executed_any = True
                        row_count = len(block_rows)
                        trace.record_node(
                            "sql_execution",
                            status="success",
                            input_summary=sql,
                            output_summary=f"查询缓存命中，{row_count} 行（未重复执行 SQL）",
                        )
                    else:
                        optimization["query_cache"]["misses"] += 1
                        with trace.stage("sql_execution", input_summary=sql) as st:
                            result = run_query(sql)
                            st.output(
                                f"{len(result.rows)} 行，{result.elapsed_ms:.1f}ms，"
                                f"truncated={result.truncated}"
                            )
                        last_sql = sql
                        block_rows = result.rows
                        last_rows = result.rows
                        last_truncated = result.truncated
                        executed_any = True
                        row_count = len(result.rows)
                        cache_manager.put_query(
                            sql,
                            (),
                            rows=result.rows,
                            truncated=result.truncated,
                            elapsed_ms=result.elapsed_ms,
                        )
                    # 回喂模型的结果做行数 / 字符预算裁剪；完整结果仍在 evidence 中
                    result_str, compact_meta = context_manager.tool_result_text(block_rows)
                    optimization["context"]["compacted_results"] += 1
                    optimization["context"]["omitted_rows"] += compact_meta["omitted_rows"]
                    if last_truncated:
                        result_str += (
                            f"\n（注意：结果超过 {DEFAULT_MAX_ROWS} 行已被截断，"
                            f"以上只是前 {DEFAULT_MAX_ROWS} 行。如需精确答案请改用聚合或 LIMIT。）"
                        )
                except UnsafeQueryError as e:
                    result_str = f"查询被拒绝（非只读）：{e}"
                except QueryTimeoutError as e:
                    result_str = f"查询超时被中断：{e}"
                except Exception as e:  # noqa: BLE001 - 把 SQL 错误回喂给 LLM 自我纠正
                    result_str = f"执行出错：{e}"

                # ---- 结果质量校验 ----
                rv = validate_rows(
                    block_rows or [],
                    metric_key=metric_key,
                    truncated=last_truncated if block_rows is not None else False,
                )
                reliability["result_validations"].append({**rv, "sql": sql})
                trace.record_node(
                    "result_validation",
                    status="success" if rv["passed"] else "failed",
                    input_summary=f"{row_count} 行结果",
                    output_summary=f"passed={rv['passed']}，errors={rv['error_count']}，warnings={rv['warning_count']}",
                )

                if row_count:
                    evidence_store.add(
                        query=sql,
                        rows=last_rows,
                        result_summary=f"返回 {row_count} 行",
                    )

                tool_results.append({"sql": sql, "result": result_str, "row_count": row_count})
                result_blocks.append(
                    {"type": "tool_result", "tool_use_id": block.id, "content": result_str}
                )

            steps.append(
                {
                    "step": step,
                    "assistant_text": "".join(text_parts),
                    "tool_uses": tool_uses,
                    "tool_results": tool_results,
                }
            )
            messages.append({"role": "assistant", "content": response.content})
            messages.append({"role": "user", "content": result_blocks})

        final_text = ""
        if response is not None:
            final_text = "".join(
                getattr(b, "text", "") for b in response.content if getattr(b, "type", "") == "text"
            )

        # ---- 证据校验 ----
        with trace.stage(
            "evidence_validation", input_summary=f"{len(evidence_store)} 条查询证据"
        ) as st:
            evidence_report = evidence_validator.claims_from_text(final_text, metric=metric_key)
            st.output(
                f"conclusion {evidence_report['total']} 条，"
                f"verified {evidence_report['verified']} 条，"
                f"unverified {evidence_report['unverified']} 条"
            )
        reliability["evidence"] = evidence_report
        reliability["evidence_items"] = evidence_store.to_dict()

        if not final_text:
            status = "failed"
        elif not executed_any:
            status = "needs_clarification"
        elif not last_rows:
            status = "insufficient_data"
        else:
            status = "ok"

        trace.finish("success" if status == "ok" else status)
        return AgentResponse(
            question=question,
            mode="llm",
            status=status,
            suggestions=(
                []
                if status == "ok"
                else ["补全时间范围与维度", "换一种问法", "切回规则模式 v1"]
            ),
            model=self.model,
            steps=steps,
            sql=last_sql,
            rows=last_rows,
            truncated=last_truncated,
            answer=final_text or "（agent 未给出文本回答）",
            usage={
                "input_tokens": total_input,
                "output_tokens": total_output,
                "cache_read_input_tokens": total_cache_read,
                "estimated_cost": round(total_cost, 6),
                "cost_currency": pricing_currency,
                "pricing_demo": pricing_demo,
                "unknown_price_calls": unknown_cost_calls,
            },
            reliability=self._finalize_reliability(reliability, status),
            trace=trace.to_dict(),
            claims=evidence_report["claims"],
            optimization=optimization,
        ).to_dict()

    @staticmethod
    def _finalize_reliability(reliability: dict[str, Any], status: str) -> dict[str, Any]:
        """把 SQL / 结果 / 证据三类校验汇总成一个可读结论。"""
        if status != "ok":
            reliability["overall"] = "not_applicable"
            return reliability
        evidence = reliability.get("evidence") or {}
        result_failed = any(
            not item.get("passed", True) for item in reliability.get("result_validations", [])
        )
        if (
            reliability.get("blocked_sql")
            or result_failed
            or evidence.get("unverified")
        ):
            reliability["overall"] = "needs_review"
        else:
            reliability["overall"] = "trusted"
        return reliability
```


### `backend/agents/business_ops.py`

- 行数：1117 ｜ 大小：44684 bytes ｜ 语言：python

```python
from __future__ import annotations

import math
from collections import defaultdict
from dataclasses import dataclass
from datetime import date, datetime, time as dt_time, timedelta
from statistics import mean, stdev
from typing import Any

from backend.tools.sql_executor import run_query

"""经营分析 Agent：把「数据查出来」升级成「把数据分析清楚」。

与 SqlAgent（自然语言→SQL）分工：SqlAgent 负责把数据查出来，
BusinessOpsAgent 负责规则化、可解释的业务分析——异动诊断、贡献度拆解、
用户/商家分层、A/B 实验分析。两者共享底层 run_query 与只读安全基线。

分析能力用规则（Python 计算）实现，可解释、可测试；不做 LLM 黑盒，
因为「GMV 跌了 → 定位到哪个维度贡献了多少」这种结论必须有可验证的数字证据。
"""

# 可诊断的指标白名单：列名 → 中文标签
METRICS: dict[str, str] = {
    "gmv": "GMV",
    "orders": "订单量",
    "clicks": "点击量",
    "impressions": "曝光量",
}


@dataclass
class _Period:
    start: str
    end: str
    days: int
    total: float


class BusinessOpsAgent:
    """规则化经营分析。数据来自 daily_metrics（本地生活平台每日指标）。"""

    # ---- 工作台总览 ----

    def overview(self, current_days: int = 3, baseline_days: int = 3) -> dict[str, Any]:
        """工作台首页总览：核心 KPI、趋势、头部维度与异动预览。

        与诊断接口共用同一份 daily_metrics 数据与窗口口径，避免首页和
        诊断页出现两个不一致的「最近 3 天」。
        """
        rows = run_query(
            "SELECT date, city, category, impressions, clicks, orders, gmv "
            "FROM daily_metrics"
        ).rows
        if not rows:
            return {"type": "overview", "answer": "暂无数据。", "kpis": [], "trend": []}

        dates = sorted({r["date"] for r in rows})
        cur_start, cur_end, cur_dates = _window(dates, dates[-1], current_days, 0)
        base_start, base_end, base_dates = _window(
            dates, dates[-1], baseline_days, current_days
        )
        cur_rows = [r for r in rows if r["date"] in cur_dates]
        base_rows = [r for r in rows if r["date"] in base_dates]
        cur = _sum_metrics(cur_rows)
        base = _sum_metrics(base_rows)

        # 最近 7 天逐日趋势（不足 7 天则全量）
        trend_dates = dates[-7:]
        trend: list[dict[str, Any]] = []
        for d in trend_dates:
            day = _sum_metrics([r for r in rows if r["date"] == d])
            trend.append(
                {
                    "date": d,
                    "gmv": day["gmv"],
                    "orders": day["orders"],
                    "impressions": day["impressions"],
                    "clicks": day["clicks"],
                    "ctr": _ratio(day["clicks"], day["impressions"]),
                    "order_cvr": _ratio(day["orders"], day["clicks"]),
                    "aov": _ratio(day["gmv"], day["orders"]),
                }
            )

        kpis = [
            _kpi("gmv", "GMV", cur["gmv"], base["gmv"], "currency", trend, "gmv"),
            _kpi("orders", "订单量", cur["orders"], base["orders"], "number", trend, "orders"),
            _kpi(
                "order_cvr", "下单转化率",
                _ratio(cur["orders"], cur["clicks"]),
                _ratio(base["orders"], base["clicks"]),
                "percent", trend, "order_cvr", rate=True,
            ),
            _kpi(
                "aov", "客单价",
                _ratio(cur["gmv"], cur["orders"]),
                _ratio(base["gmv"], base["orders"]),
                "currency", trend, "aov",
            ),
        ]

        top_city = _top_dimension(cur_rows, "city")
        top_category = _top_dimension(cur_rows, "category")

        # 异动预览：城市维度贡献额绝对值前 4
        city_contrib = _contributions(
            cur_rows, base_rows, key=lambda r: r["city"], value_key="gmv"
        )
        preview = sorted(city_contrib, key=lambda c: abs(c["change"]), reverse=True)[:4]
        preview = [
            {
                "name": c["dim"],
                "current": c["current"],
                "baseline": c["baseline"],
                "change": c["change"],
                "contribution_ratio": c["contribution_ratio"],
            }
            for c in preview
        ]

        total_change = cur["gmv"] - base["gmv"]
        direction = "增长" if total_change >= 0 else "下滑"
        driver = preview[0] if preview else None
        insight = (
            f"最近 {current_days} 天 GMV {direction} ¥{abs(total_change):,.0f}"
            f"（{_signed_pct(_ratio(total_change, base['gmv']))}）。"
        )
        if driver:
            insight += (
                f"{'主要拉动' if driver['change'] >= 0 else '主要拖累'}来自"
                f"{driver['name']}（{_signed_money(driver['change'])}）。"
            )

        return {
            "type": "overview",
            "data_range": {
                "start": dates[0],
                "end": dates[-1],
                "days": len(dates),
                "freshness": dates[-1],
            },
            "current_period": {"start": cur_start, "end": cur_end, "days": current_days},
            "baseline_period": {"start": base_start, "end": base_end, "days": baseline_days},
            "kpis": kpis,
            "trend": trend,
            "top_city": top_city,
            "top_category": top_category,
            "anomaly_preview": preview,
            "insight": insight,
            "data_quality": _data_quality(len(rows), dates[0], dates[-1]),
        }

    # ---- 转化漏斗 ----

    def funnel(self, days: int = 7, dimension: str | None = "city") -> dict[str, Any]:
        """曝光 → 点击 → 下单转化漏斗，并定位转化损耗最大的环节。"""
        if dimension not in (None, "city", "category"):
            raise ValueError("dimension 只能是 city / category / 空")

        rows = run_query(
            "SELECT date, city, category, impressions, clicks, orders FROM daily_metrics"
        ).rows
        if not rows:
            return {"type": "funnel", "stages": [], "answer": "暂无漏斗数据。"}

        dates = sorted({r["date"] for r in rows})
        window = set(dates[-max(1, days):])
        rows = [r for r in rows if r["date"] in window]
        totals = {
            "impressions": sum(r["impressions"] for r in rows),
            "clicks": sum(r["clicks"] for r in rows),
            "orders": sum(r["orders"] for r in rows),
        }

        stages = _funnel_stages(totals)
        bottleneck = max(stages[1:], key=lambda s: 1 - s["rate_from_prev"])

        by_dimension: list[dict[str, Any]] = []
        if dimension:
            groups: dict[str, dict[str, int]] = defaultdict(
                lambda: {"impressions": 0, "clicks": 0, "orders": 0}
            )
            for r in rows:
                g = groups[r[dimension]]
                for k in totals:
                    g[k] += r[k]
            for name, g in groups.items():
                by_dimension.append(
                    {
                        "name": name,
                        **g,
                        "ctr": _ratio(g["clicks"], g["impressions"]),
                        "order_cvr": _ratio(g["orders"], g["clicks"]),
                        "order_rate": _ratio(g["orders"], g["impressions"]),
                    }
                )
            by_dimension.sort(key=lambda x: x["orders"], reverse=True)

        return {
            "type": "funnel",
            "window": {"start": min(window), "end": max(window), "days": len(window)},
            "stages": stages,
            "bottleneck": {
                "key": bottleneck["key"],
                "label": bottleneck["label"],
                "rate_from_prev": bottleneck["rate_from_prev"],
                "drop_from_prev": 1 - bottleneck["rate_from_prev"],
                "hint": f"{bottleneck['label']}环节转化率最低，是当前漏斗的主要损耗点。",
            },
            "by_dimension": by_dimension,
            "dimension": dimension,
            "answer": (
                f"最近 {len(window)} 天曝光 {totals['impressions']:,} → 点击 "
                f"{totals['clicks']:,}（CTR {_ratio(totals['clicks'], totals['impressions']) * 100:.1f}%）→ "
                f"下单 {totals['orders']:,}（点击转化 {_ratio(totals['orders'], totals['clicks']) * 100:.1f}%）。"
                f"主要损耗在「{bottleneck['label']}」环节。"
            ),
        }

    # ---- 留存 / 复购 ----

    def retention(self, days: int = 7) -> dict[str, Any]:
        """用户复购与简化留存：按首单日期分 cohort，看 D0-D6 回访率。

        数据来自 user_orders 明细。演示数据每位用户固定 10 单，因此复购率
        天然偏高——这在报告里必须明确标注，不能包装成真实业务留存。
        """
        # 明细分析需要全量用户订单，显式放宽行数上限（默认 200 行是给 LLM 查询的保护）
        rows = run_query(
            "SELECT user_id, order_date, gmv FROM user_orders",
            max_rows=50_000,
        ).rows
        if not rows:
            return {"type": "retention", "cohorts": [], "answer": "暂无用户订单数据。"}

        max_date = max(date.fromisoformat(r["order_date"]) for r in rows)
        min_date = min(date.fromisoformat(r["order_date"]) for r in rows)
        user_dates: dict[str, set[date]] = defaultdict(set)
        user_gmv: dict[str, float] = defaultdict(float)
        user_orders: dict[str, int] = defaultdict(int)
        for r in rows:
            d = date.fromisoformat(r["order_date"])
            user_dates[r["user_id"]].add(d)
            user_gmv[r["user_id"]] += r["gmv"]
            user_orders[r["user_id"]] += 1

        first_date = {uid: min(ds) for uid, ds in user_dates.items()}
        cohorts_map: dict[date, list[str]] = defaultdict(list)
        for uid, first in first_date.items():
            cohorts_map[first].append(uid)

        span = min(days - 1, (max_date - min_date).days)
        cohorts: list[dict[str, Any]] = []
        for first in sorted(cohorts_map):
            members = cohorts_map[first]
            curve: list[float | None] = []
            for n in range(days):
                target = first + timedelta(days=n)
                if target > max_date or n > span:
                    curve.append(None)
                else:
                    retained = sum(1 for uid in members if target in user_dates[uid])
                    curve.append(round(retained / len(members), 4) if members else None)
            cohorts.append(
                {
                    "cohort": first.isoformat(),
                    "size": len(members),
                    "retention": curve,
                }
            )

        overall: list[dict[str, Any]] = []
        for n in range(days):
            eligible = [c for c in cohorts if c["retention"][n] is not None]
            if not eligible:
                overall.append({"day": n, "rate": None, "base_users": 0})
                continue
            base_users = sum(c["size"] for c in eligible)
            retained = sum(c["retention"][n] * c["size"] for c in eligible)
            overall.append(
                {
                    "day": n,
                    "rate": round(retained / base_users, 4) if base_users else None,
                    "base_users": base_users,
                }
            )

        total_users = len(user_dates)
        repeat_users = sum(1 for n in user_orders.values() if n >= 2)
        buckets = [
            ("1 单", lambda n: n == 1),
            ("2-3 单", lambda n: 2 <= n <= 3),
            ("4-6 单", lambda n: 4 <= n <= 6),
            ("7 单及以上", lambda n: n >= 7),
        ]
        distribution = []
        for label, pred in buckets:
            users = sum(1 for n in user_orders.values() if pred(n))
            distribution.append(
                {
                    "bucket": label,
                    "users": users,
                    "share": round(users / total_users, 4) if total_users else 0.0,
                }
            )

        # 订单数在演示数据里被固定为 10 单，单看频次分布没有区分度；
        # 再用「有下单的不同日期数」给一个更有信息量的活跃天数分布。
        day_counts = {uid: len(ds) for uid, ds in user_dates.items()}
        activity_buckets = [
            ("1-2 天", lambda n: 1 <= n <= 2),
            ("3-4 天", lambda n: 3 <= n <= 4),
            ("5 天", lambda n: n == 5),
            ("6-7 天", lambda n: n >= 6),
        ]
        activity_distribution = []
        for label, pred in activity_buckets:
            users = sum(1 for n in day_counts.values() if pred(n))
            activity_distribution.append(
                {
                    "bucket": label,
                    "users": users,
                    "share": round(users / total_users, 4) if total_users else 0.0,
                }
            )

        d1 = next((x["rate"] for x in overall if x["day"] == 1), None)
        repurchase_rate = repeat_users / total_users if total_users else 0.0
        avg_orders = sum(user_orders.values()) / total_users if total_users else 0.0
        avg_gmv = sum(user_gmv.values()) / total_users if total_users else 0.0

        return {
            "type": "retention",
            "window": {
                "start": min_date.isoformat(),
                "end": max_date.isoformat(),
                "days": (max_date - min_date).days + 1,
            },
            "total_users": total_users,
            "repurchase_rate": round(repurchase_rate, 4),
            "repeat_users": repeat_users,
            "avg_orders_per_user": round(avg_orders, 2),
            "avg_gmv_per_user": round(avg_gmv, 2),
            "d1_retention": d1,
            "overall": overall,
            "cohorts": cohorts,
            "distribution": distribution,
            "activity_distribution": activity_distribution,
            "caveats": "演示数据每位用户固定 10 单，复购率天然偏高；真实业务需按自然周/月口径重算。",
            "answer": (
                f"{total_users} 个下单用户中，{repeat_users} 人产生复购，复购率 "
                f"{repurchase_rate * 100:.1f}%；D1 回访率 "
                f"{(d1 * 100 if d1 is not None else 0):.1f}%，人均 {avg_orders:.1f} 单、"
                f"¥{avg_gmv:,.0f}。"
            ),
        }

    # ---- 多维度对比 ----

    def dimension_analysis(
        self,
        metric: str = "gmv",
        dimension: str = "city",
        current_days: int = 3,
        baseline_days: int = 3,
    ) -> dict[str, Any]:
        """按城市/品类拆分指标，同时给出当前值、对比期、变化与贡献占比。"""
        if metric not in METRICS:
            raise ValueError(f"不支持的指标 {metric}，可选：{', '.join(METRICS)}")
        if dimension not in ("city", "category"):
            raise ValueError("dimension 只能是 city 或 category")

        rows = run_query(
            f"SELECT date, city, category, {metric} AS v FROM daily_metrics"
        ).rows
        if not rows:
            return {"type": "dimension_analysis", "rows": [], "answer": "暂无数据。"}

        dates = sorted({r["date"] for r in rows})
        _, _, cur_dates = _window(dates, dates[-1], current_days, 0)
        _, _, base_dates = _window(dates, dates[-1], baseline_days, current_days)
        cur_rows = [r for r in rows if r["date"] in cur_dates]
        base_rows = [r for r in rows if r["date"] in base_dates]
        total_change = sum(r["v"] for r in cur_rows) - sum(r["v"] for r in base_rows)
        total_current = sum(r["v"] for r in cur_rows)

        grouped: dict[str, dict[str, float]] = defaultdict(lambda: {"current": 0.0, "baseline": 0.0})
        for r in cur_rows:
            grouped[r[dimension]]["current"] += r["v"]
        for r in base_rows:
            grouped[r[dimension]]["baseline"] += r["v"]

        out = []
        for name, g in grouped.items():
            change = g["current"] - g["baseline"]
            out.append(
                {
                    "name": name,
                    "current": g["current"],
                    "baseline": g["baseline"],
                    "change": change,
                    "share": _ratio(g["current"], total_current),
                    "contribution_ratio": _ratio(change, total_change),
                    "change_relative": _ratio(change, g["baseline"]),
                }
            )
        out.sort(key=lambda x: x["current"], reverse=True)
        for i, item in enumerate(out, start=1):
            item["rank"] = i

        top = out[0] if out else None
        return {
            "type": "dimension_analysis",
            "metric": metric,
            "metric_label": METRICS[metric],
            "dimension": dimension,
            "current_period": {"start": min(cur_dates), "end": max(cur_dates), "days": current_days},
            "baseline_period": {"start": min(base_dates), "end": max(base_dates), "days": baseline_days},
            "total_current": total_current,
            "total_change": total_change,
            "rows": out,
            "answer": (
                f"{METRICS[metric]} 当前周期合计 "
                f"{('¥' + format(total_current, ',.0f')) if metric == 'gmv' else format(total_current, ',.0f')}，"
                f"变化 {(_signed_money(total_change)) if metric == 'gmv' else f'{total_change:+,.0f}'}。"
                + (f"占比最高的是「{top['name']}」（{top['share'] * 100:.1f}%）。" if top else "")
            ),
        }

    def diagnose_anomaly(
        self,
        metric: str = "gmv",
        current_days: int = 3,
        baseline_days: int = 3,
    ) -> dict[str, Any]:
        """异动诊断 + 贡献度分析。

        对比「最近 current_days 天」与「之前 baseline_days 天」的指标变化，
        把总变化拆解到城市、品类、城市×品类三个维度，输出贡献额与贡献占比，
        并给出可读结论。核心是可验证：各维度贡献额之和 == 总变化额。

        metric: gmv / orders / clicks / impressions
        """
        if metric not in METRICS:
            raise ValueError(f"不支持的指标 {metric}，可选：{', '.join(METRICS)}")

        rows = run_query(
            f"SELECT date, city, category, {metric} AS v FROM daily_metrics"
        ).rows
        if not rows:
            return {"type": "anomaly_diagnosis", "metric": metric, "answer": "无数据可诊断。"}

        dates = sorted({r["date"] for r in rows})
        max_date = dates[-1]
        cur_start, cur_end, cur_dates = _window(dates, max_date, current_days, offset=0)
        base_start, base_end, base_dates = _window(
            dates, max_date, baseline_days, offset=current_days
        )

        cur_rows = [r for r in rows if r["date"] in cur_dates]
        base_rows = [r for r in rows if r["date"] in base_dates]
        cur_total = sum(r["v"] for r in cur_rows)
        base_total = sum(r["v"] for r in base_rows)
        change = cur_total - base_total
        relative = change / base_total if base_total else 0.0

        # 三个维度的贡献度拆解
        city_contrib = _contributions(cur_rows, base_rows, key=lambda r: r["city"])
        category_contrib = _contributions(cur_rows, base_rows, key=lambda r: r["category"])
        cross_contrib = _contributions(
            cur_rows, base_rows, key=lambda r: (r["city"], r["category"])
        )

        # 城市×品类交叉里，变动绝对值最大的前 6 个作为「主要驱动维度」
        top_drivers = sorted(cross_contrib, key=lambda c: abs(c["change"]), reverse=True)[:6]

        return {
            "type": "anomaly_diagnosis",
            "metric": metric,
            "metric_label": METRICS[metric],
            "current_period": {
                "start": cur_start,
                "end": cur_end,
                "days": current_days,
                "total": cur_total,
            },
            "baseline_period": {
                "start": base_start,
                "end": base_end,
                "days": baseline_days,
                "total": base_total,
            },
            "change": {"absolute": change, "relative": relative},
            "city_contributions": city_contrib,
            "category_contributions": category_contrib,
            "cross_contributions": cross_contrib,
            "top_drivers": top_drivers,
            "evidence": _evidence(METRICS[metric], top_drivers, change),
            "answer": _compose_answer(METRICS[metric], change, relative, top_drivers),
        }

    # ---- 用户 / 商家分层 ----

    def segment_users(self) -> dict[str, Any]:
        """用户分层：按累计 GMV 分三档（高/中/低价值），看价值集中度。"""
        rows = run_query(
            "SELECT user_id, SUM(gmv) AS gmv FROM user_orders GROUP BY user_id ORDER BY gmv DESC"
        ).rows
        if not rows:
            return {"type": "user_segmentation", "answer": "无用户数据。"}

        total_gmv = sum(r["gmv"] for r in rows)
        total_users = len(rows)
        tiers = _tier_segments(rows, ("高价值", "中价值", "低价值"), (0.2, 0.6, 1.0))
        top = tiers[0]
        return {
            "type": "user_segmentation",
            "method": "gmv_tier",
            "total_users": total_users,
            "total_gmv": total_gmv,
            "segments": tiers,
            "answer": (
                f"共 {total_users} 个用户，累计 GMV ¥{total_gmv:,.0f}。"
                f"{top['tier']}用户（前 20%）{top['user_count']} 人，"
                f"贡献 {top['gmv_share'] * 100:.1f}% 的 GMV，人均 ¥{top['avg_gmv_per_user']:,.0f}。"
            ),
        }

    def segment_shops(self) -> dict[str, Any]:
        """商家分层：按 GMV 排序，看头部商家集中度（帕累托）。"""
        rows = run_query(
            "SELECT s.shop_name, s.city, s.category, SUM(o.gmv) AS gmv "
            "FROM user_orders o JOIN shops s ON o.shop_id = s.shop_id "
            "GROUP BY s.shop_id ORDER BY gmv DESC"
        ).rows
        if not rows:
            return {"type": "shop_segmentation", "answer": "无商家数据。"}

        total_gmv = sum(r["gmv"] for r in rows)
        total_shops = len(rows)
        top_n = max(1, round(total_shops * 0.2))
        top_share = sum(r["gmv"] for r in rows[:top_n]) / total_gmv if total_gmv else 0.0

        top_shops = [
            {**r, "gmv_share": r["gmv"] / total_gmv if total_gmv else 0.0}
            for r in rows[:5]
        ]
        top_names = "、".join(f"{s['shop_name']}(¥{s['gmv']:,.0f})" for s in top_shops[:3])
        return {
            "type": "shop_segmentation",
            "total_shops": total_shops,
            "total_gmv": total_gmv,
            "top_shops": top_shops,
            "pareto": {"top_20pct_shop_share": top_share},
            "answer": (
                f"共 {total_shops} 家商家。前 {top_n} 家（约 20%）贡献了 "
                f"{top_share * 100:.1f}% 的 GMV，头部集中度{'高' if top_share > 0.5 else '一般'}。"
                f"头部商家：{top_names}。"
            ),
        }

    # ---- A/B 实验分析 ----

    def analyze_experiment(self) -> dict[str, Any]:
        """A/B 实验分析：主指标 + 显著性 + 置信区间 + 护栏 + 分流检查 + 决策建议。

        主指标是人均 GMV；护栏指标是人均订单数与客单价。用大样本 z 检验
        （Welch t-test 的正态近似）判断差异是否显著，并显式检查：
        - SRM：实际分流是否符合 50/50
        - 置信区间：效应大小是否稳定
        - MDE：当前样本量能检测到的最小效应
        - 护栏：主指标提升是否以牺牲其他指标为代价

        只有「主指标显著提升 + 护栏通过 + 分流正常」才建议全量。
        """
        rows = run_query(
            "SELECT u.experiment_group AS grp, o.user_id AS user_id, "
            "SUM(o.gmv) AS gmv, COUNT(*) AS orders "
            "FROM user_orders o JOIN users u ON o.user_id = u.user_id "
            "GROUP BY u.experiment_group, o.user_id",
            max_rows=50_000,
        ).rows
        groups: dict[str, list[dict[str, Any]]] = {"control": [], "treatment": []}
        for r in rows:
            if r["grp"] in groups:
                groups[r["grp"]].append(r)
        if not groups["control"] or not groups["treatment"]:
            return {"type": "ab_experiment", "answer": "缺少实验分组数据。"}

        control = _group_stats(groups["control"])
        treatment = _group_stats(groups["treatment"])
        n1, n2 = control["n"], treatment["n"]

        # 主指标：人均 GMV
        se = math.sqrt(control["std_gmv"] ** 2 / n1 + treatment["std_gmv"] ** 2 / n2)
        diff = treatment["avg_gmv"] - control["avg_gmv"]
        z = diff / se if se else 0.0
        p = 2 * (1 - _norm_cdf(abs(z)))
        significant = p < 0.05
        lift_rel = diff / control["avg_gmv"] if control["avg_gmv"] else 0.0
        ci_low = diff - 1.96 * se
        ci_high = diff + 1.96 * se

        # 护栏指标：人均订单数、客单价（用户级 AOV）
        guardrails = [
            _guardrail(
                "orders_per_user", "人均订单数",
                control["avg_orders"], treatment["avg_orders"],
                control["std_orders"], treatment["std_orders"], n1, n2,
            ),
            _guardrail(
                "aov", "客单价",
                control["avg_aov"], treatment["avg_aov"],
                control["std_aov"], treatment["std_aov"], n1, n2,
            ),
        ]
        srm = _srm(n1, n2)
        mde_rel = (1.96 + 0.84) * se / control["avg_gmv"] if control["avg_gmv"] else 0.0
        decision = _experiment_decision(significant, lift_rel, guardrails, srm)

        return {
            "type": "ab_experiment",
            "experiment": {
                "id": "exp_checkout_uplift_2026_09",
                "name": "结算页改版实验",
                "hypothesis": "简化结算路径可降低下单摩擦，从而提升人均 GMV。",
                "primary_metric": "人均 GMV",
                "guardrail_metrics": ["人均订单数", "客单价"],
                "design": "用户级 50/50 随机分流",
                "start": "2026-09-08",
                "end": "2026-09-14",
                "owner": "增长实验组",
                "status": "已完成",
                "alpha": 0.05,
            },
            "metric": "人均 GMV",
            "sample": {
                "total_users": n1 + n2,
                "control_users": n1,
                "treatment_users": n2,
                "total_orders": control["total_orders"] + treatment["total_orders"],
            },
            "control": {
                "user_count": n1,
                "avg_gmv": control["avg_gmv"],
                "std": control["std_gmv"],
                "total_gmv": control["total_gmv"],
                "avg_orders": control["avg_orders"],
                "avg_aov": control["avg_aov"],
            },
            "treatment": {
                "user_count": n2,
                "avg_gmv": treatment["avg_gmv"],
                "std": treatment["std_gmv"],
                "total_gmv": treatment["total_gmv"],
                "avg_orders": treatment["avg_orders"],
                "avg_aov": treatment["avg_aov"],
            },
            "lift": {"absolute": diff, "relative": lift_rel},
            "confidence_interval": {
                "level": 0.95,
                "low": ci_low,
                "high": ci_high,
                "low_relative": ci_low / control["avg_gmv"] if control["avg_gmv"] else 0.0,
                "high_relative": ci_high / control["avg_gmv"] if control["avg_gmv"] else 0.0,
                "excludes_zero": ci_low > 0 or ci_high < 0,
            },
            "statistical_test": {
                "method": "z-test（Welch t-test 大样本近似）",
                "z": z,
                "p_value": p,
                "significant": significant,
                "alpha": 0.05,
            },
            "power": {
                "alpha": 0.05,
                "power": 0.8,
                "mde_relative": mde_rel,
                "note": f"按当前样本量与方差，80% 把握能检测到约 {mde_rel * 100:.1f}% 的相对变化。",
            },
            "srm": srm,
            "guardrails": guardrails,
            "decision": decision,
            "answer": _experiment_answer(
                control["avg_gmv"], treatment["avg_gmv"], lift_rel, p,
                significant, decision, srm,
            ),
        }


def _tier_segments(
    rows: list[dict[str, Any]], labels: tuple[str, ...], bounds: tuple[float, ...]
) -> list[dict[str, Any]]:
    """按累计 GMV 从高到低切分，返回各档统计（人数 / GMV / 占比 / 人均）。"""
    total_gmv = sum(r["gmv"] for r in rows)
    n = len(rows)
    segments = []
    prev_idx = 0
    for label, bound in zip(labels, bounds):
        end_idx = min(n, round(n * bound))
        bucket = rows[prev_idx:end_idx]
        prev_idx = end_idx
        gmv = sum(r["gmv"] for r in bucket)
        segments.append(
            {
                "tier": label,
                "user_count": len(bucket),
                "gmv": gmv,
                "gmv_share": gmv / total_gmv if total_gmv else 0.0,
                "avg_gmv_per_user": gmv / len(bucket) if bucket else 0.0,
            }
        )
    return segments


def _norm_cdf(z: float) -> float:
    """标准正态分布 CDF（用 erf 实现，零依赖）。"""
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


def _window(
    dates: list[str], max_date: str, days: int, offset: int
) -> tuple[str, str, set[str]]:
    """从 max_date 往前数 offset 天开始，取 days 天的窗口。返回 (start, end, 日期集合)。"""
    idx = len(dates) - 1 - offset
    end = dates[idx]
    start = dates[max(0, idx - days + 1)]
    window = set(dates[max(0, idx - days + 1) : idx + 1])
    return start, end, window


def _contributions(
    cur_rows: list[dict[str, Any]],
    base_rows: list[dict[str, Any]],
    key: Any,
    value_key: str = "v",
) -> list[dict[str, Any]]:
    """按 key（city / category / (city,category)）分组，算两个周期贡献额与贡献占比。"""
    cur_map: dict[Any, float] = {}
    base_map: dict[Any, float] = {}
    for r in cur_rows:
        cur_map[key(r)] = cur_map.get(key(r), 0.0) + r[value_key]
    for r in base_rows:
        base_map[key(r)] = base_map.get(key(r), 0.0) + r[value_key]

    total_change = sum(cur_map.values()) - sum(base_map.values())
    denom = sum(abs(cur_map.get(k, 0.0) - base_map.get(k, 0.0)) for k in set(cur_map) | set(base_map))

    result = []
    for k in sorted(set(cur_map) | set(base_map)):
        current = cur_map.get(k, 0.0)
        baseline = base_map.get(k, 0.0)
        delta = current - baseline
        if isinstance(k, tuple):
            dim = {"city": k[0], "category": k[1]}
        else:
            dim = {"dim": k}
        result.append(
            {
                **dim,
                "current": current,
                "baseline": baseline,
                "change": delta,
                "contribution_ratio": delta / total_change if total_change else 0.0,
                "attention": abs(delta) / denom if denom else 0.0,
            }
        )
    # 按贡献额降序：正向拉动在前
    return sorted(result, key=lambda c: c["change"], reverse=True)


def _evidence(label: str, top_drivers: list[dict[str, Any]], change: float) -> str:
    if not top_drivers:
        return "无显著维度变动。"
    direction = "增长" if change >= 0 else "下降"
    pieces = []
    for d in top_drivers[:3]:
        where = f"{d.get('city', '')}×{d.get('category', '')}" if "city" in d else d["dim"]
        sign = "增" if d["change"] >= 0 else "减"
        pieces.append(f"{where} {sign} ¥{abs(d['change']):,.0f}")
    return f"整体{label}{direction} ¥{abs(change):,.0f}，主要来自：" + "、".join(pieces)


def _compose_answer(
    label: str,
    change: float,
    relative: float,
    top_drivers: list[dict[str, Any]],
) -> str:
    if not top_drivers:
        return f"{label}无变化。"
    direction = "上升" if change >= 0 else "下降"
    arrow = "↑" if change >= 0 else "↓"
    lines = [
        f"最近周期 {label} {direction} ¥{abs(change):,.0f}（{arrow}{relative * 100:.1f}%）。",
        "主要驱动维度：",
    ]
    for d in top_drivers[:4]:
        where = f"{d.get('city', '')}·{d.get('category', '')}" if "city" in d else d["dim"]
        sign = "拉动增长" if d["change"] >= 0 else "拖累"
        lines.append(f"  - {where}：{sign} ¥{abs(d['change']):,.0f}")
    return "\n".join(lines)


# ---- 工作台总览 / 漏斗 / 实验的辅助函数 ----


def _sum_metrics(rows: list[dict[str, Any]]) -> dict[str, float]:
    """把每日行汇总成核心指标合计。"""
    return {
        "impressions": float(sum(r.get("impressions", 0) for r in rows)),
        "clicks": float(sum(r.get("clicks", 0) for r in rows)),
        "orders": float(sum(r.get("orders", 0) for r in rows)),
        "gmv": float(sum(r.get("gmv", 0) for r in rows)),
    }


def _ratio(numerator: float, denominator: float) -> float:
    return numerator / denominator if denominator else 0.0


def _data_quality(row_count: int, start: str | None, end: str | None) -> dict[str, Any]:
    """数据可信度信息：最后更新时间、覆盖范围与状态。

    V1.0 是单机演示，没有真实调度。这里按业务的 T+1 口径定义「应更新时间」：
    数据覆盖到 end，则 T+1 06:00 应完成刷新。状态只看「当前时间距应更新时间」，
    不因为写报告 / 埋点而改变，也不伪造实时数据。
    """
    coverage = f"{start} ~ {end}" if start and end else "—"
    if row_count <= 0:
        return {
            "source": "合成演示数据",
            "row_count": row_count,
            "last_updated": None,
            "status": "error",
            "status_label": "异常",
            "coverage": coverage,
            "refresh_cadence": "T+1（演示数据为静态快照）",
            "note": "数据表为空，请检查数据初始化。",
        }
    if not start or not end:
        return {
            "source": "合成演示数据",
            "row_count": row_count,
            "last_updated": None,
            "status": "error",
            "status_label": "异常",
            "coverage": coverage,
            "refresh_cadence": "T+1（演示数据为静态快照）",
            "note": "无法确认数据覆盖范围。",
        }

    try:
        refresh_at = datetime.combine(
            date.fromisoformat(end) + timedelta(days=1), dt_time(6, 0)
        )
    except ValueError:
        return {
            "source": "合成演示数据",
            "row_count": row_count,
            "last_updated": None,
            "status": "error",
            "status_label": "异常",
            "coverage": coverage,
            "refresh_cadence": "T+1（演示数据为静态快照）",
            "note": "数据日期格式异常，无法判断是否最新。",
        }

    last_updated = refresh_at.isoformat(timespec="seconds")
    age_hours = (datetime.now() - refresh_at).total_seconds() / 3600
    if age_hours > 48:
        status, label = "delayed", "延迟"
    else:
        status, label = "normal", "正常"

    return {
        "source": "合成演示数据",
        "row_count": row_count,
        "last_updated": last_updated,
        "status": status,
        "status_label": label,
        "coverage": coverage,
        "refresh_cadence": "T+1（演示数据为静态快照）",
        "note": (
            f"数据覆盖 {start} ~ {end}，按 T+1 预计刷新时间 {last_updated.replace('T', ' ')}；"
            "当前为静态演示数据，不会自动更新。"
        ),
    }


def _safe_stdev(values: list[float]) -> float:
    return stdev(values) if len(values) > 1 else 0.0


def _kpi(
    key: str,
    label: str,
    value: float,
    baseline: float,
    fmt: str,
    trend: list[dict[str, Any]],
    trend_key: str,
    rate: bool = False,
) -> dict[str, Any]:
    """构造一个 KPI 卡片：当前值 + 对比期 + 变化 + 迷你趋势。"""
    delta = value - baseline
    return {
        "key": key,
        "label": label,
        "value": round(value, 4),
        "baseline": round(baseline, 4),
        "delta": round(delta, 4),
        "delta_relative": round(delta / baseline, 4) if baseline else 0.0,
        "delta_type": "pp" if rate else "relative",
        "format": fmt,
        "good_direction": "up",
        "trend": [{"date": t["date"], "value": round(t.get(trend_key, 0.0), 4)} for t in trend],
    }


def _top_dimension(rows: list[dict[str, Any]], key: str) -> dict[str, Any] | None:
    if not rows:
        return None
    grouped: dict[str, dict[str, float]] = defaultdict(lambda: {"gmv": 0.0, "orders": 0.0})
    for r in rows:
        grouped[r[key]]["gmv"] += r["gmv"]
        grouped[r[key]]["orders"] += r["orders"]
    name, g = max(grouped.items(), key=lambda kv: kv[1]["gmv"])
    total_gmv = sum(v["gmv"] for v in grouped.values())
    return {
        "name": name,
        "gmv": round(g["gmv"], 2),
        "orders": int(g["orders"]),
        "share": round(_ratio(g["gmv"], total_gmv), 4),
    }


def _signed_pct(value: float) -> str:
    return f"{value * 100:+.1f}%"


def _signed_money(value: float) -> str:
    sign = "+" if value >= 0 else "-"
    return f"{sign}¥{abs(value):,.0f}"


def _funnel_stages(totals: dict[str, int]) -> list[dict[str, Any]]:
    specs = (("impressions", "曝光"), ("clicks", "点击"), ("orders", "下单"))
    top = totals["impressions"]
    prev: int | None = None
    stages: list[dict[str, Any]] = []
    for key, label in specs:
        value = totals[key]
        rate_prev = 1.0 if prev is None else _ratio(value, prev)
        stages.append(
            {
                "key": key,
                "label": label,
                "value": value,
                "rate_from_prev": round(rate_prev, 4),
                "rate_from_top": round(_ratio(value, top), 4),
                "drop_from_prev": round(1 - rate_prev, 4) if prev is not None else 0.0,
            }
        )
        prev = value
    return stages


def _group_stats(items: list[dict[str, Any]]) -> dict[str, float]:
    """实验分组统计：用户数、人均 GMV、订单数、客单价。"""
    n = len(items)
    gmvs = [float(x["gmv"]) for x in items]
    orders = [float(x["orders"]) for x in items]
    aovs = [g / o for g, o in zip(gmvs, orders) if o]
    return {
        "n": n,
        "avg_gmv": mean(gmvs) if gmvs else 0.0,
        "std_gmv": _safe_stdev(gmvs),
        "total_gmv": sum(gmvs),
        "total_orders": int(sum(orders)),
        "avg_orders": mean(orders) if orders else 0.0,
        "std_orders": _safe_stdev(orders),
        "avg_aov": mean(aovs) if aovs else 0.0,
        "std_aov": _safe_stdev(aovs),
    }


def _guardrail(
    key: str,
    label: str,
    control: float,
    treatment: float,
    control_std: float,
    treatment_std: float,
    n1: int,
    n2: int,
) -> dict[str, Any]:
    """护栏指标：组间差异 + 显著性 + 是否出现负向回退。"""
    diff = treatment - control
    relative = diff / control if control else 0.0
    se = math.sqrt(control_std ** 2 / n1 + treatment_std ** 2 / n2)
    z = diff / se if se else 0.0
    p = 2 * (1 - _norm_cdf(abs(z)))
    if relative < -0.05 and p < 0.05:
        status, passed, level = "未通过", False, "critical"
    elif relative < 0 and p < 0.05:
        status, passed, level = "预警", True, "warning"
    else:
        status, passed, level = "通过", True, "good"
    return {
        "key": key,
        "label": label,
        "control": round(control, 4),
        "treatment": round(treatment, 4),
        "diff": round(diff, 4),
        "relative": round(relative, 4),
        "p_value": round(p, 4),
        "status": status,
        "pass": passed,
        "level": level,
    }


def _srm(n1: int, n2: int) -> dict[str, Any]:
    """样本比例失衡检查（SRM）：卡方拟合优度，df=1。"""
    total = n1 + n2
    if total == 0:
        return {"pass": False, "p_value": 0.0, "note": "无样本"}
    expected = total / 2
    chi2 = ((n1 - expected) ** 2 + (n2 - expected) ** 2) / expected
    p = 2 * (1 - _norm_cdf(math.sqrt(chi2)))
    return {
        "method": "卡方拟合优度检验（df=1）",
        "control": n1,
        "treatment": n2,
        "observed_ratio": round(n1 / total, 4),
        "expected_ratio": 0.5,
        "chi_square": round(chi2, 4),
        "p_value": round(p, 4),
        "pass": p >= 0.001,
        "note": "p < 0.001 视为分流异常，实验结论不可用。" if p < 0.001 else "分流比例正常。",
    }


def _experiment_decision(
    significant: bool,
    lift_rel: float,
    guardrails: list[dict[str, Any]],
    srm: dict[str, Any],
) -> dict[str, Any]:
    """把统计结果翻译成产品/业务能执行的建议。"""
    failures = [g["label"] for g in guardrails if not g["pass"]]
    if not srm["pass"]:
        return {
            "status": "blocked",
            "label": "不可用：分流异常",
            "summary": "样本比例不符合 50/50 设计，先排查分流与埋点，暂不解读实验结果。",
            "rationale": [f"SRM p 值 {srm['p_value']:.4f} < 0.001"],
            "next_steps": ["检查分流 SDK / 实验配置", "核对曝光与下单埋点是否漏报", "修复后重跑实验"],
        }
    if not significant:
        return {
            "status": "hold",
            "label": "继续观测",
            "summary": "主指标差异不显著，当前样本不足以支持全量决策。",
            "rationale": [f"主指标提升 {lift_rel * 100:+.1f}%，p ≥ 0.05"],
            "next_steps": ["延长实验周期或扩大样本", "复核指标口径与异常值", "评估是否值得继续投入"],
        }
    if lift_rel > 0 and not failures:
        return {
            "status": "ship",
            "label": "建议全量",
            "summary": "主指标显著提升，且护栏指标未出现负向回退。",
            "rationale": [
                f"主指标提升 {lift_rel * 100:+.1f}%，p < 0.05",
                "分流比例正常，护栏指标通过",
            ],
            "next_steps": ["灰度放量并监控护栏", "固化实验结论到指标知识库", "纳入下一轮经营复盘"],
        }
    if lift_rel > 0 and failures:
        return {
            "status": "canary",
            "label": "建议灰度观察",
            "summary": "主指标提升，但存在护栏指标回退，直接全量有业务风险。",
            "rationale": [f"主指标提升 {lift_rel * 100:+.1f}%", f"护栏异常：{'、'.join(failures)}"],
            "next_steps": ["小流量灰度并设置止损线", "定位护栏回退原因", "确认可接受后再放量"],
        }
    return {
        "status": "stop",
        "label": "建议停止",
        "summary": "主指标显著下降，不建议继续推广该方案。",
        "rationale": [f"主指标变化 {lift_rel * 100:+.1f}%，p < 0.05"],
        "next_steps": ["回滚实验方案", "复盘假设与实验设计", "提出下一版优化假设"],
    }


def _experiment_answer(
    control_gmv: float,
    treatment_gmv: float,
    lift_rel: float,
    p: float,
    significant: bool,
    decision: dict[str, Any],
    srm: dict[str, Any],
) -> str:
    base = (
        f"实验组（treatment）人均 GMV ¥{treatment_gmv:,.0f}，"
        f"对照组 ¥{control_gmv:,.0f}，变化 {lift_rel * 100:+.1f}%。"
    )
    if significant:
        base += f"差异显著（p={p:.4f} < 0.05）。"
    else:
        base += f"差异不显著（p={p:.4f}），暂不能下结论。"
    if not srm["pass"]:
        base += " 但样本比例异常（SRM p<0.001），结论不可用。"
    base += f"决策建议：{decision['label']}。"
    return base
```


### `backend/agents/ecommerce_ops.py`

- 行数：320 ｜ 大小：15217 bytes ｜ 语言：python

```python
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date, datetime
from statistics import mean
from typing import Any

from backend.services.data_loader import DataBundle


def money(value: float) -> float:
    return round(value, 2)


def ratio(numerator: float, denominator: float) -> float:
    return round(numerator / denominator, 4) if denominator else 0.0


def percent(value: float) -> float:
    return round(value * 100, 2)


def parse_day(value: str) -> date:
    return datetime.strptime(value, "%Y-%m-%d").date()


REVIEW_KEYWORDS = {
    "quality": ("质量", "坏", "故障", "漏水", "续航", "不准", "破损"),
    "logistics": ("物流", "快递", "包装", "破损", "慢"),
    "size": ("尺码", "偏大", "偏小", "尺寸"),
    "experience": ("难用", "复杂", "不舒服", "噪音", "刺激"),
    "service": ("客服", "售后", "退货", "退款"),
}


ISSUE_LABELS = {
    "quality": "产品质量/性能",
    "logistics": "物流包装",
    "size": "尺码规格",
    "experience": "使用体验",
    "service": "售后服务",
}


class EcommerceOpsAgent:
    """Rule-based operations agent with explainable business calculations."""

    def __init__(self, data: DataBundle) -> None:
        self.data = data
        self.products = {item["product_id"]: item for item in data.products}
        self.orders_by_product = self._group_by(data.orders, "product_id")
        self.traffic_by_product = {
            item["product_id"]: item for item in data.traffic
        }
        self.ads_by_product = self._group_by(data.ads, "product_id")
        self.reviews_by_product = self._group_by(data.reviews, "product_id")

    @staticmethod
    def _group_by(rows: list[dict[str, Any]], key: str) -> dict[str, list[dict[str, Any]]]:
        grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for row in rows:
            grouped[row[key]].append(row)
        return grouped

    def analyze(self) -> dict[str, Any]:
        products = [self._product_metrics(product) for product in self.data.products]
        recommendations = self._recommend(products)
        overview = self._overview(products, recommendations)
        report = self._report(overview, recommendations, products)
        return {
            "overview": overview,
            "products": products,
            "recommendations": recommendations,
            "report": report,
        }

    def _product_metrics(self, product: dict[str, Any]) -> dict[str, Any]:
        product_id = product["product_id"]
        orders = self.orders_by_product.get(product_id, [])
        ads = self.ads_by_product.get(product_id, [])
        reviews = self.reviews_by_product.get(product_id, [])
        traffic = self.traffic_by_product.get(product_id, {})

        units = sum(order["quantity"] for order in orders)
        revenue = sum(order["revenue"] for order in orders)
        refunds = sum(order["refund_amount"] for order in orders)
        product_cost = units * product["cost_price"]
        ad_spend = sum(row["spend"] for row in ads)
        ad_revenue = sum(row["revenue_from_ads"] for row in ads)
        clicks = traffic.get("clicks", 0)
        conversions = traffic.get("conversions", 0)
        first_day = min((parse_day(row["order_date"]) for row in orders), default=date.today())
        last_day = max((parse_day(row["order_date"]) for row in orders), default=date.today())
        active_days = max((last_day - first_day).days + 1, 1)
        daily_units = units / active_days
        stock_days = product["stock"] / daily_units if daily_units else 999
        margin_per_unit = product["sale_price"] - product["cost_price"]
        gross_profit = revenue - product_cost - refunds - ad_spend
        negative_reviews = [row for row in reviews if row["rating"] <= 3]
        issue_counts = self._review_issue_counts(negative_reviews)

        return {
            "product_id": product_id,
            "product_name": product["product_name"],
            "category": product["category"],
            "sale_price": product["sale_price"],
            "cost_price": product["cost_price"],
            "stock": product["stock"],
            "safety_stock": product["safety_stock"],
            "lead_time_days": product["lead_time_days"],
            "units_sold": units,
            "daily_units": round(daily_units, 2),
            "revenue": money(revenue),
            "refund_amount": money(refunds),
            "refund_rate": ratio(refunds, revenue),
            "gross_profit": money(gross_profit),
            "margin_per_unit": money(margin_per_unit),
            "traffic": {
                "impressions": traffic.get("impressions", 0),
                "clicks": clicks,
                "conversions": conversions,
                "conversion_rate": ratio(conversions, clicks),
            },
            "ads": {
                "spend": money(ad_spend),
                "revenue": money(ad_revenue),
                "roi": ratio(ad_revenue, ad_spend),
                "clicks": sum(row["clicks"] for row in ads),
                "conversions": sum(row["conversions"] for row in ads),
            },
            "reviews": {
                "count": len(reviews),
                "avg_rating": round(mean([row["rating"] for row in reviews]), 2) if reviews else 0,
                "negative_count": len(negative_reviews),
                "top_issues": issue_counts,
            },
            "stock_days": round(stock_days, 1),
        }

    def _review_issue_counts(self, reviews: list[dict[str, Any]]) -> list[dict[str, Any]]:
        counter: Counter[str] = Counter()
        for review in reviews:
            content = review["content"]
            for issue, keywords in REVIEW_KEYWORDS.items():
                if any(keyword in content for keyword in keywords):
                    counter[issue] += 1
        return [
            {"issue": issue, "label": ISSUE_LABELS[issue], "count": count}
            for issue, count in counter.most_common(3)
        ]

    def _recommend(self, products: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
        return {
            "replenishment": self._replenishment_actions(products),
            "markdown": self._markdown_actions(products),
            "ads": self._ad_actions(products),
            "review_fixes": self._review_actions(products),
        }

    def _replenishment_actions(self, products: list[dict[str, Any]]) -> list[dict[str, Any]]:
        actions = []
        for item in products:
            forecast_units = item["daily_units"] * (item["lead_time_days"] + 7)
            target_stock = max(item["safety_stock"], forecast_units)
            shortage = max(0, round(target_stock - item["stock"]))
            if shortage > 0:
                estimated_loss = shortage * item["margin_per_unit"]
                actions.append(
                    {
                        "product_id": item["product_id"],
                        "product_name": item["product_name"],
                        "action": f"补货 {shortage} 件",
                        "reason": f"库存仅覆盖 {item['stock_days']} 天，低于采购提前期加安全销售窗口。",
                        "estimated_profit": money(estimated_loss),
                        "priority": "high" if item["stock_days"] < 5 else "medium",
                    }
                )
        return sorted(actions, key=lambda row: row["estimated_profit"], reverse=True)

    def _markdown_actions(self, products: list[dict[str, Any]]) -> list[dict[str, Any]]:
        actions = []
        for item in products:
            if item["stock_days"] > 45 and item["traffic"]["conversion_rate"] < 0.035:
                cash_release = item["stock"] * item["cost_price"] * 0.18
                actions.append(
                    {
                        "product_id": item["product_id"],
                        "product_name": item["product_name"],
                        "action": "做 10%-15% 阶梯降价或组合促销",
                        "reason": f"库存可售 {item['stock_days']} 天，转化率只有 {percent(item['traffic']['conversion_rate'])}%。",
                        "estimated_cash_release": money(cash_release),
                        "priority": "medium",
                    }
                )
        return sorted(actions, key=lambda row: row["estimated_cash_release"], reverse=True)

    def _ad_actions(self, products: list[dict[str, Any]]) -> list[dict[str, Any]]:
        actions = []
        for item in products:
            roi = item["ads"]["roi"]
            spend = item["ads"]["spend"]
            if spend <= 0:
                continue
            if roi < 1.4:
                saved = spend * 0.45
                actions.append(
                    {
                        "product_id": item["product_id"],
                        "product_name": item["product_name"],
                        "action": "暂停低 ROI 广告并重写投放人群",
                        "reason": f"广告 ROI 为 {roi}，低于健康线 1.4。",
                        "estimated_saving": money(saved),
                        "type": "stop",
                        "priority": "high",
                    }
                )
            elif roi > 3 and item["stock_days"] > 10:
                incremental_profit = spend * 0.2 * max(roi - 1, 0) * 0.35
                actions.append(
                    {
                        "product_id": item["product_id"],
                        "product_name": item["product_name"],
                        "action": "提高 20% 预算并保留 ROI 监控",
                        "reason": f"广告 ROI 为 {roi}，且库存覆盖 {item['stock_days']} 天。",
                        "estimated_profit": money(incremental_profit),
                        "type": "boost",
                        "priority": "medium",
                    }
                )
        return sorted(actions, key=lambda row: row.get("estimated_saving", row.get("estimated_profit", 0)), reverse=True)

    def _review_actions(self, products: list[dict[str, Any]]) -> list[dict[str, Any]]:
        actions = []
        for item in products:
            top_issues = item["reviews"]["top_issues"]
            if item["reviews"]["avg_rating"] < 4.2 or item["refund_rate"] > 0.08:
                issue_text = "、".join(issue["label"] for issue in top_issues) or "评价体验"
                refund_reduction = item["refund_amount"] * 0.25
                actions.append(
                    {
                        "product_id": item["product_id"],
                        "product_name": item["product_name"],
                        "action": f"优先处理{issue_text}问题",
                        "reason": f"评分 {item['reviews']['avg_rating']}，退款率 {percent(item['refund_rate'])}%。",
                        "estimated_profit": money(refund_reduction),
                        "priority": "high" if item["refund_rate"] > 0.1 else "medium",
                    }
                )
        return sorted(actions, key=lambda row: row["estimated_profit"], reverse=True)

    def _overview(
        self, products: list[dict[str, Any]], recommendations: dict[str, list[dict[str, Any]]]
    ) -> dict[str, Any]:
        gmv = sum(item["revenue"] for item in products)
        refunds = sum(item["refund_amount"] for item in products)
        ad_spend = sum(item["ads"]["spend"] for item in products)
        gross_profit = sum(item["gross_profit"] for item in products)
        clicks = sum(item["traffic"]["clicks"] for item in products)
        conversions = sum(item["traffic"]["conversions"] for item in products)
        ad_revenue = sum(item["ads"]["revenue"] for item in products)
        stockout_loss = sum(row["estimated_profit"] for row in recommendations["replenishment"])
        ad_saving = sum(row.get("estimated_saving", 0) for row in recommendations["ads"])
        ad_profit = sum(row.get("estimated_profit", 0) for row in recommendations["ads"])
        review_profit = sum(row["estimated_profit"] for row in recommendations["review_fixes"])
        cash_release = sum(row["estimated_cash_release"] for row in recommendations["markdown"])
        projected_profit_lift = stockout_loss + ad_saving + ad_profit + review_profit

        return {
            "gmv": money(gmv),
            "gross_profit": money(gross_profit),
            "refund_rate": ratio(refunds, gmv),
            "conversion_rate": ratio(conversions, clicks),
            "ad_roi": ratio(ad_revenue, ad_spend),
            "ad_spend": money(ad_spend),
            "stockout_risk_count": len(recommendations["replenishment"]),
            "low_roi_ad_count": len([row for row in recommendations["ads"] if row["type"] == "stop"]),
            "review_risk_count": len(recommendations["review_fixes"]),
            "projected_profit_lift": money(projected_profit_lift),
            "ad_waste_saving": money(ad_saving),
            "stockout_loss_prevented": money(stockout_loss),
            "inventory_cash_release": money(cash_release),
            "manual_analysis_minutes": 120,
            "agent_analysis_minutes": 5,
            "time_saved_minutes": 115,
        }

    def _report(
        self,
        overview: dict[str, Any],
        recommendations: dict[str, list[dict[str, Any]]],
        products: list[dict[str, Any]],
    ) -> str:
        top_products = sorted(products, key=lambda row: row["gross_profit"], reverse=True)[:3]
        weak_products = sorted(products, key=lambda row: row["gross_profit"])[:2]
        lines = [
            "电商经营诊断 Agent 周报",
            "",
            f"本期 GMV 为 ¥{overview['gmv']:,}，毛利为 ¥{overview['gross_profit']:,}，广告 ROI 为 {overview['ad_roi']}。",
            f"Agent 识别出 {overview['stockout_risk_count']} 个缺货风险、{overview['low_roi_ad_count']} 个低 ROI 广告、{overview['review_risk_count']} 个评价/退款风险。",
            f"预计可带来 ¥{overview['projected_profit_lift']:,} 利润改善，并释放 ¥{overview['inventory_cash_release']:,} 库存现金。",
            "",
            "高价值商品：",
        ]
        lines.extend(
            f"- {item['product_name']}：毛利 ¥{item['gross_profit']:,}，库存覆盖 {item['stock_days']} 天。"
            for item in top_products
        )
        lines.append("")
        lines.append("需要关注商品：")
        lines.extend(
            f"- {item['product_name']}：毛利 ¥{item['gross_profit']:,}，退款率 {percent(item['refund_rate'])}%，广告 ROI {item['ads']['roi']}。"
            for item in weak_products
        )
        lines.append("")
        lines.append("下周行动优先级：")
        for group in ("replenishment", "ads", "review_fixes", "markdown"):
            for action in recommendations[group][:2]:
                value = action.get("estimated_profit", action.get("estimated_saving", action.get("estimated_cash_release", 0)))
                lines.append(f"- {action['product_name']}：{action['action']}，预计影响 ¥{value:,}。")
        return "\n".join(lines)
```


### `backend/agents/pipeline.py`

- 行数：198 ｜ 大小：6766 bytes ｜ 语言：python

```python
from __future__ import annotations

import secrets
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Iterator

"""Agent 执行状态机（模块一 · 可解释执行的骨架，模块二负责持久化）。

把一次分析拆成命名节点，每个节点记录：状态、耗时、输入/输出摘要、失败原因、
重试次数。它不是「展示模型隐藏思维链」，而是可审计的执行事实：

    intent → schema_retrieval → plan → sql_generation → sql_validation
          → sql_execution → result_validation → conclusion → evidence_validation

设计取舍：
- 记录摘要，不记录原始用户数据 / 完整结果集。摘要长度统一裁剪，避免 Trace
  变成第二个数据仓库，也避免把敏感字段写进日志。
- 节点失败不吞异常：stage() 记录后继续向上抛，由调用方决定重试或终止。
- trace_id 在问题进入 Agent 时生成，模块二会把它作为主键落库，并和
  analysis_tasks.task_id 关联。
"""

NODE_NAMES: tuple[str, ...] = (
    "intent",
    "schema_retrieval",
    "plan",
    "llm_call",
    "sql_generation",
    "sql_validation",
    "sql_execution",
    "error_repair",
    "result_validation",
    "conclusion",
    "evidence_validation",
)

_MAX_SUMMARY = 180


def new_trace_id() -> str:
    now = datetime.now()
    return f"trace_{now:%Y%m%d_%H%M%S}_{secrets.token_hex(2).upper()}"


def summarize(value: Any, limit: int = _MAX_SUMMARY) -> str:
    """把任意输入压成一行可读摘要；绝不写入完整结果集。"""
    if value is None:
        return ""
    text = str(value).replace("\n", " ").strip()
    return text if len(text) <= limit else text[: limit - 1] + "…"


@dataclass
class StageRecord:
    node_name: str
    status: str = "success"  # success | failed | skipped
    input_summary: str = ""
    output_summary: str = ""
    duration_ms: float = 0.0
    error_message: str | None = None
    retry_count: int = 0
    started_at: str = ""
    finished_at: str = ""
    step_index: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "step_index": self.step_index,
            "node_name": self.node_name,
            "status": self.status,
            "input_summary": self.input_summary,
            "output_summary": self.output_summary,
            "duration_ms": round(self.duration_ms, 2),
            "error_message": self.error_message,
            "retry_count": self.retry_count,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
        }


class StageHandle:
    """在 with 块内让调用方补充输出摘要 / 显式状态。"""

    def __init__(self, record: StageRecord) -> None:
        self.record = record

    def output(self, summary: Any) -> None:
        self.record.output_summary = summarize(summary)

    def skip(self, reason: str = "") -> None:
        self.record.status = "skipped"
        if reason:
            self.record.output_summary = summarize(reason)


class PipelineTrace:
    """一次 Agent 运行的状态机记录（内存态）。"""

    def __init__(self, question: str, trace_id: str | None = None) -> None:
        self.trace_id = trace_id or new_trace_id()
        self.question = question
        self.status = "running"
        self.started_at = datetime.now().isoformat(timespec="milliseconds")
        self.finished_at: str | None = None
        self.stages: list[StageRecord] = []

    @contextmanager
    def stage(
        self,
        node_name: str,
        *,
        input_summary: Any = "",
        retry_count: int = 0,
    ) -> Iterator[StageHandle]:
        record = StageRecord(
            node_name=node_name,
            input_summary=summarize(input_summary),
            retry_count=retry_count,
            started_at=datetime.now().isoformat(timespec="milliseconds"),
            step_index=len(self.stages),
        )
        handle = StageHandle(record)
        started = time.perf_counter()
        failed = False
        try:
            yield handle
        except Exception as exc:  # noqa: BLE001 - 记录后原样抛出，不改变控制流
            failed = True
            record.status = "failed"
            record.error_message = summarize(exc, 400)
            raise
        finally:
            if not failed:
                record.status = handle.record.status
            record.duration_ms = (time.perf_counter() - started) * 1000
            record.finished_at = datetime.now().isoformat(timespec="milliseconds")
            self.stages.append(record)

    def record_node(
        self,
        node_name: str,
        *,
        status: str = "success",
        input_summary: Any = "",
        output_summary: Any = "",
        error_message: str | None = None,
        retry_count: int = 0,
        duration_ms: float = 0.0,
    ) -> StageRecord:
        """记录一个已经发生的事件（例如 LLM 的一次工具调用）。"""
        record = StageRecord(
            node_name=node_name,
            status=status,
            input_summary=summarize(input_summary),
            output_summary=summarize(output_summary),
            error_message=summarize(error_message, 400) if error_message else None,
            retry_count=retry_count,
            duration_ms=duration_ms,
            started_at=datetime.now().isoformat(timespec="milliseconds"),
            finished_at=datetime.now().isoformat(timespec="milliseconds"),
            step_index=len(self.stages),
        )
        self.stages.append(record)
        return record

    def finish(self, status: str | None = None) -> "PipelineTrace":
        if status:
            self.status = status
        elif self.failed_nodes:
            self.status = "failed"
        elif self.status == "running":
            self.status = "success"
        self.finished_at = datetime.now().isoformat(timespec="milliseconds")
        return self

    @property
    def failed_nodes(self) -> list[StageRecord]:
        return [s for s in self.stages if s.status == "failed"]

    @property
    def total_duration_ms(self) -> float:
        return sum(s.duration_ms for s in self.stages)

    def to_dict(self) -> dict[str, Any]:
        return {
            "trace_id": self.trace_id,
            "question": self.question,
            "status": self.status,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "total_duration_ms": round(self.total_duration_ms, 2),
            "node_count": len(self.stages),
            "failed_node_count": len(self.failed_nodes),
            "stages": [s.to_dict() for s in self.stages],
        }
```


### `backend/skills/__init__.py`

- 行数：0 ｜ 大小：0 bytes ｜ 语言：python

```python

```


### `backend/skills/local_life_skills.py`

- 行数：110 ｜ 大小：3787 bytes ｜ 语言：python

```python
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Callable

"""具名查询能力（skills）。

每个 skill 封装一条「带参数的查询意图」，返回 {intent, sql, params, describe}，
并自带触发模式（patterns）注册进 SKILL_REGISTRY——v1 SqlAgent 遍历注册表派发，
新增 skill 只需在本文件加一个 @register_skill 函数，agent 侧零改动。
第二版 LLM 可绕过 skill 直接生成 SQL——无论哪种，SQL 最终都交给 tools.sql_executor 执行。
"""


@dataclass(frozen=True)
class Skill:
    intent: str
    description: str
    patterns: tuple[re.Pattern[str], ...]
    build: Callable[[str], dict[str, Any]]  # question -> {intent, sql, params, describe}

    def matches(self, question: str) -> bool:
        return any(p.search(question) for p in self.patterns)


# 意图名 → Skill 的注册表；v1 据此派发，API 层据此展示支持的意图
SKILL_REGISTRY: dict[str, Skill] = {}


def register_skill(
    intent: str, description: str, patterns: list[str]
) -> Callable[[Callable[[str], dict[str, Any]]], Callable[[str], dict[str, Any]]]:
    """把「问题模式 → 参数化 SQL 构造函数」注册为可派发的 skill。"""

    def decorator(build: Callable[[str], dict[str, Any]]):
        SKILL_REGISTRY[intent] = Skill(
            intent=intent,
            description=description,
            patterns=tuple(re.compile(p) for p in patterns),
            build=build,
        )
        return build

    return decorator


def match_skill(question: str) -> dict[str, Any] | None:
    """按注册顺序匹配问题，返回第一个命中的 skill 构造结果；无命中返回 None。"""
    for skill in SKILL_REGISTRY.values():
        if skill.matches(question):
            return skill.build(question)
    return None


def _extract_city(question: str, default: str = "天津") -> str:
    cities = ("天津", "北京", "上海", "广州")
    for city in cities:
        if city in question:
            return city
    return default


def top_category_by_gmv(city: str) -> dict[str, Any]:
    """回答「某城市哪个品类 GMV 最高」：按品类汇总 GMV 降序。"""
    return {
        "intent": "top_category_by_gmv",
        "describe": f"查询城市「{city}」各品类 GMV 汇总，按降序排列",
        "sql": (
            "SELECT category, SUM(gmv) AS total_gmv "
            "FROM daily_metrics "
            "WHERE city = ? "
            "GROUP BY category "
            "ORDER BY total_gmv DESC"
        ),
        "params": (city,),
    }


def total_gmv_by_city() -> dict[str, Any]:
    """回答「各城市 GMV 多少 / 哪个城市 GMV 最高」：按城市汇总 GMV 降序。"""
    return {
        "intent": "total_gmv_by_city",
        "describe": "查询各城市 GMV 汇总，按降序排列",
        "sql": (
            "SELECT city, SUM(gmv) AS total_gmv "
            "FROM daily_metrics "
            "GROUP BY city "
            "ORDER BY total_gmv DESC"
        ),
        "params": (),
    }


@register_skill(
    "top_category_by_gmv",
    "某城市各品类 GMV 汇总排序（如：最近天津哪个品类的 GMV 最高？）",
    [r"哪个品类.*GMV\s*最高", r"GMV.*最高的品类", r"哪个品类.*最高"],
)
def _build_top_category_by_gmv(question: str) -> dict[str, Any]:
    return top_category_by_gmv(_extract_city(question))


@register_skill(
    "total_gmv_by_city",
    "各城市 GMV 汇总排序（如：哪个城市的 GMV 最高？）",
    [r"哪个城市.*GMV", r"GMV.*最高的城市", r"各城市.*GMV", r"城市.*GMV.*(最高|排名|排行|汇总|对比)"],
)
def _build_total_gmv_by_city(question: str) -> dict[str, Any]:
    return total_gmv_by_city()
```


## 3. 业务分析与工具调用


### `backend/services/__init__.py`

- 行数：0 ｜ 大小：0 bytes ｜ 语言：python

```python

```


### `backend/services/data_loader.py`

- 行数：65 ｜ 大小：1483 bytes ｜ 语言：python

```python
from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path
from typing import Any


ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT_DIR / "data" / "raw"


@dataclass(frozen=True)
class DataBundle:
    products: list[dict[str, Any]]
    orders: list[dict[str, Any]]
    traffic: list[dict[str, Any]]
    ads: list[dict[str, Any]]
    reviews: list[dict[str, Any]]


NUMERIC_FIELDS = {
    "cost_price",
    "sale_price",
    "stock",
    "safety_stock",
    "lead_time_days",
    "quantity",
    "revenue",
    "refund_amount",
    "impressions",
    "clicks",
    "conversions",
    "spend",
    "revenue_from_ads",
    "rating",
}


def _coerce_value(key: str, value: str) -> Any:
    value = value.strip()
    if key in NUMERIC_FIELDS:
        number = float(value)
        return int(number) if number.is_integer() else number
    return value


def read_csv(name: str) -> list[dict[str, Any]]:
    path = DATA_DIR / name
    with path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        return [
            {key: _coerce_value(key, value) for key, value in row.items()}
            for row in reader
        ]


def load_data() -> DataBundle:
    return DataBundle(
        products=read_csv("products.csv"),
        orders=read_csv("orders.csv"),
        traffic=read_csv("traffic.csv"),
        ads=read_csv("ads.csv"),
        reviews=read_csv("reviews.csv"),
    )
```


### `backend/analysis/history.py`

- 行数：121 ｜ 大小：3968 bytes ｜ 语言：python

```python
from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from backend.database.connection import get_connection

"""分析任务历史：把每次 SQL 查询 / 经营诊断落库，可回看、可追踪。

与 execute_query 的只读约束分开——历史写入走独立的写连接（get_connection），
不经过 SQL Agent 的只读入口，因为这是系统自身的记录，不属于「用户数据查询」。
"""

_TABLE = "analysis_history"


def _ensure_table(conn) -> None:
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {_TABLE} (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id       TEXT,
            kind          TEXT NOT NULL,
            mode          TEXT,
            question      TEXT,
            metric        TEXT,
            sql           TEXT,
            answer        TEXT,
            result_json   TEXT,
            latency_ms    REAL,
            input_tokens  INTEGER,
            output_tokens INTEGER,
            created_at    TEXT NOT NULL
        )
        """
    )
    # 兼容已存在的开发库：老表没有 task_id 时补列，不丢历史数据。
    columns = {row["name"] for row in conn.execute(f"PRAGMA table_info({_TABLE})")}
    if "task_id" not in columns:
        conn.execute(f"ALTER TABLE {_TABLE} ADD COLUMN task_id TEXT")


def record_history(entry: dict[str, Any]) -> int:
    """写入一条分析历史，返回自增 id。"""
    conn = get_connection()
    try:
        _ensure_table(conn)
        cur = conn.execute(
            f"""
            INSERT INTO {_TABLE}
                (task_id, kind, mode, question, metric, sql, answer, result_json,
                 latency_ms, input_tokens, output_tokens, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                entry.get("task_id"),
                entry.get("kind", "analysis"),
                entry.get("mode"),
                entry.get("question"),
                entry.get("metric"),
                entry.get("sql"),
                entry.get("answer"),
                json.dumps(entry.get("result", {}), ensure_ascii=False) if entry.get("result") else None,
                entry.get("latency_ms"),
                entry.get("input_tokens"),
                entry.get("output_tokens"),
                datetime.now().isoformat(timespec="seconds"),
            ),
        )
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()


def list_history(limit: int = 50) -> list[dict[str, Any]]:
    """按时间倒序返回历史（result_json 解析回 dict）。"""
    conn = get_connection()
    try:
        _ensure_table(conn)
        rows = conn.execute(
            f"SELECT * FROM {_TABLE} ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        out = []
        for r in rows:
            item = dict(r)
            item["result"] = json.loads(item["result_json"]) if item["result_json"] else None
            item.pop("result_json", None)
            out.append(item)
        return out
    finally:
        conn.close()


def get_history(history_id: int) -> dict[str, Any] | None:
    conn = get_connection()
    try:
        _ensure_table(conn)
        row = conn.execute(f"SELECT * FROM {_TABLE} WHERE id = ?", (history_id,)).fetchone()
        if not row:
            return None
        item = dict(row)
        item["result"] = json.loads(item["result_json"]) if item["result_json"] else None
        item.pop("result_json", None)
        return item
    finally:
        conn.close()


def clear_history() -> int:
    """清空历史，返回删除条数。"""
    conn = get_connection()
    try:
        _ensure_table(conn)
        n = conn.execute(f"SELECT COUNT(*) FROM {_TABLE}").fetchone()[0]
        conn.execute(f"DELETE FROM {_TABLE}")
        conn.commit()
        return int(n)
    finally:
        conn.close()
```


### `backend/analysis/metrics_catalog.py`

- 行数：457 ｜ 大小：20028 bytes ｜ 语言：python

```python
from __future__ import annotations

from typing import Any

"""指标口径知识库（Metric Catalog）。

解决「同一个指标，运营、产品、分析师各说各话」的问题：每个指标都登记
定义、计算公式、数据源、统计粒度、负责团队、更新频率和口径注意事项。
它是三个地方共用的单一事实源：

1. 指标中心页面（用户查口径）
2. LLM SQL Agent 的 RAG 上下文（生成 SQL 前注入口径，减少「同名不同义」）
3. 报告与验收文档（结论引用同一套定义）

这里只登记「认证口径」（status=certified）与少量「观察指标」（status=watch），
演示项目不追求指标数量，追求每个指标都说得清、查得到、能复核。
"""

# 指标分类：用于指标中心筛选与报告分组
CATEGORIES: tuple[str, ...] = ("核心规模", "转化效率", "用户价值", "实验评估", "质量与运营")

# 口径治理信息（V1.0 统一登记；变更历史从纳入指标中心开始记录）
CATALOG_VERSION = "V1.0"
CATALOG_UPDATED_AT = "2026-11-24"

_CATEGORY_SCENARIOS: dict[str, list[str]] = {
    "核心规模": ["经营总览与趋势", "异动贡献度拆解", "多维对比"],
    "转化效率": ["转化漏斗", "异动诊断", "实验主指标与护栏评估"],
    "用户价值": ["留存复购", "用户/商家分层", "A/B 实验主指标"],
    "实验评估": ["A/B 实验有效性判断", "实验复盘报告"],
    "质量与运营": ["评测与质量看板", "产品迭代评估"],
}

_CATEGORY_PERIODS: dict[str, str] = {
    "核心规模": "日（演示数据窗口 7 天）",
    "转化效率": "日（演示数据窗口 7 天，先汇总再相除）",
    "用户价值": "日 / 7 日窗口（按指标定义）",
    "实验评估": "实验周期（结束后 T+1）",
    "质量与运营": "实时 / 按日（随埋点更新）",
}


def _metric_type(metric: dict[str, Any]) -> str:
    """按单位与公式粗分指标类型，仅用于指标中心展示与检索。"""
    if metric["category"] == "实验评估":
        return "统计指标"
    if metric["category"] == "质量与运营":
        return "运营指标"
    if metric["unit"] == "%":
        return "比率指标"
    if "/" in metric["unit"] or "/" in metric["formula"]:
        return "派生指标"
    return "规模指标"


def _enrich_metric(metric: dict[str, Any]) -> dict[str, Any]:
    """在原始口径上补齐治理字段；不改变任何计算公式。"""
    return {
        **metric,
        "metric_type": _metric_type(metric),
        "period": _CATEGORY_PERIODS.get(metric["category"], "日"),
        "version": CATALOG_VERSION,
        "updated_at": CATALOG_UPDATED_AT,
        "scenarios": list(_CATEGORY_SCENARIOS.get(metric["category"], [])),
        "change_history": [
            {
                "version": CATALOG_VERSION,
                "date": CATALOG_UPDATED_AT,
                "change": "纳入指标中心：统一名称、公式、数据源与口径注意事项，并接入问答 RAG、报告与评测。",
                "owner": metric["owner"],
            }
        ],
    }

METRIC_CATALOG: list[dict[str, Any]] = [
    {
        "key": "gmv",
        "name": "GMV",
        "aliases": ("成交总额", "交易额", "销售额", "营收"),
        "category": "核心规模",
        "definition": "统计周期内所有成交订单的商品交易总额，单位为元。演示数据中为本地生活平台到店业务的成交金额。",
        "formula": "SUM(daily_metrics.gmv)",
        "source": "daily_metrics",
        "grain": "日期 × 城市 × 品类",
        "unit": "元",
        "dimensions": ("date", "city", "category"),
        "owner": "经营分析组",
        "freshness": "T+1",
        "status": "certified",
        "caveats": "不扣除退款与补贴；演示数据为合成数据，仅用于项目评测。",
        "related": ("orders", "aov", "ab_lift"),
    },
    {
        "key": "orders",
        "name": "订单量",
        "aliases": ("订单数", "成交单量", "单量"),
        "category": "核心规模",
        "definition": "统计周期内成交的订单笔数。一个用户同一天在同一商家多笔支付按多笔计算。",
        "formula": "SUM(daily_metrics.orders)",
        "source": "daily_metrics",
        "grain": "日期 × 城市 × 品类",
        "unit": "单",
        "dimensions": ("date", "city", "category"),
        "owner": "经营分析组",
        "freshness": "T+1",
        "status": "certified",
        "caveats": "与 user_orders 明细的订单口径一致，但聚合表按城市 × 品类汇总。",
        "related": ("gmv", "aov", "order_cvr"),
    },
    {
        "key": "impressions",
        "name": "曝光量",
        "aliases": ("曝光", "展现量", "展示次数"),
        "category": "核心规模",
        "definition": "内容或商品在列表、搜索、推荐等场景被展示给用户的次数。同一用户多次看到会重复计数。",
        "formula": "SUM(daily_metrics.impressions)",
        "source": "daily_metrics",
        "grain": "日期 × 城市 × 品类",
        "unit": "次",
        "dimensions": ("date", "city", "category"),
        "owner": "流量运营组",
        "freshness": "T+1",
        "status": "certified",
        "caveats": "曝光去重口径（UV）另算，本指标为 PV 口径。",
        "related": ("clicks", "ctr"),
    },
    {
        "key": "clicks",
        "name": "点击量",
        "aliases": ("点击", "点击次数", "click"),
        "category": "核心规模",
        "definition": "用户在曝光后点击内容或商品的次数，是曝光到下单的中间环节。",
        "formula": "SUM(daily_metrics.clicks)",
        "source": "daily_metrics",
        "grain": "日期 × 城市 × 品类",
        "unit": "次",
        "dimensions": ("date", "city", "category"),
        "owner": "流量运营组",
        "freshness": "T+1",
        "status": "certified",
        "caveats": "点击后未下单的行为也计入，不能直接等同于意向订单。",
        "related": ("impressions", "ctr", "order_cvr"),
    },
    {
        "key": "ctr",
        "name": "点击率（CTR）",
        "aliases": ("点击率", "CTR", "曝光点击率"),
        "category": "转化效率",
        "definition": "点击量占曝光量的比例，衡量内容/商品对用户的吸引力。",
        "formula": "SUM(clicks) / SUM(impressions)",
        "source": "daily_metrics（派生）",
        "grain": "日期 × 城市 × 品类（汇总后计算）",
        "unit": "%",
        "dimensions": ("date", "city", "category"),
        "owner": "流量运营组",
        "freshness": "T+1",
        "status": "certified",
        "caveats": "先汇总再相除，不能对每日 CTR 取简单平均，否则会被小流量日期拉偏。",
        "related": ("clicks", "impressions"),
    },
    {
        "key": "order_cvr",
        "name": "下单转化率",
        "aliases": ("转化率", "下单率", "CVR", "点击转化率"),
        "category": "转化效率",
        "definition": "订单量占点击量的比例，衡量点击后的成交效率。",
        "formula": "SUM(orders) / SUM(clicks)",
        "source": "daily_metrics（派生）",
        "grain": "日期 × 城市 × 品类（汇总后计算）",
        "unit": "%",
        "dimensions": ("date", "city", "category"),
        "owner": "交易产品组",
        "freshness": "T+1",
        "status": "certified",
        "caveats": "下单后取消/退款未从分子扣除，是「支付口径」而非「净成交口径」。",
        "related": ("orders", "clicks", "ctr"),
    },
    {
        "key": "aov",
        "name": "客单价（AOV）",
        "aliases": ("客单价", "AOV", "平均订单金额"),
        "category": "用户价值",
        "definition": "统计周期内 GMV 除以订单量，反映每笔订单的平均成交金额。",
        "formula": "SUM(gmv) / SUM(orders)",
        "source": "daily_metrics（派生）",
        "grain": "日期 × 城市 × 品类（汇总后计算）",
        "unit": "元/单",
        "dimensions": ("date", "city", "category"),
        "owner": "经营分析组",
        "freshness": "T+1",
        "status": "certified",
        "caveats": "受品类结构影响大；跨品类比较前需做结构拆分。",
        "related": ("gmv", "orders"),
    },
    {
        "key": "arpu",
        "name": "人均 GMV",
        "aliases": ("ARPU", "人均消费", "人均成交额"),
        "category": "用户价值",
        "definition": "统计周期内 GMV 除以去重用户数，是 A/B 实验的核心主指标。",
        "formula": "SUM(user_orders.gmv) / COUNT(DISTINCT user_orders.user_id)",
        "source": "user_orders / users",
        "grain": "用户 × 实验分组",
        "unit": "元/人",
        "dimensions": ("experiment_group", "city", "category"),
        "owner": "增长实验组",
        "freshness": "T+1",
        "status": "certified",
        "caveats": "分母是下单用户数，不是曝光用户数；不能把未下单用户算进来。",
        "related": ("gmv", "ab_lift", "aov"),
    },
    {
        "key": "repurchase_rate",
        "name": "复购率",
        "aliases": ("复购", "重复购买率", "留存率"),
        "category": "用户价值",
        "definition": "统计周期内下单次数 ≥ 2 的用户占全部下单用户的比例。演示数据用 7 天窗口。",
        "formula": "COUNT(user_id WHERE order_count >= 2) / COUNT(DISTINCT user_id)",
        "source": "user_orders",
        "grain": "用户 × 7 日窗口",
        "unit": "%",
        "dimensions": ("city", "category"),
        "owner": "用户运营组",
        "freshness": "T+1",
        "status": "watch",
        "caveats": "演示数据每位用户固定 10 单，复购率天然偏高；真实业务需按自然周/月口径重算。",
        "related": ("arpu", "active_users"),
    },
    {
        "key": "active_users",
        "name": "下单用户数",
        "aliases": ("活跃用户", "用户数", "成交用户数", "DAU"),
        "category": "核心规模",
        "definition": "统计周期内至少产生一笔成交订单的去重用户数。",
        "formula": "COUNT(DISTINCT user_orders.user_id)",
        "source": "user_orders",
        "grain": "用户 × 日期",
        "unit": "人",
        "dimensions": ("date", "city", "experiment_group"),
        "owner": "用户运营组",
        "freshness": "T+1",
        "status": "certified",
        "caveats": "本指标是「成交活跃」口径，不是 App 启动 DAU。",
        "related": ("arpu", "repurchase_rate"),
    },
    {
        "key": "ab_lift",
        "name": "实验提升幅度",
        "aliases": ("提升幅度", "lift", "实验增益"),
        "category": "实验评估",
        "definition": "实验组主指标相对对照组的相对变化：(treatment - control) / control。",
        "formula": "(mean(treatment_gmv) - mean(control_gmv)) / mean(control_gmv)",
        "source": "user_orders / users",
        "grain": "实验 × 分组",
        "unit": "%",
        "dimensions": ("experiment_group", "city"),
        "owner": "增长实验组",
        "freshness": "实验结束后 T+1",
        "status": "certified",
        "caveats": "必须同时看显著性、置信区间和护栏指标，不能只看提升幅度。",
        "related": ("arpu", "ab_p_value", "ab_srm"),
    },
    {
        "key": "ab_p_value",
        "name": "实验 p 值",
        "aliases": ("p值", "显著性", "p-value"),
        "category": "实验评估",
        "definition": "在原假设（两组无差异）成立时，观察到当前或更极端差异的概率。本项目用双侧 z 检验（大样本近似）。",
        "formula": "2 × (1 - Φ(|z|))，z = (mean_treatment - mean_control) / SE",
        "source": "user_orders / users（计算）",
        "grain": "实验 × 主指标",
        "unit": "概率",
        "dimensions": ("experiment_group",),
        "owner": "增长实验组",
        "freshness": "实验结束后 T+1",
        "status": "certified",
        "caveats": "p < 0.05 只说明「不太可能是随机波动」，不说明效应大小或业务价值；需结合置信区间。",
        "related": ("ab_lift", "ab_srm"),
    },
    {
        "key": "ab_srm",
        "name": "样本比例失衡（SRM）",
        "aliases": ("SRM", "样本比例", "分流检查"),
        "category": "实验评估",
        "definition": "检查实际分流比例是否符合设计比例（本项目为 50/50）。p < 0.001 视为分流异常，实验结论不可用。",
        "formula": "χ² = Σ(observed - expected)² / expected；df = 1",
        "source": "users / user_orders（计算）",
        "grain": "实验 × 分组",
        "unit": "p 值",
        "dimensions": ("experiment_group",),
        "owner": "增长实验组",
        "freshness": "实验开始后每日",
        "status": "certified",
        "caveats": "SRM 异常通常来自分流 bug、埋点丢失或样本过滤，必须先排查再解读结果。",
        "related": ("ab_p_value", "ab_lift"),
    },
    {
        "key": "shop_pareto",
        "name": "商家集中度",
        "aliases": ("帕累托", "头部集中度", "商家集中度"),
        "category": "用户价值",
        "definition": "GMV 排名前 20% 的商家贡献的 GMV 占比，衡量供给端集中风险。",
        "formula": "SUM(top_20pct_shops.gmv) / SUM(all_shops.gmv)",
        "source": "user_orders / shops",
        "grain": "商家 × 统计周期",
        "unit": "%",
        "dimensions": ("city", "category"),
        "owner": "商家运营组",
        "freshness": "T+1",
        "status": "watch",
        "caveats": "商家数较少时（本项目 24 家）20% 分位取整方式会影响结果，需在报告中说明。",
        "related": ("gmv",),
    },
    {
        "key": "task_completion_rate",
        "name": "任务完成率",
        "aliases": ("完成率", "任务成功率", "TCR"),
        "category": "质量与运营",
        "definition": "成功完成的分析任务数 / 发起的分析任务数。由前端埋点 task_started / task_completed / task_failed 计算。",
        "formula": "completed_tasks / started_tasks",
        "source": "product_events（产品埋点）",
        "grain": "会话 × 任务",
        "unit": "%",
        "dimensions": ("module", "page", "date"),
        "owner": "产品团队",
        "freshness": "实时",
        "status": "watch",
        "caveats": "演示环境事件量小，仅用于验证埋点与指标口径，不代表真实用户表现。",
        "related": ("feedback_csat", "report_success_rate"),
    },
    {
        "key": "sql_execution_success_rate",
        "name": "SQL 执行成功率",
        "aliases": ("SQL成功率", "查询成功率", "执行成功率"),
        "category": "质量与运营",
        "definition": "成功执行并返回结果的 SQL 次数 / 确实生成 SQL 的请求数。未命中规则、缺 key 等没有生成 SQL 的请求不计入分母。",
        "formula": "successful_sql_events / sql_executed_events",
        "source": "product_events（产品埋点）",
        "grain": "查询 × 日期",
        "unit": "%",
        "dimensions": ("module", "date"),
        "owner": "产品团队",
        "freshness": "实时",
        "status": "watch",
        "caveats": "只统计确实生成 SQL 的请求；失败包含 SQL 执行错误、超时与被拒绝。",
        "related": ("task_completion_rate", "report_success_rate"),
    },
    {
        "key": "feedback_csat",
        "name": "用户满意度（CSAT）",
        "aliases": ("满意度", "CSAT", "好评率"),
        "category": "质量与运营",
        "definition": "用户对回答/分析/报告 1-5 分评分的平均值；同时统计「有用率」（点赞/总反馈）。",
        "formula": "AVG(product_feedback.rating)",
        "source": "product_feedback（产品埋点）",
        "grain": "反馈 × 目标类型",
        "unit": "分（1-5）",
        "dimensions": ("target_type", "date"),
        "owner": "产品团队",
        "freshness": "实时",
        "status": "watch",
        "caveats": "主动反馈有选择偏差，需结合任务完成率与回访访谈解读。",
        "related": ("task_completion_rate",),
    },
    {
        "key": "report_success_rate",
        "name": "报告生成成功率",
        "aliases": ("报告成功率", "报告生成"),
        "category": "质量与运营",
        "definition": "成功生成且包含全部必填章节的报告数 / 发起生成的报告数。",
        "formula": "successful_reports / report_attempts",
        "source": "product_events + reports",
        "grain": "报告 × 日期",
        "unit": "%",
        "dimensions": ("report_type", "date"),
        "owner": "产品团队",
        "freshness": "实时",
        "status": "watch",
        "caveats": "「成功」的定义是结构完整且含数据依据，不只是接口返回 200。",
        "related": ("task_completion_rate", "feedback_csat"),
    },
]

_BY_KEY: dict[str, dict[str, Any]] = {m["key"]: m for m in METRIC_CATALOG}


def list_metrics(query: str | None = None, category: str | None = None) -> list[dict[str, Any]]:
    """返回指标列表（含治理字段），可按关键词和分类过滤。"""
    out = METRIC_CATALOG
    if category:
        out = [m for m in out if m["category"] == category]
    q = (query or "").strip().lower()
    if q:
        out = [
            m
            for m in out
            if q in m["key"].lower()
            or q in m["name"].lower()
            or q in m["definition"].lower()
            or any(q in a.lower() for a in m["aliases"])
        ]
    return [_enrich_metric(m) for m in out]


def get_metric(key: str) -> dict[str, Any] | None:
    """按 key 取单个指标口径（含治理字段）。"""
    metric = _BY_KEY.get(key)
    return _enrich_metric(metric) if metric else None


def matched_metrics(question: str, limit: int = 4) -> list[dict[str, Any]]:
    """从自然语言问题中匹配相关指标口径，供 RAG 注入与右侧口径卡片使用。"""
    q = question or ""
    if not q.strip():
        return []
    scored: list[tuple[int, dict[str, Any]]] = []
    for m in METRIC_CATALOG:
        score = 0
        if m["key"].lower() in q.lower():
            score += 3
        if m["name"] in q:
            score += 3
        for alias in m["aliases"]:
            if alias and alias.lower() in q.lower():
                score += 2
        # 公式/定义里的通用词不参与，避免「订单」命中所有指标
        if score:
            scored.append((score, m))
    scored.sort(key=lambda x: x[0], reverse=True)
    return [m for _, m in scored[:limit]]


def build_metric_context(question: str) -> str:
    """把命中的指标口径拼成 LLM prompt 片段。"""
    metrics = matched_metrics(question)
    if not metrics:
        return ""
    lines = ["【指标口径】"]
    for m in metrics:
        lines.append(
            f"- {m['name']}（{m['key']}）：{m['definition']} 公式：{m['formula']}；"
            f"来源：{m['source']}；注意：{m['caveats']}"
        )
    return "\n".join(lines)


def catalog_summary() -> dict[str, Any]:
    """指标中心首页摘要。"""
    by_category: dict[str, int] = {c: 0 for c in CATEGORIES}
    for m in METRIC_CATALOG:
        by_category[m["category"]] = by_category.get(m["category"], 0) + 1
    return {
        "total": len(METRIC_CATALOG),
        "certified": sum(1 for m in METRIC_CATALOG if m["status"] == "certified"),
        "watch": sum(1 for m in METRIC_CATALOG if m["status"] == "watch"),
        "categories": [{"name": k, "count": v} for k, v in by_category.items()],
    }
```


### `backend/analysis/reports.py`

- 行数：849 ｜ 大小：32053 bytes ｜ 语言：python

```python
from __future__ import annotations

import json
import time
from datetime import datetime
from typing import Any

from backend.agents.business_ops import BusinessOpsAgent, METRICS
from backend.agents.pipeline import PipelineTrace
from backend.analysis import tasks as analysis_tasks
from backend.analysis.metrics_catalog import get_metric
from backend.database.connection import get_connection
from backend.tracing import trace_repository
from backend.validators.evidence_validator import EvidenceStore, EvidenceValidator

"""智能报告：把规则化分析结果组织成一份可读、可复核、可导出的报告。

报告不是让 LLM 自由发挥写小作文，而是把已经算好的指标、异动归因、
漏斗、分层、实验结论按固定结构组装，并逐条附上数据依据。这样：
- 每个结论都能追溯到一个计算/查询
- 报告结构稳定，可做验收与自动化测试
- 导出 Markdown 后可直接进周会材料

报告落库到 reports 表，支持历史查看、复制与下载。
"""

_TABLE = "reports"

REPORT_TYPES: dict[str, str] = {
    "weekly": "经营周报",
    "experiment": "实验复盘",
    "adhoc": "专题分析",
}

REQUIRED_SECTIONS: tuple[str, ...] = (
    "summary",
    "kpis",
    "anomaly",
    "funnel",
    "retention",
    "segments",
    "experiment",
    "recommendations",
    "caveats",
)


def _ensure_table(conn) -> None:
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {_TABLE} (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            task_id       TEXT,
            title         TEXT NOT NULL,
            report_type   TEXT NOT NULL,
            period_start  TEXT,
            period_end    TEXT,
            summary       TEXT,
            markdown      TEXT NOT NULL,
            sections_json TEXT NOT NULL,
            meta_json     TEXT,
            created_at    TEXT NOT NULL
        )
        """
    )
    # 兼容已存在的开发库：老 reports 表补 task_id 列。
    columns = {row["name"] for row in conn.execute(f"PRAGMA table_info({_TABLE})")}
    if "task_id" not in columns:
        conn.execute(f"ALTER TABLE {_TABLE} ADD COLUMN task_id TEXT")


def generate_report(
    report_type: str = "weekly",
    metric: str = "gmv",
    save: bool = True,
    task_id: str | None = None,
) -> dict[str, Any]:
    """生成一份结构化报告；默认落库并返回完整内容。

    报告会创建（或复用传入的）统一分析任务号。任务与报告、分析历史通过
    同一个 task_id 关联，不再只是报告元信息里的一个时间戳。
    """
    if report_type not in REPORT_TYPES:
        raise ValueError(f"不支持的报告类型 {report_type}，可选：{', '.join(REPORT_TYPES)}")
    if metric not in METRICS:
        raise ValueError(f"不支持的指标 {metric}，可选：{', '.join(METRICS)}")

    if task_id is None:
        task_id = analysis_tasks.start_task(
            "report",
            "report",
            mode="report",
            metric=metric,
            params={"report_type": report_type, "save": save},
        )
    started = time.perf_counter()
    trace = PipelineTrace(f"生成报告：{REPORT_TYPES[report_type]} / {metric}")
    try:
        with trace.stage(
            "analysis_execution",
            input_summary=f"report_type={report_type}, metric={metric}",
        ) as stage:
            agent = BusinessOpsAgent()
            overview = agent.overview()
            anomaly = agent.diagnose_anomaly(metric)
            funnel = agent.funnel()
            retention = agent.retention()
            users = agent.segment_users()
            shops = agent.segment_shops()
            experiment = agent.analyze_experiment()
            stage.output("完成总览 / 异动 / 漏斗 / 留存 / 分层 / 实验 7 项规则分析")

        period = overview["data_range"]
        metric_label = METRICS[metric]
        metric_meta = get_metric(metric) or {}
        generated_at = datetime.now()
        report_no = f"RPT-{generated_at:%Y%m%d-%H%M%S}"
        data_quality = overview.get("data_quality") or {}
        meta = {
            "report_no": report_no,
            "task_id": task_id,
            "generated_at": generated_at.isoformat(timespec="seconds"),
            "period": period,
            "data_updated_at": data_quality.get("last_updated"),
            "data_status": data_quality.get("status"),
            "metric_version": metric_meta.get("version", "V1.0"),
            "data_source": "合成演示数据（daily_metrics / user_orders / users / shops）",
            "engine": "规则化分析（BusinessOpsAgent），非 LLM 自由生成",
            "disclaimer": "本报告为项目演示与评测材料，所有数值来自合成数据，不代表真实企业业务提升。",
        }
        title = _title(report_type, period, metric_label)
        summary = _summary(report_type, overview, anomaly, funnel, experiment)
        recommendations = _recommendations(anomaly, funnel, users, shops, experiment)

        sections = _build_sections(
            report_type,
            summary,
            overview,
            anomaly,
            funnel,
            retention,
            users,
            shops,
            experiment,
            recommendations,
        )
        with trace.stage("evidence_validation", input_summary="逐条结论 × 查询证据") as stage:
            evidence_validation = _validate_report_evidence(
                metric_label,
                anomaly,
                funnel,
                users,
                shops,
                experiment,
                recommendations,
            )
            stage.output(
                f"结论 {evidence_validation['total']} 条，"
                f"已验证 {evidence_validation['verified']} 条，"
                f"待复核 {evidence_validation['unverified']} 条"
            )
        meta["evidence_validation"] = {
            key: evidence_validation[key]
            for key in ("passed", "total", "verified", "unverified", "verified_rate")
        }
        # claims 一并落库，报告详情 / Markdown 可以逐条展示「结论 → 证据」
        meta["evidence_claims"] = evidence_validation["claims"]
        markdown = _to_markdown(
            title, report_type, period, metric_label, summary, sections, meta
        )
        markdown += _evidence_markdown(evidence_validation)

        result: dict[str, Any] = {
            "title": title,
            "task_id": task_id,
            "report_type": report_type,
            "report_type_label": REPORT_TYPES[report_type],
            "period": period,
            "metric": metric,
            "metric_label": metric_label,
            "summary": summary,
            "sections": sections,
            "markdown": markdown,
            "meta": meta,
            "evidence_validation": evidence_validation,
            "status": "complete",
        }
        if save:
            result["id"] = record_report(result)

        trace.finish("success")
        try:
            trace_repository.save_trace(
                trace.to_dict(),
                task_id=task_id,
                claims=evidence_validation["claims"],
                evidence=evidence_validation.get("evidence"),
                final_report=summary,
                meta={
                    "kind": "report",
                    "report_type": report_type,
                    "report_id": result.get("id"),
                    "claims": evidence_validation["claims"],
                },
            )
            analysis_tasks.attach_trace(task_id, trace.trace_id)
        except Exception:  # noqa: BLE001 - Trace 写入失败不阻断报告生成
            pass
        result["trace"] = trace.to_dict()
        result["trace_id"] = trace.trace_id

        duration_ms = round((time.perf_counter() - started) * 1000, 1)
        analysis_tasks.finish_task(
            task_id,
            "success",
            result={
                "report_id": result.get("id"),
                "title": title,
                "report_type": report_type,
                "metric": metric,
                "period": period,
            },
            duration_ms=duration_ms,
        )
        if result.get("id"):
            analysis_tasks.attach_report(task_id, result["id"])
        return result
    except Exception as exc:
        trace.finish("failed")
        try:
            trace_repository.save_trace(
                trace.to_dict(),
                task_id=task_id,
                error=str(exc),
                meta={"kind": "report", "report_type": report_type},
            )
        except Exception:  # noqa: BLE001
            pass
        analysis_tasks.finish_task(
            task_id,
            "failed",
            error=str(exc),
            duration_ms=round((time.perf_counter() - started) * 1000, 1),
        )
        raise


def _validate_report_evidence(
    metric_label: str,
    anomaly: dict[str, Any],
    funnel: dict[str, Any],
    users: dict[str, Any],
    shops: dict[str, Any],
    experiment: dict[str, Any],
    recommendations: list[dict[str, str]],
) -> dict[str, Any]:
    """把报告结论逐条绑定到真实计算结果，并校验数值能否复现。

    报告由规则化分析生成，每条结论本来就来自一次计算。这里把「隐式的
    计算关系」显式化成 Evidence + Claim，才能被自动化校验和前端展示；
    没有绑定证据的结论会被标记为待复核，而不是默认可信。
    """
    store = EvidenceStore()
    validator = EvidenceValidator(store)

    cur = float(anomaly.get("current_period", {}).get("total") or 0)
    base = float(anomaly.get("baseline_period", {}).get("total") or 0)
    driver_ev = store.add(
        query="daily_metrics 当前期 vs 基线期聚合（按城市×品类）",
        rows=[{"current": cur, "baseline": base, "change": cur - base}],
        observed_value=cur,
        baseline_value=base,
        result_summary=f"当前期 {cur:,.0f} / 基线期 {base:,.0f}",
    )
    top_drivers = anomaly.get("top_drivers") or []
    driver_detail_ev = store.add(
        query="城市×品类贡献度拆解",
        rows=top_drivers,
        result_summary=f"{len(top_drivers)} 个主要驱动维度",
    )
    funnel_ev = store.add(
        query="曝光→点击→下单漏斗（按环节）",
        rows=list(funnel.get("stages") or []),
        result_summary="漏斗各环节转化率",
    )
    user_ev = store.add(
        query="用户 GMV 分层",
        rows=list(users.get("segments") or []),
        result_summary="用户分层与 GMV 占比",
    )
    shop_ev = store.add(
        query="商家 GMV 集中度（帕累托）",
        rows=[shops.get("pareto") or {}],
        result_summary="前 20% 商家 GMV 占比",
    )
    lift_rel = float((experiment.get("lift") or {}).get("relative") or 0)
    p_value = experiment.get("statistical_test", {}).get("p_value")
    experiment_ev = store.add(
        query="A/B 实验主指标与显著性检验",
        rows=[{"lift_relative": lift_rel, "p_value": p_value or 0}],
        result_summary=f"相对提升 {lift_rel:+.1%}，p={p_value}",
    )

    claims = []
    relative = float((anomaly.get("change") or {}).get("relative") or 0)
    if base:
        claims.append(
            validator.new_claim(
                f"本期{metric_label}较上期变化 {relative:+.1%}",
                evidence_ids=[driver_ev.evidence_id],
                metric=anomaly.get("metric"),
                observed_value=cur,
                baseline_value=base,
                calculation=f"({cur} - {base}) / {base}",
            )
        )
    if top_drivers:
        claims.append(
            validator.new_claim(
                anomaly.get("evidence") or "主要驱动维度",
                evidence_ids=[driver_detail_ev.evidence_id],
                metric=anomaly.get("metric"),
            )
        )

    bottleneck = funnel.get("bottleneck") or {}
    if bottleneck:
        claims.append(
            validator.new_claim(
                f"漏斗最大损耗环节为「{bottleneck.get('label')}」，"
                f"环节转化率 {float(bottleneck.get('rate_from_prev') or 0) * 100:.1f}%",
                evidence_ids=[funnel_ev.evidence_id],
                metric="funnel",
            )
        )

    segments = users.get("segments") or []
    if segments:
        top = segments[0]
        claims.append(
            validator.new_claim(
                f"{top.get('tier')}用户（{top.get('user_count')} 人）贡献 "
                f"{float(top.get('gmv_share') or 0) * 100:.1f}% 的 GMV",
                evidence_ids=[user_ev.evidence_id],
                metric="gmv",
            )
        )

    pareto = float((shops.get("pareto") or {}).get("top_20pct_shop_share") or 0)
    if pareto:
        claims.append(
            validator.new_claim(
                f"前 20% 商家贡献 {pareto * 100:.1f}% 的 GMV",
                evidence_ids=[shop_ev.evidence_id],
                metric="gmv",
            )
        )

    if p_value is not None:
        claims.append(
            validator.new_claim(
                f"实验主指标提升 {lift_rel * 100:+.1f}%，p={float(p_value):.4f}",
                evidence_ids=[experiment_ev.evidence_id],
                metric="ab_lift",
            )
        )

    def _pick_evidence(text: str) -> str:
        if "漏斗" in text:
            return funnel_ev.evidence_id
        if "高价值用户" in text or "分层" in text or "复购" in text:
            return user_ev.evidence_id
        if "商家" in text:
            return shop_ev.evidence_id
        if "实验" in text or "护栏" in text:
            return experiment_ev.evidence_id
        if "维度" in text or "复盘" in text:
            return driver_detail_ev.evidence_id
        return driver_ev.evidence_id

    for rec in recommendations:
        text = f"{rec.get('action', '')}。依据：{rec.get('evidence', '')}"
        claims.append(
            validator.new_claim(
                text,
                evidence_ids=[_pick_evidence(text)],
            )
        )

    result = validator.verify_claims(claims)
    result["evidence"] = store.to_dict()
    return result


def _evidence_markdown(validation: dict[str, Any]) -> str:
    lines = [
        "",
        "## 证据校验",
        "",
        f"- 结论 {validation.get('total', 0)} 条，已验证 {validation.get('verified', 0)} 条，"
        f"待复核 {validation.get('unverified', 0)} 条。",
    ]
    for claim in validation.get("claims", []):
        mark = "✅" if claim.get("verified") else "⚠️"
        ids = "、".join(claim.get("evidence_ids") or []) or "无"
        lines.append(f"- {mark} {claim.get('claim')}（证据：{ids}）")
        for reason in claim.get("reasons") or []:
            lines.append(f"  - 原因：{reason}")
    lines.append("")
    lines.append("> 证据校验检查的是结论与查询结果的一致性，不保证结论在业务上一定正确。")
    return "\n".join(lines)


def _title(report_type: str, period: dict[str, Any], metric_label: str) -> str:
    if report_type == "experiment":
        return "实验复盘：结算页改版实验"
    if report_type == "adhoc":
        return f"专题分析：{metric_label} 异动归因（{period['start']} ~ {period['end']}）"
    return f"经营周报（{period['start']} ~ {period['end']}）"


def _summary(
    report_type: str,
    overview: dict[str, Any],
    anomaly: dict[str, Any],
    funnel: dict[str, Any],
    experiment: dict[str, Any],
) -> str:
    parts = [overview["insight"]]
    parts.append(anomaly["evidence"])
    parts.append(f"转化漏斗的主要损耗在「{funnel['bottleneck']['label']}」环节。")
    if report_type == "experiment":
        parts = [
            f"实验主指标{experiment['metric']}提升 {experiment['lift']['relative'] * 100:+.1f}%，"
            f"p={experiment['statistical_test']['p_value']:.4f}。",
            experiment["decision"]["summary"],
        ]
    elif report_type == "weekly":
        parts.append(f"实验结论：{experiment['decision']['label']}。")
    return "".join(parts)


def _recommendations(
    anomaly: dict[str, Any],
    funnel: dict[str, Any],
    users: dict[str, Any],
    shops: dict[str, Any],
    experiment: dict[str, Any],
) -> list[dict[str, str]]:
    """规则化行动建议：每条都绑定一个已计算的证据。"""
    recs: list[dict[str, str]] = []

    if anomaly["top_drivers"]:
        driver = anomaly["top_drivers"][0]
        if driver["change"] < 0:
            where = f"{driver.get('city', '')}×{driver.get('category', '')}"
            recs.append(
                {
                    "priority": "P0",
                    "action": f"针对 {where} 做专项复盘，确认下滑来自流量、供给还是价格因素。",
                    "evidence": f"该维度贡献变化 ¥{driver['change']:,.0f}，是本期最大拖累项。",
                }
            )
        else:
            where = f"{driver.get('city', '')}×{driver.get('category', '')}"
            recs.append(
                {
                    "priority": "P1",
                    "action": f"复盘 {where} 的增长动作，判断是否可复制到其他城市/品类。",
                    "evidence": f"该维度贡献变化 +¥{driver['change']:,.0f}，是本期最大增长来源。",
                }
            )

    recs.append(
        {
            "priority": "P1",
            "action": f"优先优化「{funnel['bottleneck']['label']}」环节的转化体验，并做单变量实验验证。",
            "evidence": (
                f"{funnel['bottleneck']['label']}环节转化率 "
                f"{funnel['bottleneck']['rate_from_prev'] * 100:.1f}%，是漏斗最大损耗点。"
            ),
        }
    )

    top_tier = users["segments"][0]
    if top_tier["gmv_share"] >= 0.5:
        recs.append(
            {
                "priority": "P1",
                "action": "建立高价值用户分层运营机制，避免只做粗放拉新。",
                "evidence": (
                    f"{top_tier['tier']}用户（{top_tier['user_count']} 人）贡献 "
                    f"{top_tier['gmv_share'] * 100:.1f}% 的 GMV。"
                ),
            }
        )

    pareto = shops["pareto"]["top_20pct_shop_share"]
    if pareto >= 0.5:
        recs.append(
            {
                "priority": "P2",
                "action": "关注头部商家集中度带来的供给风险，补充中腰部商家扶持策略。",
                "evidence": f"前 20% 商家贡献 {pareto * 100:.1f}% 的 GMV。",
            }
        )

    if experiment["decision"]["status"] == "ship":
        recs.append(
            {
                "priority": "P0",
                "action": "按灰度节奏放量实验方案，并持续监控护栏指标。",
                "evidence": (
                    f"主指标提升 {experiment['lift']['relative'] * 100:+.1f}%，"
                    f"p={experiment['statistical_test']['p_value']:.4f}，护栏通过。"
                ),
            }
        )
    elif experiment["decision"]["status"] in ("hold", "canary", "stop"):
        recs.append(
            {
                "priority": "P1",
                "action": experiment["decision"]["next_steps"][0] + "。",
                "evidence": experiment["decision"]["summary"],
            }
        )

    recs.append(
        {
            "priority": "P2",
            "action": "在真实业务数据上重算复购与留存口径，避免被演示数据的高复购率误导。",
            "evidence": "当前 user_orders 为合成演示数据，每位用户固定 10 单。",
        }
    )
    order = {"P0": 0, "P1": 1, "P2": 2}
    recs.sort(key=lambda r: order.get(r["priority"], 9))
    return recs


def _build_sections(
    report_type: str,
    summary: str,
    overview: dict[str, Any],
    anomaly: dict[str, Any],
    funnel: dict[str, Any],
    retention: dict[str, Any],
    users: dict[str, Any],
    shops: dict[str, Any],
    experiment: dict[str, Any],
    recommendations: list[dict[str, str]],
) -> list[dict[str, Any]]:
    sections: list[dict[str, Any]] = [
        {"id": "summary", "title": "核心结论", "kind": "text", "body": summary},
        {
            "id": "kpis",
            "title": "核心指标",
            "kind": "kpis",
            "data": {
                "items": overview["kpis"],
                "current_period": overview["current_period"],
                "baseline_period": overview["baseline_period"],
                "trend": overview["trend"],
            },
        },
        {
            "id": "anomaly",
            "title": "异动归因",
            "kind": "anomaly",
            "data": {
                "metric_label": anomaly["metric_label"],
                "change": anomaly["change"],
                "current_period": anomaly["current_period"],
                "baseline_period": anomaly["baseline_period"],
                "top_drivers": anomaly["top_drivers"],
                "city_contributions": anomaly["city_contributions"],
                "category_contributions": anomaly["category_contributions"],
                "cross_contributions": anomaly["cross_contributions"],
                "evidence": anomaly["evidence"],
            },
        },
        {
            "id": "funnel",
            "title": "转化漏斗",
            "kind": "funnel",
            "data": funnel,
        },
        {
            "id": "retention",
            "title": "用户复购与留存",
            "kind": "retention",
            "data": retention,
        },
        {
            "id": "segments",
            "title": "用户与商家分层",
            "kind": "segments",
            "data": {"user": users, "shop": shops},
        },
        {
            "id": "experiment",
            "title": "实验评估",
            "kind": "experiment",
            "data": experiment,
        },
        {
            "id": "recommendations",
            "title": "行动建议",
            "kind": "recommendations",
            "data": {"items": recommendations},
        },
        {
            "id": "caveats",
            "title": "数据说明与边界",
            "kind": "text",
            "body": (
                "本报告基于本地生活平台的合成演示数据生成，用于展示产品功能与评测方法；"
                "所有数值、提升幅度和结论均不代表真实企业业务表现。"
                "SQL 执行层只允许只读 SELECT，分析结论由规则化计算产生，可追溯到具体指标与查询。"
            ),
        },
    ]
    if report_type == "experiment":
        keep = {"summary", "kpis", "experiment", "recommendations", "caveats"}
        sections = [s for s in sections if s["id"] in keep]
    elif report_type == "adhoc":
        keep = {"summary", "kpis", "anomaly", "funnel", "recommendations", "caveats"}
        sections = [s for s in sections if s["id"] in keep]
    return sections


def _to_markdown(
    title: str,
    report_type: str,
    period: dict[str, Any],
    metric_label: str,
    summary: str,
    sections: list[dict[str, Any]],
    meta: dict[str, Any] | None = None,
) -> str:
    meta = meta or {}
    lines: list[str] = [
        f"# {title}",
        "",
        f"> 报告类型：{REPORT_TYPES[report_type]} ｜ 数据周期：{period['start']} ~ {period['end']} ｜ "
        f"主指标：{metric_label} ｜ 数据源：{meta.get('data_source', '合成演示数据')}",
        f"> 报告编号：{meta.get('report_no', '—')} ｜ 分析任务：{meta.get('task_id', '—')} ｜ "
        f"生成时间：{meta.get('generated_at', '—')}",
        f"> 数据更新时间：{meta.get('data_updated_at') or '—'} ｜ 口径版本：{meta.get('metric_version', 'V1.0')}",
        "> 本报告由规则化分析生成，结论可追溯到指标计算与 SQL 查询；不代表真实业务提升。",
        "",
    ]
    for i, section in enumerate(sections, start=1):
        lines.append(f"## {i}. {section['title']}")
        lines.append("")
        sid = section["id"]
        data = section.get("data", {})
        if sid == "summary":
            lines.append(section["body"])
        elif sid == "kpis":
            lines.append("| 指标 | 当前周期 | 对比期 | 变化 |")
            lines.append("|---|---:|---:|---:|")
            for k in data["items"]:
                lines.append(
                    f"| {k['label']} | {_fmt_value(k['value'], k['format'])} | "
                    f"{_fmt_value(k['baseline'], k['format'])} | {_fmt_delta(k)} |"
                )
        elif sid == "anomaly":
            lines.append(section["data"]["evidence"])
            lines.append("")
            lines.append("| 城市 | 品类 | 对比期 | 当前 | 变化 | 贡献占比 |")
            lines.append("|---|---|---:|---:|---:|---:|")
            for d in data["top_drivers"]:
                lines.append(
                    f"| {d.get('city', '')} | {d.get('category', '')} | "
                    f"¥{d['baseline']:,.0f} | ¥{d['current']:,.0f} | "
                    f"{'+' if d['change'] >= 0 else '-'}¥{abs(d['change']):,.0f} | "
                    f"{d['contribution_ratio'] * 100:.1f}% |"
                )
        elif sid == "funnel":
            lines.append("| 环节 | 数量 | 环节转化率 | 相对曝光 |")
            lines.append("|---|---:|---:|---:|")
            for s in data["stages"]:
                lines.append(
                    f"| {s['label']} | {s['value']:,} | {s['rate_from_prev'] * 100:.1f}% | "
                    f"{s['rate_from_top'] * 100:.1f}% |"
                )
            lines.append("")
            lines.append(f"主要损耗点：{data['bottleneck']['hint']}")
        elif sid == "retention":
            lines.append(
                f"- 复购率：{data['repurchase_rate'] * 100:.1f}%"
                f"（{data['repeat_users']}/{data['total_users']}）"
            )
            lines.append(f"- D1 回访率：{(data.get('d1_retention') or 0) * 100:.1f}%")
            lines.append(f"- 人均订单数：{data['avg_orders_per_user']:.1f} 单")
            lines.append(f"- 人均 GMV：¥{data['avg_gmv_per_user']:,.0f}")
            lines.append("")
            lines.append(f"> 口径提醒：{data['caveats']}")
        elif sid == "segments":
            lines.append("**用户分层**")
            lines.append("")
            lines.append("| 分层 | 用户数 | GMV | GMV 占比 | 人均 GMV |")
            lines.append("|---|---:|---:|---:|---:|")
            for s in data["user"]["segments"]:
                lines.append(
                    f"| {s['tier']} | {s['user_count']} | ¥{s['gmv']:,.0f} | "
                    f"{s['gmv_share'] * 100:.1f}% | ¥{s['avg_gmv_per_user']:,.0f} |"
                )
            lines.append("")
            lines.append(
                f"**商家集中度**：前 20% 商家贡献 "
                f"{data['shop']['pareto']['top_20pct_shop_share'] * 100:.1f}% 的 GMV。"
            )
        elif sid == "experiment":
            exp = data
            lines.append(
                f"- 实验：{exp['experiment']['name']}（{exp['experiment']['design']}）"
            )
            lines.append(
                f"- 主指标：{exp['metric']}，对照组 ¥{exp['control']['avg_gmv']:,.0f} → "
                f"实验组 ¥{exp['treatment']['avg_gmv']:,.0f}，"
                f"变化 {exp['lift']['relative'] * 100:+.1f}%"
            )
            lines.append(
                f"- 显著性：p={exp['statistical_test']['p_value']:.4f}，"
                f"95% CI [{exp['confidence_interval']['low_relative'] * 100:+.1f}%, "
                f"{exp['confidence_interval']['high_relative'] * 100:+.1f}%]"
            )
            for g in exp["guardrails"]:
                lines.append(
                    f"- 护栏 {g['label']}：{g['status']}（{g['relative'] * 100:+.1f}%）"
                )
            lines.append(f"- 决策建议：**{exp['decision']['label']}** — {exp['decision']['summary']}")
        elif sid == "recommendations":
            for i, rec in enumerate(data["items"], start=1):
                lines.append(
                    f"{i}. **[{rec['priority']}]** {rec['action']}  "
                    f"<br>依据：{rec['evidence']}"
                )
        else:
            lines.append(section.get("body", ""))
        lines.append("")

    lines.append("---")
    lines.append("*DataInsight Studio · 报告由规则化分析生成，所有结论可复核。*")
    return "\n".join(lines)


def _fmt_value(value: float, fmt: str) -> str:
    if fmt == "currency":
        return f"¥{value:,.0f}"
    if fmt == "percent":
        return f"{value * 100:.1f}%"
    return f"{value:,.0f}"


def _fmt_delta(kpi: dict[str, Any]) -> str:
    if kpi["format"] == "percent":
        pp = kpi["delta"] * 100
        return "0.0pp" if abs(pp) < 0.05 else f"{pp:+.1f}pp"
    if abs(kpi["delta"]) < 0.5:
        return "0"
    sign = "+" if kpi["delta"] >= 0 else "-"
    if kpi["format"] == "currency":
        return f"{sign}¥{abs(kpi['delta']):,.0f}"
    return f"{kpi['delta']:+,.0f}"


def record_report(report: dict[str, Any]) -> int:
    conn = get_connection()
    try:
        _ensure_table(conn)
        period = report.get("period", {})
        cur = conn.execute(
            f"""
            INSERT INTO {_TABLE}
                (task_id, title, report_type, period_start, period_end, summary,
                 markdown, sections_json, meta_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                report.get("task_id") or report.get("meta", {}).get("task_id"),
                report["title"],
                report["report_type"],
                period.get("start"),
                period.get("end"),
                report.get("summary"),
                report["markdown"],
                json.dumps(report.get("sections", []), ensure_ascii=False),
                json.dumps(report.get("meta", {}), ensure_ascii=False),
                datetime.now().isoformat(timespec="seconds"),
            ),
        )
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()


def list_reports(limit: int = 20) -> list[dict[str, Any]]:
    conn = get_connection()
    try:
        _ensure_table(conn)
        rows = conn.execute(
            f"SELECT id, task_id, title, report_type, period_start, period_end, summary, created_at "
            f"FROM {_TABLE} ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def get_report(report_id: int) -> dict[str, Any] | None:
    conn = get_connection()
    try:
        _ensure_table(conn)
        row = conn.execute(f"SELECT * FROM {_TABLE} WHERE id = ?", (report_id,)).fetchone()
        if not row:
            return None
        item = dict(row)
        item["sections"] = json.loads(item.pop("sections_json"))
        item["meta"] = json.loads(item.pop("meta_json") or "{}")
        return item
    finally:
        conn.close()


def delete_report(report_id: int) -> bool:
    conn = get_connection()
    try:
        _ensure_table(conn)
        cur = conn.execute(f"DELETE FROM {_TABLE} WHERE id = ?", (report_id,))
        conn.commit()
        return cur.rowcount > 0
    finally:
        conn.close()


def clear_reports() -> int:
    conn = get_connection()
    try:
        _ensure_table(conn)
        n = conn.execute(f"SELECT COUNT(*) FROM {_TABLE}").fetchone()[0]
        conn.execute(f"DELETE FROM {_TABLE}")
        conn.commit()
        return int(n)
    finally:
        conn.close()
```


### `backend/analysis/tasks.py`

- 行数：216 ｜ 大小：6554 bytes ｜ 语言：python

```python
from __future__ import annotations

import json
import secrets
from datetime import datetime
from typing import Any

from backend.database.connection import get_connection

"""统一分析任务实体。

一次用户发起的查询 / 异动诊断 / 漏斗 / 留存 / 分层 / A/B 实验 / 报告生成，
都会先创建一条 analysis_tasks 记录，再把同一个 task_id 写入 analysis_history
与 reports。这样「任务」不再只是报告里的一个时间戳字符串，而是可以跨模块
追溯的真实记录：

    analysis_tasks (1) ── (0..1) analysis_history
                     └── (0..1) reports

任务号格式：AN-YYYYMMDD-HHMMSS-XXXX（XXXX 为随机段，避免同一秒冲突）。
"""

_TABLE = "analysis_tasks"
TASK_ID_PREFIX = "AN-"


def new_task_id() -> str:
    now = datetime.now()
    return f"{TASK_ID_PREFIX}{now:%Y%m%d-%H%M%S}-{secrets.token_hex(2).upper()}"


def _ensure_table(conn) -> None:
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {_TABLE} (
            task_id        TEXT PRIMARY KEY,
            parent_task_id TEXT,
            kind           TEXT NOT NULL,
            module         TEXT NOT NULL,
            mode           TEXT,
            question       TEXT,
            metric         TEXT,
            params_json    TEXT,
            status         TEXT NOT NULL DEFAULT 'running',
            error          TEXT,
            result_json    TEXT,
            history_id     INTEGER,
            report_id      INTEGER,
            trace_id       TEXT,
            created_at     TEXT NOT NULL,
            finished_at    TEXT,
            duration_ms    REAL
        )
        """
    )
    # 兼容已存在的开发库：补 trace_id，把任务与执行链路关联起来。
    columns = {row["name"] for row in conn.execute(f"PRAGMA table_info({_TABLE})")}
    if "trace_id" not in columns:
        conn.execute(f"ALTER TABLE {_TABLE} ADD COLUMN trace_id TEXT")
    conn.execute(
        f"CREATE INDEX IF NOT EXISTS idx_{_TABLE}_created "
        f"ON {_TABLE}(created_at DESC)"
    )
    conn.execute(
        f"CREATE INDEX IF NOT EXISTS idx_{_TABLE}_kind "
        f"ON {_TABLE}(kind, created_at DESC)"
    )


def start_task(
    kind: str,
    module: str,
    *,
    mode: str | None = None,
    question: str | None = None,
    metric: str | None = None,
    params: dict[str, Any] | None = None,
    parent_task_id: str | None = None,
) -> str:
    """创建一个 running 状态的任务，返回 task_id。"""
    task_id = new_task_id()
    conn = get_connection()
    try:
        _ensure_table(conn)
        conn.execute(
            f"""
            INSERT INTO {_TABLE}
                (task_id, parent_task_id, kind, module, mode, question, metric,
                 params_json, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'running', ?)
            """,
            (
                task_id,
                parent_task_id,
                kind,
                module,
                mode,
                question,
                metric,
                json.dumps(params, ensure_ascii=False) if params else None,
                datetime.now().isoformat(timespec="seconds"),
            ),
        )
        conn.commit()
        return task_id
    finally:
        conn.close()


def finish_task(
    task_id: str,
    status: str = "success",
    *,
    result: dict[str, Any] | None = None,
    error: str | None = None,
    duration_ms: float | None = None,
) -> None:
    """把任务置为最终状态；重复调用以最后一次为准。"""
    conn = get_connection()
    try:
        _ensure_table(conn)
        conn.execute(
            f"""
            UPDATE {_TABLE}
               SET status = ?, result_json = ?, error = ?, duration_ms = ?, finished_at = ?
             WHERE task_id = ?
            """,
            (
                status,
                json.dumps(result, ensure_ascii=False) if result is not None else None,
                error,
                duration_ms,
                datetime.now().isoformat(timespec="seconds"),
                task_id,
            ),
        )
        conn.commit()
    finally:
        conn.close()


def attach_history(task_id: str, history_id: int) -> None:
    _attach(task_id, "history_id", history_id)


def attach_report(task_id: str, report_id: int) -> None:
    _attach(task_id, "report_id", report_id)


def attach_trace(task_id: str, trace_id: str) -> None:
    """把统一任务号与执行 Trace 关联；Trace 是过程，任务号是业务实体。"""
    _attach(task_id, "trace_id", trace_id)


def _attach(task_id: str, column: str, value: Any) -> None:
    if column not in {"history_id", "report_id", "trace_id"}:
        raise ValueError(f"不支持的关联字段：{column}")
    conn = get_connection()
    try:
        _ensure_table(conn)
        conn.execute(
            f"UPDATE {_TABLE} SET {column} = ? WHERE task_id = ?", (value, task_id)
        )
        conn.commit()
    finally:
        conn.close()


def _row_to_dict(row) -> dict[str, Any]:
    item = dict(row)
    item["params"] = json.loads(item.pop("params_json")) if item.get("params_json") else None
    item["result"] = json.loads(item.pop("result_json")) if item.get("result_json") else None
    return item


def get_task(task_id: str) -> dict[str, Any] | None:
    conn = get_connection()
    try:
        _ensure_table(conn)
        row = conn.execute(
            f"SELECT * FROM {_TABLE} WHERE task_id = ?", (task_id,)
        ).fetchone()
        return _row_to_dict(row) if row else None
    finally:
        conn.close()


def list_tasks(limit: int = 50, kind: str | None = None) -> list[dict[str, Any]]:
    conn = get_connection()
    try:
        _ensure_table(conn)
        if kind:
            rows = conn.execute(
                f"SELECT * FROM {_TABLE} WHERE kind = ? ORDER BY created_at DESC, rowid DESC LIMIT ?",
                (kind, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                f"SELECT * FROM {_TABLE} ORDER BY created_at DESC, rowid DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [_row_to_dict(r) for r in rows]
    finally:
        conn.close()


def clear_tasks() -> int:
    conn = get_connection()
    try:
        _ensure_table(conn)
        n = conn.execute(f"SELECT COUNT(*) FROM {_TABLE}").fetchone()[0]
        conn.execute(f"DELETE FROM {_TABLE}")
        conn.commit()
        return int(n)
    finally:
        conn.close()
```


### `backend/analysis/telemetry.py`

- 行数：275 ｜ 大小：9933 bytes ｜ 语言：python

```python
from __future__ import annotations

import json
from datetime import datetime, timedelta
from typing import Any

from backend.database.connection import get_connection

"""产品埋点与反馈：让「产品效果评估」不是一句口号。

记录两类数据：
- product_events：页面访问、任务开始/完成/失败、报告生成等行为事件
- product_feedback：用户对回答/分析/报告的评分与文字反馈

基于这些数据计算任务完成率、平均任务耗时、功能使用分布、报告成功率、
CSAT 等产品指标。演示环境数据量小，指标只用于验证口径与埋点链路，
不代表真实用户表现——这一点会同时写在 API 返回和前端看板里。
"""

_EVENTS = "product_events"
_FEEDBACK = "product_feedback"


def _ensure_tables(conn) -> None:
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {_EVENTS} (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id  TEXT,
            event       TEXT NOT NULL,
            module      TEXT,
            page        TEXT,
            status      TEXT,
            duration_ms REAL,
            meta_json   TEXT,
            created_at  TEXT NOT NULL
        )
        """
    )
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {_FEEDBACK} (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id  TEXT,
            target_type TEXT NOT NULL,
            target_id   TEXT,
            rating      INTEGER,
            helpful     INTEGER,
            comment     TEXT,
            created_at  TEXT NOT NULL
        )
        """
    )


def record_event(entry: dict[str, Any]) -> int:
    """写入一条产品事件。event 必填；duration_ms 会被限制为非负。"""
    event = (entry.get("event") or "").strip()
    if not event:
        raise ValueError("event 不能为空")
    duration = entry.get("duration_ms")
    if duration is not None:
        duration = max(0.0, float(duration))
    conn = get_connection()
    try:
        _ensure_tables(conn)
        cur = conn.execute(
            f"""
            INSERT INTO {_EVENTS}
                (session_id, event, module, page, status, duration_ms, meta_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                entry.get("session_id"),
                event,
                entry.get("module"),
                entry.get("page"),
                entry.get("status"),
                duration,
                json.dumps(entry.get("meta") or {}, ensure_ascii=False),
                datetime.now().isoformat(timespec="seconds"),
            ),
        )
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()


def record_feedback(entry: dict[str, Any]) -> int:
    """写入一条反馈。rating 为 1-5，helpful 为 0/1。"""
    target_type = (entry.get("target_type") or "answer").strip()
    rating = entry.get("rating")
    if rating is not None:
        rating = int(rating)
        if not 1 <= rating <= 5:
            raise ValueError("rating 必须在 1-5 之间")
    helpful = entry.get("helpful")
    if helpful is not None:
        helpful = 1 if bool(helpful) else 0
    if rating is None and helpful is None and not entry.get("comment"):
        raise ValueError("反馈至少需要 rating、helpful 或 comment 之一")
    conn = get_connection()
    try:
        _ensure_tables(conn)
        cur = conn.execute(
            f"""
            INSERT INTO {_FEEDBACK}
                (session_id, target_type, target_id, rating, helpful, comment, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                entry.get("session_id"),
                target_type,
                entry.get("target_id"),
                rating,
                helpful,
                entry.get("comment"),
                datetime.now().isoformat(timespec="seconds"),
            ),
        )
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()


def list_feedback(limit: int = 20) -> list[dict[str, Any]]:
    conn = get_connection()
    try:
        _ensure_tables(conn)
        rows = conn.execute(
            f"SELECT * FROM {_FEEDBACK} ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def product_metrics(days: int = 30) -> dict[str, Any]:
    """聚合产品指标：完成率、耗时、功能使用、报告成功率、满意度。"""
    days = max(1, min(365, int(days)))
    since = (datetime.now() - timedelta(days=days)).isoformat(timespec="seconds")
    conn = get_connection()
    try:
        _ensure_tables(conn)
        events = [
            dict(r)
            for r in conn.execute(
                f"SELECT * FROM {_EVENTS} WHERE created_at >= ? ORDER BY id", (since,)
            ).fetchall()
        ]
        feedback = [
            dict(r)
            for r in conn.execute(
                f"SELECT * FROM {_FEEDBACK} WHERE created_at >= ? ORDER BY id", (since,)
            ).fetchall()
        ]
    finally:
        conn.close()

    def count(event: str) -> int:
        return sum(1 for e in events if e["event"] == event)

    started = count("task_started")
    completed = count("task_completed")
    failed = count("task_failed")
    finished = completed + failed
    # 分母取「发起数」与「有结束状态的任务数」的较大值：
    # 埋点可能漏掉 task_started（例如旧版本页面或手工测试），
    # 若只用 started 作分母，完成率会超过 100%，反而不可信。
    denominator = max(started, finished, completed)
    completion_rate = min(1.0, completed / denominator) if denominator else 0.0
    durations = [
        float(e["duration_ms"])
        for e in events
        if e["event"] == "task_completed" and e.get("duration_ms") is not None
    ]
    avg_duration_ms = sum(durations) / len(durations) if durations else 0.0

    # 功能使用：按模块统计完成的任务数
    module_counts: dict[str, int] = {}
    for e in events:
        if e["event"] == "task_completed":
            module = e.get("module") or "unknown"
            module_counts[module] = module_counts.get(module, 0) + 1
    feature_usage = [
        {"module": k, "tasks": v}
        for k, v in sorted(module_counts.items(), key=lambda kv: kv[1], reverse=True)
    ]

    # SQL 执行成功率：只统计确实生成了 SQL / 返回了错误的请求
    sql_events = [e for e in events if e["event"] == "sql_executed"]
    sql_success = sum(1 for e in sql_events if e.get("status") == "success")
    sql_attempts = len(sql_events)
    sql_success_rate = sql_success / sql_attempts if sql_attempts else 0.0

    # 报告生成成功率
    report_events = [e for e in events if e["event"] == "report_generated"]
    report_success = sum(1 for e in report_events if e.get("status") == "success")
    report_attempts = len(report_events)
    report_success_rate = report_success / report_attempts if report_attempts else 0.0

    # 满意度
    ratings = [f["rating"] for f in feedback if f.get("rating") is not None]
    helpful_flags = [f["helpful"] for f in feedback if f.get("helpful") is not None]
    csat = sum(ratings) / len(ratings) if ratings else 0.0
    helpful_rate = (
        sum(1 for h in helpful_flags if h == 1) / len(helpful_flags)
        if helpful_flags
        else 0.0
    )

    # 每日任务量
    daily: dict[str, dict[str, int]] = {}
    for e in events:
        if e["event"] not in ("task_started", "task_completed", "task_failed"):
            continue
        day = (e.get("created_at") or "")[:10]
        row = daily.setdefault(day, {"started": 0, "completed": 0, "failed": 0})
        row[e["event"].replace("task_", "")] += 1
    daily_tasks = [
        {"date": d, **v} for d, v in sorted(daily.items())
    ]

    by_target: dict[str, list[dict[str, Any]]] = {}
    for f in feedback:
        by_target.setdefault(f["target_type"], []).append(f)
    feedback_by_target = [
        {
            "target_type": k,
            "count": len(v),
            "avg_rating": round(
                sum(x["rating"] for x in v if x.get("rating") is not None)
                / max(1, sum(1 for x in v if x.get("rating") is not None)),
                2,
            ),
        }
        for k, v in by_target.items()
    ]

    return {
        "window_days": days,
        "has_data": bool(events or feedback),
        "task_completion_rate": round(completion_rate, 4),
        "tasks": {
            "started": started,
            "completed": completed,
            "failed": failed,
            "finished": finished,
            "denominator": denominator,
        },
        "avg_task_duration_ms": round(avg_duration_ms, 1),
        "sql_execution_success_rate": round(sql_success_rate, 4),
        "sql_executions": {
            "attempts": sql_attempts,
            "success": sql_success,
            "failed": sql_attempts - sql_success,
        },
        "feature_usage": feature_usage,
        "report_success_rate": round(report_success_rate, 4),
        "report_attempts": report_attempts,
        "report_success": report_success,
        "feedback_count": len(feedback),
        "csat": round(csat, 2),
        "helpful_rate": round(helpful_rate, 4),
        "feedback_by_target": feedback_by_target,
        "daily_tasks": daily_tasks,
        "recent_feedback": feedback[-10:][::-1],
        "notes": [
            "演示环境事件量小，指标仅用于验证埋点链路与口径，不代表真实用户表现。",
            "任务完成率按 task_completed / task_started 计算；无 started 事件时退回 completed / (completed + failed)。",
            "CSAT 为 1-5 分均值；主动反馈存在选择偏差，需结合可用性测试解读。",
        ],
    }
```


### `backend/experiments/__init__.py`

- 行数：88 ｜ 大小：2226 bytes ｜ 语言：python

```python
"""A/B 实验模块：实验生命周期。

    experiment_config.py  实验配置（目标/组别/指标/周期）
    randomization.py      随机分流（用户级、稳定）
    sample_size.py        样本量估算
    srm_check.py          分流比例检查
    metric_analysis.py    指标分析（差异/p 值/置信区间/多重比较）
    guardrail.py          护栏指标
    experiment_report.py  实验报告与决策

分析顺序固定：配置校验 → SRM → 样本量 → 指标 → 护栏 → 决策 → 局限声明。
"""

from backend.experiments.experiment_config import (
    ExperimentConfig,
    Variant,
    config_from_row,
    list_configs,
    load_config,
    save_config,
)
from backend.experiments.experiment_report import (
    ANALYSIS_LIMITATIONS,
    build_report,
)
from backend.experiments.guardrail import (
    DEFAULT_RULES,
    GuardrailRule,
    evaluate_guardrail,
    evaluate_guardrails,
    guardrail_verdict,
)
from backend.experiments.metric_analysis import (
    MetricComparison,
    adjust_p_values,
    benjamini_hochberg,
    bonferroni,
    compare_means,
    compare_rates,
    variant_metric_summary,
)
from backend.experiments.randomization import (
    assign_many,
    assign_variant,
    bucket_of,
    traffic_bucket,
)
from backend.experiments.sample_size import (
    achievable_mde,
    estimate_duration,
    power_for_rate,
    required_sample_size_continuous,
    required_sample_size_rate,
)
from backend.experiments.srm_check import check_srm

__all__ = [
    "ANALYSIS_LIMITATIONS",
    "DEFAULT_RULES",
    "ExperimentConfig",
    "GuardrailRule",
    "MetricComparison",
    "Variant",
    "achievable_mde",
    "adjust_p_values",
    "assign_many",
    "assign_variant",
    "benjamini_hochberg",
    "bonferroni",
    "bucket_of",
    "build_report",
    "check_srm",
    "compare_means",
    "compare_rates",
    "config_from_row",
    "estimate_duration",
    "evaluate_guardrail",
    "evaluate_guardrails",
    "guardrail_verdict",
    "list_configs",
    "load_config",
    "power_for_rate",
    "required_sample_size_continuous",
    "required_sample_size_rate",
    "save_config",
    "traffic_bucket",
    "variant_metric_summary",
]
```


### `backend/experiments/experiment_config.py`

- 行数：245 ｜ 大小：9061 bytes ｜ 语言：python

```python
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field
from typing import Any

from backend.database.connection import get_connection

"""实验配置：目标、组别、指标、周期。

一份实验配置是「这个实验到底在比什么」的书面约定，必须先于数据存在。
配置里的每一项都会直接影响结论可信度，因此都显式登记而不是靠默认值：

- ``primary_metric``  主指标：只有一个。多个主指标意味着事后挑一个好看的报，
  属于 p-hacking，必须在开跑前定死。
- ``guardrail_metrics`` 护栏指标：主指标涨了但护栏指标恶化（比如客单价塌了），
  不能全量。
- ``alpha`` / ``power`` / ``mde``  统计口径：显著性水平、统计功效、最小可检测效应。
- ``variants``  分组与流量比例。
- ``unit``  随机化单元（用户/设备/会话），默认 user。
- ``min_runtime_days`` 最短运行天数：防止「早上跑出显著结果就停」的窥视偏差。
"""

_VALID_UNITS = ("user", "device", "session")
_VALID_STATUS = ("draft", "running", "completed", "stopped")


@dataclass(frozen=True)
class Variant:
    """一个实验组。"""

    name: str
    weight: float = 0.5
    description: str = ""

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "Variant":
        return cls(
            name=str(raw["name"]),
            weight=float(raw.get("weight", 1.0)),
            description=str(raw.get("description", "")),
        )


@dataclass(frozen=True)
class ExperimentConfig:
    """实验配置。"""

    experiment_id: str
    name: str
    hypothesis: str
    status: str = "draft"
    start_date: str = ""
    end_date: str | None = None
    traffic_ratio: float = 1.0
    primary_metric: str = ""
    guardrail_metrics: tuple[str, ...] = ()
    variants: tuple[Variant, ...] = ()
    alpha: float = 0.05
    power: float = 0.8
    mde: float | None = None
    unit: str = "user"
    min_runtime_days: int = 7
    owner: str = "增长实验组"
    salt: str = ""
    notes: str = ""

    # ---- 校验 ----

    def validate(self) -> list[str]:
        """返回配置问题列表，空列表表示配置合法。"""
        problems: list[str] = []
        if not self.experiment_id:
            problems.append("缺少 experiment_id")
        if not self.hypothesis:
            problems.append("缺少假设：实验要验证的因果命题必须写清楚")
        if self.status not in _VALID_STATUS:
            problems.append(f"status 只能是 {'/'.join(_VALID_STATUS)}")
        if self.unit not in _VALID_UNITS:
            problems.append(f"unit 只能是 {'/'.join(_VALID_UNITS)}")
        if len(self.variants) < 2:
            problems.append("实验至少需要两个组别（含对照组）")
        names = [v.name for v in self.variants]
        if len(set(names)) != len(names):
            problems.append("组别名称不能重复")
        if self.variants and sum(v.weight for v in self.variants) <= 0:
            problems.append("组别权重之和必须大于 0")
        if not 0 < self.alpha < 1:
            problems.append("alpha 必须在 (0,1) 之间")
        if not 0 < self.power < 1:
            problems.append("power 必须在 (0,1) 之间")
        if self.mde is not None and self.mde <= 0:
            problems.append("MDE 必须为正数")
        if not self.primary_metric:
            problems.append("缺少主指标")
        if self.primary_metric in self.guardrail_metrics:
            problems.append("主指标不能同时是护栏指标")
        if self.start_date and self.end_date and self.start_date > self.end_date:
            problems.append("开始日期不能晚于结束日期")
        return problems

    @property
    def is_valid(self) -> bool:
        return not self.validate()

    @property
    def variant_weights(self) -> dict[str, float]:
        return {v.name: v.weight for v in self.variants}

    @property
    def control(self) -> str:
        """对照组名：优先取名为 control / 对照 的组，否则取第一个组。"""
        for v in self.variants:
            if v.name.lower() in ("control", "对照组", "base"):
                return v.name
        return self.variants[0].name if self.variants else "control"

    @property
    def treatment(self) -> str:
        """实验组名：对照组之外的第一个组。"""
        for v in self.variants:
            if v.name != self.control:
                return v.name
        return ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "experiment_id": self.experiment_id,
            "name": self.name,
            "hypothesis": self.hypothesis,
            "status": self.status,
            "start_date": self.start_date,
            "end_date": self.end_date,
            "traffic_ratio": self.traffic_ratio,
            "primary_metric": self.primary_metric,
            "guardrail_metrics": list(self.guardrail_metrics),
            "variants": [
                {"name": v.name, "weight": v.weight, "description": v.description}
                for v in self.variants
            ],
            "alpha": self.alpha,
            "power": self.power,
            "mde": self.mde,
            "unit": self.unit,
            "min_runtime_days": self.min_runtime_days,
            "owner": self.owner,
            "salt": self.salt,
            "notes": self.notes,
        }


def config_from_row(row: dict[str, Any]) -> ExperimentConfig:
    """从 experiments 表的一行构造配置。"""
    variants_raw = json.loads(row.get("variants_json") or "[]")
    guardrails_raw = json.loads(row.get("guardrail_metrics") or "[]")
    return ExperimentConfig(
        experiment_id=row["experiment_id"],
        name=row.get("name", ""),
        hypothesis=row.get("hypothesis", ""),
        status=row.get("status", "draft"),
        start_date=row.get("start_date", ""),
        end_date=row.get("end_date"),
        traffic_ratio=float(row.get("traffic_ratio", 1.0)),
        primary_metric=row.get("primary_metric", ""),
        guardrail_metrics=tuple(guardrails_raw),
        variants=tuple(Variant.from_dict(v) for v in variants_raw),
        alpha=float(row.get("alpha", 0.05)),
        power=float(row.get("power", 0.8)),
        mde=row.get("mde"),
        unit=row.get("unit", "user"),
        min_runtime_days=int(row.get("min_runtime_days", 7)),
        owner=row.get("owner", "增长实验组"),
        salt=row.get("salt", ""),
        notes=row.get("notes", ""),
    )


def load_config(experiment_id: str, conn: sqlite3.Connection | None = None) -> ExperimentConfig | None:
    """从数据库读取实验配置；不存在返回 None。"""
    own = conn is None
    conn = conn or get_connection()
    try:
        row = conn.execute(
            "SELECT * FROM experiments WHERE experiment_id = ?", (experiment_id,)
        ).fetchone()
        return config_from_row(dict(row)) if row else None
    finally:
        if own:
            conn.close()


def list_configs(conn: sqlite3.Connection | None = None) -> list[ExperimentConfig]:
    """列出全部实验配置。"""
    own = conn is None
    conn = conn or get_connection()
    try:
        rows = conn.execute("SELECT * FROM experiments ORDER BY created_at DESC").fetchall()
        return [config_from_row(dict(r)) for r in rows]
    finally:
        if own:
            conn.close()


def save_config(config: ExperimentConfig, conn: sqlite3.Connection | None = None) -> str:
    """写入/更新实验配置，返回 experiment_id。"""
    problems = config.validate()
    if problems:
        raise ValueError("实验配置不合法：" + "；".join(problems))
    own = conn is None
    conn = conn or get_connection()
    try:
        conn.execute(
            "INSERT OR REPLACE INTO experiments (experiment_id, name, hypothesis, status, "
            "start_date, end_date, traffic_ratio, primary_metric, guardrail_metrics, alpha, power, "
            "mde, variants_json, owner, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, "
            "datetime('now'))",
            (
                config.experiment_id,
                config.name,
                config.hypothesis,
                config.status,
                config.start_date,
                config.end_date,
                config.traffic_ratio,
                config.primary_metric,
                json.dumps(list(config.guardrail_metrics), ensure_ascii=False),
                config.alpha,
                config.power,
                config.mde,
                json.dumps(
                    [
                        {"name": v.name, "weight": v.weight, "description": v.description}
                        for v in config.variants
                    ],
                    ensure_ascii=False,
                ),
                config.owner,
            ),
        )
        conn.commit()
        return config.experiment_id
    finally:
        if own:
            conn.close()
```


### `backend/experiments/metric_analysis.py`

- 行数：343 ｜ 大小：11708 bytes ｜ 语言：python

```python
from __future__ import annotations

import math
from dataclasses import dataclass
from statistics import NormalDist, mean, stdev
from typing import Any

"""组间指标分析：差异、P 值、置信区间。

统计方法选择原则——**能不用 t 检验就不用**：先看指标是不是比率型。

- 比率型（转化率、支付成功率）：用两比例 z 检验（pooled 标准误）。
- 连续型（人均 GMV、客单价）：用 Welch t 检验（不假设等方差）。
  老代码里的 z 检验只在样本大时近似成立，样本小会低估尾部，
  这里换成 Welch t 检验并给出自由度。

另外必须处理**多重比较**：一次实验看 5 个指标，p < 0.05 的概率会被放大到
约 23%，必然出现「某个指标显著」——但那是假阳性。这里提供 Bonferroni 与
Benjamini–Hochberg 两种校正方式，并在报告里显式给出校正后的 p 值。
"""

_ND = NormalDist()


@dataclass(frozen=True)
class MetricComparison:
    """两个变体之间某个指标的对比结果。"""

    metric: str
    metric_type: str
    control_value: float
    treatment_value: float
    control_n: int
    treatment_n: int
    absolute_diff: float
    relative_lift: float
    p_value: float
    confidence_level: float
    ci_low: float
    ci_high: float
    method: str
    significant: bool
    alpha: float

    def to_dict(self) -> dict[str, Any]:
        return {
            "metric": self.metric,
            "metric_type": self.metric_type,
            "control_value": round(self.control_value, 6),
            "treatment_value": round(self.treatment_value, 6),
            "control_n": self.control_n,
            "treatment_n": self.treatment_n,
            "absolute_diff": round(self.absolute_diff, 6),
            "relative_lift": round(self.relative_lift, 6),
            "p_value": round(self.p_value, 6),
            "confidence_level": self.confidence_level,
            "ci_low": round(self.ci_low, 6),
            "ci_high": round(self.ci_high, 6),
            "ci_excludes_zero": self.ci_low > 0 or self.ci_high < 0,
            "method": self.method,
            "significant": self.significant,
            "alpha": self.alpha,
        }


# --------------------------------------------------------------------------
# 比率型
# --------------------------------------------------------------------------

def compare_rates(
    control_successes: int,
    control_total: int,
    treatment_successes: int,
    treatment_total: int,
    alpha: float = 0.05,
    metric: str = "conversion_rate",
    confidence_level: float = 0.95,
) -> MetricComparison:
    """两比例 z 检验（pooled 标准误）。"""
    if control_total <= 0 or treatment_total <= 0:
        raise ValueError("两组样本量都必须大于 0")
    p1 = control_successes / control_total
    p2 = treatment_successes / treatment_total
    pooled = (control_successes + treatment_successes) / (control_total + treatment_total)
    se = math.sqrt(pooled * (1 - pooled) * (1 / control_total + 1 / treatment_total))
    diff = p2 - p1
    z = diff / se if se else 0.0
    p_value = 2 * (1 - _ND.cdf(abs(z)))
    crit = _ND.inv_cdf(1 - (1 - confidence_level) / 2)
    ci_low = diff - crit * se
    ci_high = diff + crit * se
    return MetricComparison(
        metric=metric,
        metric_type="rate",
        control_value=p1,
        treatment_value=p2,
        control_n=control_total,
        treatment_n=treatment_total,
        absolute_diff=diff,
        relative_lift=diff / p1 if p1 else 0.0,
        p_value=p_value,
        confidence_level=confidence_level,
        ci_low=ci_low,
        ci_high=ci_high,
        method="两比例 z 检验（pooled 标准误）",
        significant=p_value < alpha,
        alpha=alpha,
    )


# --------------------------------------------------------------------------
# 连续型
# --------------------------------------------------------------------------

def compare_means(
    control_values: list[float],
    treatment_values: list[float],
    alpha: float = 0.05,
    metric: str = "mean",
    confidence_level: float = 0.95,
) -> MetricComparison:
    """Welch t 检验：不假设两组方差相等。"""
    if len(control_values) < 2 or len(treatment_values) < 2:
        raise ValueError("两组样本量都必须 ≥ 2 才能做连续型检验")
    n1, n2 = len(control_values), len(treatment_values)
    m1, m2 = mean(control_values), mean(treatment_values)
    v1, v2 = stdev(control_values) ** 2, stdev(treatment_values) ** 2
    se = math.sqrt(v1 / n1 + v2 / n2)
    diff = m2 - m1
    if se == 0:
        t = 0.0
        p_value = 1.0
        df = float(n1 + n2 - 2)
        crit = _ND.inv_cdf(1 - (1 - confidence_level) / 2)
        ci_low = ci_high = diff
    else:
        t = diff / se
        df = (v1 / n1 + v2 / n2) ** 2 / (
            (v1 / n1) ** 2 / (n1 - 1) + (v2 / n2) ** 2 / (n2 - 1)
        )
        p_value = 2 * (1 - _t_cdf(abs(t), df))
        crit = _t_cdf_inv(1 - (1 - confidence_level) / 2, df)
        ci_low = diff - crit * se
        ci_high = diff + crit * se
    return MetricComparison(
        metric=metric,
        metric_type="continuous",
        control_value=m1,
        treatment_value=m2,
        control_n=n1,
        treatment_n=n2,
        absolute_diff=diff,
        relative_lift=diff / m1 if m1 else 0.0,
        p_value=p_value,
        confidence_level=confidence_level,
        ci_low=ci_low,
        ci_high=ci_high,
        method="Welch t 检验（不假设等方差）",
        significant=p_value < alpha,
        alpha=alpha,
    )


def _t_cdf(t: float, df: float) -> float:
    """t 分布 CDF（通过不完全 beta 函数计算）。"""
    x = df / (df + t * t)
    ib = _regularized_incomplete_beta(df / 2.0, 0.5, x)
    if t > 0:
        return 1.0 - 0.5 * ib
    return 0.5 * ib


def _t_cdf_inv(p: float, df: float) -> float:
    """t 分布分位数（二分搜索，精度足够）。"""
    if p <= 0.5:
        return -_t_cdf_inv(1 - p, df)
    lo, hi = 0.0, 100.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if _t_cdf(mid, df) < p:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def _regularized_incomplete_beta(a: float, b: float, x: float) -> float:
    """正则化不完全 beta 函数 I_x(a,b)。"""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    lbeta = math.lgamma(a) + math.lgamma(b) - math.lgamma(a + b)
    front = math.exp(math.log(x) * a + math.log(1 - x) * b - lbeta) / a
    if x < (a + 1) / (a + b + 2):
        return front * _beta_series(a, b, x)
    # 继续递推
    return 1.0 - math.exp(
        math.log(1 - x) * b + math.log(x) * a - lbeta
    ) / b * _beta_series(b, a, 1 - x)


def _beta_series(a: float, b: float, x: float) -> float:
    """连分式展开计算不完全 beta。"""
    tiny = 1e-30
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < tiny:
        d = tiny
    d = 1.0 / d
    h = d
    for m in range(1, 300):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < tiny:
            d = tiny
        c = 1.0 + aa / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < tiny:
            d = tiny
        c = 1.0 + aa / c
        if abs(c) < tiny:
            c = tiny
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 3e-16:
            break
    return h


# --------------------------------------------------------------------------
# 多重比较校正
# --------------------------------------------------------------------------

def bonferroni(p_values: list[float]) -> list[float]:
    """Bonferroni 校正：保守，但简单，family-wise error rate ≤ α。"""
    m = len(p_values)
    if m == 0:
        return []
    return [min(1.0, p * m) for p in p_values]


def benjamini_hochberg(p_values: list[float]) -> list[float]:
    """Benjamini–Hochberg 校正：控制 FDR，比 Bonferroni 更宽松也更常用。"""
    m = len(p_values)
    if m == 0:
        return []
    order = sorted(range(m), key=lambda i: p_values[i])
    adjusted = [0.0] * m
    prev = 1.0
    for rank in range(m - 1, -1, -1):
        idx = order[rank]
        value = min(prev, p_values[idx] * m / (rank + 1))
        adjusted[idx] = min(1.0, value)
        prev = adjusted[idx]
    return adjusted


def adjust_p_values(
    p_values: list[float], method: str = "bh"
) -> list[float]:
    """按指定方法做多重比较校正。"""
    if method == "bonferroni":
        return bonferroni(p_values)
    if method == "none":
        return list(p_values)
    return benjamini_hochberg(p_values)


# --------------------------------------------------------------------------
# 从订单事实计算变体指标
# --------------------------------------------------------------------------

def variant_metric_summary(
    orders: list[dict[str, Any]],
    metric_names: tuple[str, ...] | None = None,
) -> dict[str, dict[str, tuple[float, int]]]:
    """按变体汇总实验指标。

    只统计 **pay_status='success'** 的订单——支付成功才是成交，
    这正是「点了支付按钮 ≠ 支付成功」在指标层的落点。

    返回 {变体: {指标名: (值, 样本量)}}。
    """
    names = metric_names or ("avg_gmv", "avg_orders", "aov", "paid_order_rate")
    by_user: dict[tuple[str, str], dict[str, float]] = {}
    for order in orders:
        if order.get("pay_status") != "success":
            continue
        key = (order["variant"], order["user_id"])
        agg = by_user.setdefault(key, {"gmv": 0.0, "orders": 0.0})
        agg["gmv"] += float(order.get("total_amount", 0.0))
        agg["orders"] += 1

    grouped: dict[str, list[dict[str, float]]] = {}
    for (variant, _uid), agg in by_user.items():
        grouped.setdefault(variant, []).append(agg)

    summary: dict[str, dict[str, tuple[float, int]]] = {}
    for variant, rows in grouped.items():
        metrics: dict[str, tuple[float, int]] = {}
        n = len(rows)
        total_gmv = sum(r["gmv"] for r in rows)
        total_orders = sum(r["orders"] for r in rows)
        if "avg_gmv" in names:
            metrics["avg_gmv"] = (total_gmv / n if n else 0.0, n)
        if "avg_orders" in names:
            metrics["avg_orders"] = (total_orders / n if n else 0.0, n)
        if "aov" in names:
            metrics["aov"] = (total_gmv / total_orders if total_orders else 0.0, total_orders)
        if "paid_order_rate" in names:
            metrics["paid_order_rate"] = (1.0, n)
        summary[variant] = metrics
    return summary


def variant_user_values(
    orders: list[dict[str, Any]], variant: str, metric: str = "gmv"
) -> list[float]:
    """取出某变体下每位用户的指标值（用于连续型检验的用户级样本）。"""
    per_user: dict[str, float] = {}
    counts: dict[str, int] = {}
    for order in orders:
        if order.get("variant") != variant or order.get("pay_status") != "success":
            continue
        uid = order["user_id"]
        per_user[uid] = per_user.get(uid, 0.0) + float(order.get("total_amount", 0.0))
        counts[uid] = counts.get(uid, 0) + 1
    if metric == "gmv":
        return list(per_user.values())
    if metric == "orders":
        return [float(v) for v in counts.values()]
    if metric == "aov":
        return [per_user[u] / counts[u] for u in per_user if counts[u]]
    return list(per_user.values())
```


### `backend/experiments/randomization.py`

- 行数：120 ｜ 大小：4738 bytes ｜ 语言：python

```python
from __future__ import annotations

import hashlib
from typing import Any, Iterable

"""实验随机分流：用户级、稳定、可复现。

分流必须满足三条，缺一条实验结论就不可信：

1. **用户级**：同一个用户永远落在同一组，不能随会话变化。
2. **稳定**：分流结果只由 (experiment_id, user_id, salt) 决定，
   换机器、换进程、隔天重跑都得到同一个组——所以用哈希分桶，而不是
   「取随机数排序后切前 50%」那种依赖执行顺序的做法。
3. **无偏**：哈希输出在 [0,1) 上近似均匀，组间人数期望相等。

分桶算法（标准的 hash-bucketing）：

    h = sha256(salt | experiment_id | user_id)
    bucket = int(h[:8]) / 2**64        # 均匀落在 [0, 1)
    变体 = 第一个使累计权重 > bucket 的变体

好处是**增量扩容安全**：实验流量从 10% 提到 20% 时，已入组的用户不会换组，
新用户按同一规则落入——这正是「不干扰存量用户」的前提。

真实系统里还需要考虑「分流单元」：按用户分流适用于大多数 C 端实验；
按设备分流适合跨端，��会话分流适合通知类实验。本模块以用户为默认单元，
并在 experiment_config 里显式登记 unit，避免口径含糊。
"""

DEFAULT_SALT = "di-exp-v1"
# 哈希输入的分隔符，避免 ("ab", "c") 与 ("a", "bc") 拼出同一个键
_SEP = "\x1f"


def bucket_of(user_id: str, experiment_id: str, salt: str = DEFAULT_SALT) -> float:
    """返回用户在该实验中的分桶位置，落在 [0, 1) 上，近似均匀。"""
    key = _SEP.join((salt, experiment_id, user_id))
    digest = hashlib.sha256(key.encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big") / float(1 << 64)


def assign_variant(
    user_id: str,
    experiment_id: str,
    variants: dict[str, float] | Iterable[tuple[str, float]],
    salt: str = DEFAULT_SALT,
) -> str:
    """把用户分配到某个变体。variants 为 {变体名: 权重} 或 (名, 权重) 序列。

    权重会被归一化，所以传 50/50 或 0.5/0.5 等价；权重和不必为 1。
    """
    pairs = list(variants.items()) if isinstance(variants, dict) else list(variants)
    if not pairs:
        raise ValueError("实验至少需要一个变体")
    total = sum(weight for _, weight in pairs)
    if total <= 0:
        raise ValueError("变体权重之和必须大于 0")

    bucket = bucket_of(user_id, experiment_id, salt)
    cumulative = 0.0
    for name, weight in pairs:
        cumulative += weight / total
        if bucket < cumulative:
            return name
    # 浮点累加误差兜底：返回最后一个变体
    return pairs[-1][0]


def assign_many(
    user_ids: Iterable[str],
    experiment_id: str,
    variants: dict[str, float] | Iterable[tuple[str, float]],
    salt: str = DEFAULT_SALT,
) -> dict[str, str]:
    """批量分流，返回 {user_id: 变体}。"""
    return {uid: assign_variant(uid, experiment_id, variants, salt) for uid in user_ids}


def expected_counts(
    user_count: int, variants: dict[str, float] | Iterable[tuple[str, float]]
) -> dict[str, float]:
    """给定用户数下，各变体的期望人数（用于 SRM 检查的期望值）。"""
    pairs = list(variants.items()) if isinstance(variants, dict) else list(variants)
    total = sum(w for _, w in pairs)
    return {name: user_count * (weight / total) for name, weight in pairs}


def traffic_bucket(
    user_id: str, experiment_id: str, traffic_ratio: float, salt: str = DEFAULT_SALT
) -> bool:
    """判断用户是否进入实验流量。

    用**独立于变体分流**的哈希桶，避免「入组概率」和「组别」相关
    （否则入组用户里 treatment 占比会偏高，SRM 检查就永远通不过）。
    """
    if traffic_ratio >= 1.0:
        return True
    if traffic_ratio <= 0:
        return False
    key = _SEP.join((salt, experiment_id, "traffic", user_id))
    digest = hashlib.sha256(key.encode("utf-8")).digest()
    return (int.from_bytes(digest[:8], "big") / float(1 << 64)) < traffic_ratio


def assignment_record(
    user_id: str,
    experiment_id: str,
    variants: dict[str, float] | Iterable[tuple[str, float]],
    traffic_ratio: float = 1.0,
    salt: str = DEFAULT_SALT,
) -> dict[str, Any] | None:
    """返回一条分组记录；不在流量内则返回 None。"""
    if not traffic_bucket(user_id, experiment_id, traffic_ratio, salt):
        return None
    return {
        "experiment_id": experiment_id,
        "user_id": user_id,
        "variant": assign_variant(user_id, experiment_id, variants, salt),
        "bucket": round(bucket_of(user_id, experiment_id, salt), 10),
    }
```


### `backend/experiments/sample_size.py`

- 行数：182 ｜ 大小：5795 bytes ｜ 语言：python

```python
from __future__ import annotations

import math
from dataclasses import dataclass
from statistics import NormalDist

"""样本量估算：跑之前先算「这个实验值不值得跑」。

如果按当前流量，一个 MDE 需要 20 万样本、两个月才能攒够，那这个实验
要么改 MDE、要么改流量、要么别做——而不是等两个月后发现差异不够显著。

两种口径：

- **比率型指标**（转化率、点击率）：双样本比例检验的样本量公式。
- **连续型指标**（人均 GMV、客单价）：双样本均值检验（方差未知用 t 近似）。

关键：MDE 必须是**相对**变化（相对提升 8%），不是绝对值。绝对 MDE 与
基线强相关，同样的「绝对提升 1 个百分点」在 2% 基线上是巨大效应，
在 40% 基线上是微不足道的变化。

公式（比率型，单侧检验保守取双侧 α/2）：

    n = 2 * (z_{1-α/2} + z_{1-β})² * p̄(1-p̄) / (p₂-p₁)²

其中 p̄ = (p₁+p₂)/2，p₂ = p₁(1+MDE)。
"""

_ND = NormalDist()


def _z(p: float) -> float:
    return _ND.inv_cdf(p)


@dataclass(frozen=True)
class SampleSizeResult:
    """样本量估算结果。"""

    metric_type: str
    baseline: float
    mde_relative: float
    mde_absolute: float
    alpha: float
    power: float
    n_per_group: int
    n_total: int
    days_needed: int | None = None
    daily_traffic_per_group: float = 0.0
    note: str = ""

    def to_dict(self) -> dict:
        return {
            "metric_type": self.metric_type,
            "baseline": round(self.baseline, 6),
            "mde_relative": round(self.mde_relative, 6),
            "mde_absolute": round(self.mde_absolute, 6),
            "alpha": self.alpha,
            "power": self.power,
            "n_per_group": self.n_per_group,
            "n_total": self.n_total,
            "days_needed": self.days_needed,
            "daily_traffic_per_group": round(self.daily_traffic_per_group, 2),
            "note": self.note,
        }


def required_sample_size_rate(
    baseline_rate: float,
    mde_relative: float,
    alpha: float = 0.05,
    power: float = 0.8,
) -> SampleSizeResult:
    """比率型指标（转化率）的每组样本量。

    baseline_rate: 对照组的基线转化率，如 0.12
    mde_relative:  期望检测到的相对提升，如 0.08（8%）
    """
    if not 0 < baseline_rate < 1:
        raise ValueError("基线转化率必须在 (0,1) 之间")
    if mde_relative <= 0:
        raise ValueError("MDE 必须为正数")

    p1 = baseline_rate
    p2 = baseline_rate * (1 + mde_relative)
    p_bar = (p1 + p2) / 2
    z_alpha = _z(1 - alpha / 2)
    z_beta = _z(power)
    n = 2 * (z_alpha + z_beta) ** 2 * p_bar * (1 - p_bar) / (p2 - p1) ** 2
    n_per_group = int(math.ceil(n))
    return SampleSizeResult(
        metric_type="rate",
        baseline=baseline_rate,
        mde_relative=mde_relative,
        mde_absolute=p2 - p1,
        alpha=alpha,
        power=power,
        n_per_group=n_per_group,
        n_total=n_per_group * 2,
        note=(
            f"基线 {baseline_rate:.2%}，期望提升 {mde_relative:.1%}（绝对 "
            f"{(p2 - p1):.2%}），每组需 {n_per_group:,} 个样本。"
        ),
    )


def required_sample_size_continuous(
    baseline_mean: float,
    std_dev: float,
    mde_relative: float,
    alpha: float = 0.05,
    power: float = 0.8,
) -> SampleSizeResult:
    """连续型指标（人均 GMV）的每组样本量。"""
    if std_dev <= 0:
        raise ValueError("标准差必须为正数")
    if mde_relative <= 0:
        raise ValueError("MDE 必须为正数")

    effect = baseline_mean * mde_relative
    z_alpha = _z(1 - alpha / 2)
    z_beta = _z(power)
    n = 2 * (z_alpha + z_beta) ** 2 * std_dev**2 / effect**2
    n_per_group = int(math.ceil(n))
    return SampleSizeResult(
        metric_type="continuous",
        baseline=baseline_mean,
        mde_relative=mde_relative,
        mde_absolute=effect,
        alpha=alpha,
        power=power,
        n_per_group=n_per_group,
        n_total=n_per_group * 2,
        note=(
            f"基线 {baseline_mean:,.2f}，标准差 {std_dev:,.2f}，期望相对提升 "
            f"{mde_relative:.1%}（绝对 {effect:,.2f}），每组需 {n_per_group:,} 个样本。"
        ),
    )


def estimate_duration(
    n_per_group: int, daily_traffic_per_group: float
) -> int | None:
    """按每组日流量估算需要跑多少天。"""
    if daily_traffic_per_group <= 0:
        return None
    return int(math.ceil(n_per_group / daily_traffic_per_group))


def achievable_mde(
    baseline_rate: float,
    n_per_group: int,
    alpha: float = 0.05,
    power: float = 0.8,
) -> float:
    """反推：给定样本量，能检测到的最小相对提升（MDE）。"""
    if n_per_group <= 0:
        raise ValueError("样本量必须为正")
    z_alpha = _z(1 - alpha / 2)
    z_beta = _z(power)
    # 由 n = 2(z_a+z_b)²p̄(1-p̄)/δ² 反解 δ（用基线近似 p̄）
    p_bar = baseline_rate
    delta = math.sqrt(2 * (z_alpha + z_beta) ** 2 * p_bar * (1 - p_bar) / n_per_group)
    return delta / baseline_rate


def power_for_rate(
    baseline_rate: float,
    n_per_group: int,
    mde_relative: float,
    alpha: float = 0.05,
) -> float:
    """给定样本量与 MDE，实际能达到的统计功效。"""
    p1 = baseline_rate
    p2 = baseline_rate * (1 + mde_relative)
    p_bar = (p1 + p2) / 2
    se_null = math.sqrt(p_bar * (1 - p_bar) * (2 / n_per_group))
    se_alt = math.sqrt(p1 * (1 - p1) / n_per_group + p2 * (1 - p2) / n_per_group)
    if se_alt == 0:
        return 1.0
    z_alpha = _z(1 - alpha / 2)
    z_beta = (abs(p2 - p1) - z_alpha * se_null) / se_alt
    return max(0.0, min(1.0, _ND.cdf(z_beta)))
```


### `backend/experiments/srm_check.py`

- 行数：152 ｜ 大小：5088 bytes ｜ 语言：python

```python
from __future__ import annotations

import math
from dataclasses import dataclass
from statistics import NormalDist
from typing import Any

"""SRM 检查（Sample Ratio Mismatch）：分流比例是否与设计一致。

这是实验分析里**最先该做**的一步，而且它比显著性检验更重要。

为什么：如果实际 50/50 分流变成了 52/48，问题几乎必然出在分流或埋点上
（分流服务抖动、埋点丢失、某个渠道的用户被过滤掉了）。这时候算出来的
「实验组比对照组高 5%」可能纯粹是样本构成差异造成的，**根本不是实验效果**。
带着 SRM 异常去解读 p 值，等于用统计工具给一个数据管道 bug 背书。

判定标准用 p < 0.001 而不是 p < 0.05：SRM 是「管道是否可信」的系统性检查，
不是「效果是否存在」的效应检验。阈值过松会让 1% 的随机波动被误报成事故。

检验方法：卡方拟合优度检验（χ² goodness-of-fit），自由度 = 组数 - 1。
"""

_ND = NormalDist()
SRM_ALPHA = 0.001


@dataclass(frozen=True)
class SRMResult:
    """SRM 检查结果。"""

    method: str
    expected: dict[str, float]
    observed: dict[str, int]
    total: int
    chi_square: float
    degrees_of_freedom: int
    p_value: float
    threshold: float
    passed: bool
    note: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "method": self.method,
            "expected": {k: round(v, 2) for k, v in self.expected.items()},
            "observed": dict(self.observed),
            "total": self.total,
            "chi_square": round(self.chi_square, 4),
            "degrees_of_freedom": self.degrees_of_freedom,
            "p_value": round(self.p_value, 6),
            "threshold": self.threshold,
            "pass": self.passed,
            "note": self.note,
        }


def _chi_square_sf(chi2: float, df: int) -> float:
    """卡方分布上尾概率。

    df=1 时用误差函数直接算（最常见的情况）；df>1 用 Wilson–Hilferty 近似，
    在 df 较大时精度足够（SRM 检查只需要判断「是否远低于 0.001」）。
    """
    if df <= 0:
        return 1.0
    if df == 1:
        return 1.0 - math.erf(math.sqrt(chi2 / 2.0))
    # Wilson–Hilferty: X ≈ ν(1 - 2/(9ν) + Z·sqrt(2/(9ν)))³
    z = ((chi2 / df) ** (1 / 3) - (1 - 2 / (9 * df))) / math.sqrt(2 / (9 * df))
    return 1.0 - _ND.cdf(z)


def check_srm(
    observed: dict[str, int],
    expected_ratio: dict[str, float],
    threshold: float = SRM_ALPHA,
) -> SRMResult:
    """检查实际分流比例是否符合设计比例。

    observed:     {"control": 60, "treatment": 60}
    expected_ratio: {"control": 0.5, "treatment": 0.5}
    """
    total = sum(observed.values())
    groups = list(expected_ratio.keys())
    if total == 0:
        return SRMResult(
            method="卡方拟合优度检验",
            expected={g: 0.0 for g in groups},
            observed=dict(observed),
            total=0,
            chi_square=0.0,
            degrees_of_freedom=max(0, len(groups) - 1),
            p_value=1.0,
            threshold=threshold,
            passed=False,
            note="无样本，无法检查分流比例。",
        )

    expected = {g: total * expected_ratio.get(g, 0.0) for g in groups}
    chi2 = 0.0
    for g in groups:
        exp = expected[g]
        obs = observed.get(g, 0)
        if exp > 0:
            chi2 += (obs - exp) ** 2 / exp
    df = max(1, len(groups) - 1)
    p_value = _chi_square_sf(chi2, df)
    passed = p_value >= threshold

    if passed:
        note = (
            f"分流比例正常（p={p_value:.4f} ≥ {threshold}）。"
            "样本构成与设计一致，可以解读实验结果。"
        )
    else:
        ratios = "、".join(
            f"{g} {observed.get(g, 0)}/{total}（期望 {expected_ratio.get(g, 0):.0%}）"
            for g in groups
        )
        note = (
            f"分流比例异常（p={p_value:.6f} < {threshold}）：{ratios}。"
            "先排查分流服务、埋点采集与样本过滤逻辑；"
            "在问题定位前，实验组与对照组的差异不可解读为实验效果。"
        )

    return SRMResult(
        method="卡方拟合优度检验",
        expected=expected,
        observed=dict(observed),
        total=total,
        chi_square=chi2,
        degrees_of_freedom=df,
        p_value=p_value,
        threshold=threshold,
        passed=passed,
        note=note,
    )


def check_srm_from_assignments(
    assignments: list[dict[str, Any]], threshold: float = SRM_ALPHA
) -> SRMResult:
    """从 experiment_assignments 记录直接做 SRM 检查。"""
    observed: dict[str, int] = {}
    for row in assignments:
        variant = row["variant"]
        observed[variant] = observed.get(variant, 0) + 1
    total = sum(observed.values())
    if total:
        expected_ratio = {v: c / total for v, c in observed.items()}
    else:
        expected_ratio = {}
    return check_srm(observed, expected_ratio, threshold)
```


### `backend/experiments/guardrail.py`

- 行数：179 ｜ 大小：5771 bytes ｜ 语言：python

```python
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

"""护栏指标：主指标涨了，也不能拿别的指标去换。

典型场景：新版结算页让下单转化率涨了 5%，但客单价掉了 12%——
GMV 总额可能没变甚至下降，而用户体验已经受损。这类「拆东墙补西墙」
的改进不应该上线。

护栏的判定逻辑与主指标相反：主指标要求「显著变好」，护栏要求「没有显著变坏」。

判定分三档：
- **critical**：相对恶化超过阈值且统计显著 → 阻断上线（必须处理）
- **warning**：相对恶化超过阈值但不显著 → 预警（需要人工确认）
- **good**：无显著恶化 → 通过

阈值可按指标配置（默认 5%），因为「退款率涨 1%」和「客单价跌 1%」
的业务含义完全不同。
"""


@dataclass(frozen=True)
class GuardrailRule:
    """一条护栏规则。"""

    key: str
    label: str
    max_relative_drop: float = 0.05
    direction: str = "down"  # down：该指标下降是坏事；up：上升是坏事
    description: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "key": self.key,
            "label": self.label,
            "max_relative_drop": self.max_relative_drop,
            "direction": self.direction,
            "description": self.description,
        }


DEFAULT_RULES: tuple[GuardrailRule, ...] = (
    GuardrailRule(
        key="orders_per_user",
        label="人均订单数",
        max_relative_drop=0.05,
        description="实验不能靠「让用户少下单但单笔更贵」来提升人均 GMV。",
    ),
    GuardrailRule(
        key="aov",
        label="客单价",
        max_relative_drop=0.05,
        description="客单价大幅下滑说明主指标提升可能来自低质订单。",
    ),
    GuardrailRule(
        key="pay_fail_rate",
        label="支付失败率",
        max_relative_drop=0.02,
        direction="up",
        description="支付失败率上升会直接伤害转化与口碑。",
    ),
    GuardrailRule(
        key="refund_rate",
        label="退款率",
        max_relative_drop=0.02,
        direction="up",
        description="退款率上升说明卖出的商品/服务与预期不符。",
    ),
    GuardrailRule(
        key="cancel_rate",
        label="订单取消率",
        max_relative_drop=0.03,
        direction="up",
        description="取消率上升通常意味着履约或结算流程出了问题。",
    ),
)


def evaluate_guardrail(
    rule: GuardrailRule,
    control_value: float,
    treatment_value: float,
    p_value: float = 1.0,
    alpha: float = 0.05,
) -> dict[str, Any]:
    """评估单条护栏指标。"""
    diff = treatment_value - control_value
    relative = diff / control_value if control_value else 0.0
    # direction=up 时，该指标「上升」是坏事
    degradation = relative if rule.direction == "up" else -relative

    if degradation > rule.max_relative_drop and p_value < alpha:
        status, passed, level = "未通过", False, "critical"
    elif degradation > rule.max_relative_drop:
        status, passed, level = "预警", True, "warning"
    else:
        status, passed, level = "通过", True, "good"

    if rule.direction == "up":
        hint = f"相对变化 {relative:+.2%}（阈值 +{rule.max_relative_drop:.0%}）"
    else:
        hint = f"相对变化 {relative:+.2%}（阈值 -{rule.max_relative_drop:.0%}）"

    return {
        "key": rule.key,
        "label": rule.label,
        "control": round(control_value, 6),
        "treatment": round(treatment_value, 6),
        "diff": round(diff, 6),
        "relative": round(relative, 6),
        "p_value": round(p_value, 6),
        "status": status,
        "pass": passed,
        "level": level,
        "threshold": rule.max_relative_drop,
        "direction": rule.direction,
        "hint": hint,
        "description": rule.description,
    }


def evaluate_guardrails(
    metrics: dict[str, dict[str, Any]],
    rules: tuple[GuardrailRule, ...] = DEFAULT_RULES,
    alpha: float = 0.05,
) -> list[dict[str, Any]]:
    """评估一组护栏指标。

    metrics: {指标名: {"control": x, "treatment": y, "p_value": p}}
    """
    out = []
    for rule in rules:
        data = metrics.get(rule.key)
        if data is None:
            continue
        out.append(
            evaluate_guardrail(
                rule,
                float(data.get("control", 0.0)),
                float(data.get("treatment", 0.0)),
                p_value=float(data.get("p_value", 1.0)),
                alpha=alpha,
            )
        )
    return out


def guardrail_verdict(guardrails: list[dict[str, Any]]) -> dict[str, Any]:
    """汇总护栏结论。"""
    failures = [g["label"] for g in guardrails if not g["pass"]]
    warnings = [g["label"] for g in guardrails if g.get("level") == "warning"]
    if failures:
        return {
            "status": "failed",
            "label": "护栏未通过",
            "pass": False,
            "failures": failures,
            "warnings": warnings,
            "note": f"护栏指标恶化：{'、'.join(failures)}。不建议直接全量。",
        }
    if warnings:
        return {
            "status": "warning",
            "label": "护栏预警",
            "pass": True,
            "failures": [],
            "warnings": warnings,
            "note": f"护栏指标出现波动：{'、'.join(warnings)}，需人工确认。",
        }
    return {
        "status": "passed",
        "label": "护栏通过",
        "pass": True,
        "failures": [],
        "warnings": [],
        "note": "所有护栏指标均无显著恶化。",
    }
```


### `backend/experiments/experiment_report.py`

- 行数：433 ｜ 大小：17760 bytes ｜ 语言：python

```python
from __future__ import annotations

import sqlite3
from typing import Any

from backend.database.connection import get_connection
from backend.experiments.experiment_config import (
    ExperimentConfig,
    load_config,
)
from backend.experiments.guardrail import (
    DEFAULT_RULES,
    evaluate_guardrails,
    guardrail_verdict,
)
from backend.experiments.metric_analysis import (
    adjust_p_values,
    compare_means,
    compare_rates,
    variant_metric_summary,
    variant_user_values,
)
from backend.experiments.randomization import assign_variant
from backend.experiments.sample_size import (
    achievable_mde,
    required_sample_size_continuous,
    required_sample_size_rate,
)
from backend.experiments.srm_check import check_srm

"""实验报告：把配置、分流、统计、护栏串成一次完整的实验生命周期。

流程固定为七步，顺序不能颠倒：

    1. 配置校验   实验在比什么，主指标/护栏指标定了吗？
    2. 分流检查   SRM 通过吗？样本构成与设计一致吗？
    3. 样本量核对 当前样本够不够检测到目标 MDE？
    4. 指标分析   组间差异、p 值、置信区间
    5. 护栏检查   有没有别的指标被牺牲掉？
    6. 决策建议   能否上线，依据是什么
    7. 局限声明   这个结论**不能**说明什么

第 7 步是刻意设计的。很多团队的实验报告只写「显著提升 8%，建议全量」，
读者无从知道这个结论的边界。局限声明把「不能仅凭 p 值判断」「不能忽略
实验前样本分配」「不能提前停止」「不能把相关性当因果」「多重比较」
这些约束写在报告正文里，而不是藏在某个人的脑子里。
"""

# 写在报告里的分析局限——每次出报告都带上，不因结论好坏而省略
ANALYSIS_LIMITATIONS: tuple[dict[str, str], ...] = (
    {
        "title": "不能仅凭 P 值判断实验成功",
        "detail": (
            "p 值只说明「两组差异不太可能纯由随机波动造成」，不说明效应有多大、"
            "也不说明业务上值不值得做。0.1% 的提升同样可能 p<0.05，"
            "但业务上可能连一次故障的损失都覆盖不了。必须同时看置信区间、"
            "效应量与业务阈值。"
        ),
    },
    {
        "title": "不能忽略实验前的样本分配问题",
        "detail": (
            "SRM 检查（样本比例失衡）是实验分析的前置条件，不是可选项。"
            "若实际分流偏离设计比例，说明分流或埋点有问题，此时组间差异"
            "可能来自样本构成而非实验效果，此时的任何显著性结论都不可用。"
        ),
    },
    {
        "title": "不能随意提前停止实验",
        "detail": (
            "反复看结果、一显著就停会大幅抬高假阳性率（'窥视偏差'）。"
            "应在开跑前定好样本量与最短运行天数，到期再看；"
            "中途停止必须说明原因，且结论只能作为参考。"
        ),
    },
    {
        "title": "不能把相关性当成实验因果效果",
        "detail": (
            "随机对照实验里的差异才可归因于实验方案。分层对比、"
            "前后对比得到的是相关性——实验组与对照组若在用户构成、"
            "渠道、时间窗上本就不同，观察到的差异可能完全由这些差异造成。"
        ),
    },
    {
        "title": "多重指标与重复检验需要校正",
        "detail": (
            "同时看 5 个指标时，至少一个 p<0.05 的概率会从 5% 升到约 23%。"
            "报告需给出多重比较校正后的 p 值（Benjamini–Hochberg 控制 FDR，"
            "或 Bonferroni 控制族错误率），并声明看过的指标总数。"
        ),
    },
)


def _variant_of(user_id: str, config: ExperimentConfig) -> str:
    return assign_variant(
        user_id,
        config.experiment_id,
        config.variant_weights,
        salt=config.salt or "di-exp-v1",
    )


def _load_orders(
    experiment_id: str, conn: sqlite3.Connection
) -> list[dict[str, Any]]:
    """取出实验期内订单，附上变体归属。

    变体归属以 experiment_assignments 为准；历史数据缺分配记录时
    回退到用同一套分流算法重算（哈希分流是确定的，结果一致）。
    """
    rows = conn.execute(
        "SELECT o.order_id, o.user_id, o.order_date, o.total_amount, o.pay_status, "
        "o.order_status, o.city, o.category "
        "FROM orders o WHERE o.order_date >= ? "
        "ORDER BY o.order_date",
        (_config_start(conn, experiment_id),),
    ).fetchall()
    assignment_rows = conn.execute(
        "SELECT user_id, variant FROM experiment_assignments WHERE experiment_id = ?",
        (experiment_id,),
    ).fetchall()
    assignment_map = {r["user_id"]: r["variant"] for r in assignment_rows}

    out = []
    for r in rows:
        item = dict(r)
        item["variant"] = assignment_map.get(item["user_id"], "unknown")
        out.append(item)
    return out


def _config_start(conn: sqlite3.Connection, experiment_id: str) -> str:
    row = conn.execute(
        "SELECT start_date FROM experiments WHERE experiment_id = ?", (experiment_id,)
    ).fetchone()
    return row["start_date"] if row else "0000-01-01"


def build_report(
    experiment_id: str,
    conn: sqlite3.Connection | None = None,
    adjust_method: str = "bh",
) -> dict[str, Any]:
    """生成一份完整的实验报告。"""
    own = conn is None
    conn = conn or get_connection()
    try:
        config = load_config(experiment_id, conn)
        if config is None:
            return {
                "type": "ab_experiment_report",
                "status": "failed",
                "answer": f"实验 {experiment_id} 不存在。",
                "limitations": list(ANALYSIS_LIMITATIONS),
            }

        problems = config.validate()
        orders = _load_orders(experiment_id, conn)
        assignments = conn.execute(
            "SELECT user_id, variant FROM experiment_assignments WHERE experiment_id = ?",
            (experiment_id,),
        ).fetchall()

        # ---- 2. SRM ----
        observed: dict[str, int] = {}
        for row in assignments:
            observed[row["variant"]] = observed.get(row["variant"], 0) + 1
        total_assignments = sum(observed.values())
        expected_ratio = {
            v.name: v.weight / sum(x.weight for x in config.variants)
            for v in config.variants
        }
        srm = check_srm(observed, expected_ratio)

        # ---- 4. 指标分析 ----
        summary = variant_metric_summary(orders)
        control, treatment = config.control, config.treatment
        comparisons: list[dict[str, Any]] = []
        raw_p: list[float] = []

        if control in summary and treatment in summary:
            control_users = variant_user_values(orders, control, "gmv")
            treatment_users = variant_user_values(orders, treatment, "gmv")
            if len(control_users) >= 2 and len(treatment_users) >= 2:
                cmp_gmv = compare_means(
                    control_users, treatment_users, alpha=config.alpha, metric="avg_gmv"
                )
                comparisons.append(cmp_gmv.to_dict())
                raw_p.append(cmp_gmv.p_value)

            control_orders = variant_user_values(orders, control, "orders")
            treatment_orders = variant_user_values(orders, treatment, "orders")
            if len(control_orders) >= 2 and len(treatment_orders) >= 2:
                cmp_orders = compare_means(
                    control_orders,
                    treatment_orders,
                    alpha=config.alpha,
                    metric="avg_orders",
                )
                comparisons.append(cmp_orders.to_dict())
                raw_p.append(cmp_orders.p_value)

            control_aov = variant_user_values(orders, control, "aov")
            treatment_aov = variant_user_values(orders, treatment, "aov")
            if len(control_aov) >= 2 and len(treatment_aov) >= 2:
                cmp_aov = compare_means(
                    control_aov, treatment_aov, alpha=config.alpha, metric="aov"
                )
                comparisons.append(cmp_aov.to_dict())
                raw_p.append(cmp_aov.p_value)

        # 多重比较校正
        adjusted = adjust_p_values(raw_p, adjust_method) if raw_p else []
        for item, p_adj in zip(comparisons, adjusted):
            item["p_value_raw"] = item["p_value"]
            item["p_value_adjusted"] = round(p_adj, 6)
            item["significant_after_adjustment"] = p_adj < config.alpha
            item["adjust_method"] = adjust_method
            item["significant"] = item["significant_after_adjustment"]

        # ---- 3. 样本量核对 ----
        sample_size = _sample_size_check(config, summary, control, treatment)

        # ---- 5. 护栏 ----
        metric_lookup = {c["metric"]: c for c in comparisons}
        guardrail_inputs: dict[str, dict[str, Any]] = {}
        if "avg_orders" in metric_lookup:
            guardrail_inputs["orders_per_user"] = metric_lookup["avg_orders"]
        if "aov" in metric_lookup:
            guardrail_inputs["aov"] = metric_lookup["aov"]
        guardrails = evaluate_guardrails(guardrail_inputs, DEFAULT_RULES, config.alpha)
        guard = guardrail_verdict(guardrails)

        # ---- 6. 决策 ----
        primary = metric_lookup.get("avg_gmv")
        decision = _decide(
            config, srm, primary, guard, comparisons, sample_size, total_assignments
        )

        answer = _compose_answer(config, control, treatment, summary, primary, srm, guard, decision)

        return {
            "type": "ab_experiment_report",
            "experiment": config.to_dict(),
            "config_problems": problems,
            "sample": {
                "assigned_users": total_assignments,
                "variants": observed,
                "orders_in_window": len(orders),
                "paid_orders": sum(1 for o in orders if o["pay_status"] == "success"),
            },
            "metric_summary": {
                variant: {k: {"value": round(v[0], 4), "n": v[1]} for k, v in metrics.items()}
                for variant, metrics in summary.items()
            },
            "comparisons": comparisons,
            "sample_size": sample_size,
            "srm": srm.to_dict(),
            "guardrails": guardrails,
            "guardrail_verdict": guard,
            "decision": decision,
            "adjust_method": adjust_method,
            "answer": answer,
            "limitations": list(ANALYSIS_LIMITATIONS),
        }
    finally:
        if own:
            conn.close()


def _sample_size_check(
    config: ExperimentConfig,
    summary: dict[str, dict[str, tuple[float, int]]],
    control: str,
    treatment: str,
) -> dict[str, Any]:
    """核对当前样本量是否足以检测到目标 MDE。"""
    if control not in summary or treatment not in summary:
        return {"available": False, "note": "缺少分组数据，无法核对样本量。"}

    n_control = summary[control].get("avg_gmv", (0.0, 0))[1]
    n_treatment = summary[treatment].get("avg_gmv", (0.0, 0))[1]
    n_per_group = min(n_control, n_treatment)
    baseline = summary[control].get("avg_gmv", (0.0, 0))[0]
    mde = config.mde or 0.05

    if baseline > 0 and n_per_group > 0:
        achievable = achievable_mde(
            _ratio_like(baseline), n_per_group, config.alpha, config.power
        )
        required = required_sample_size_rate(
            _ratio_like(baseline), mde, config.alpha, config.power
        )
        return {
            "available": True,
            "n_per_group": n_per_group,
            "target_mde_relative": mde,
            "achievable_mde_relative": round(achievable, 4),
            "required_n_per_group_for_target_mde": required.n_per_group,
            "sufficient": n_per_group >= required.n_per_group,
            "note": (
                f"当前每组 {n_per_group} 个样本，在 α={config.alpha}、功效 "
                f"{config.power} 下可检测约 {achievable:.2%} 的相对变化；"
                f"若要检测 {mde:.1%} 的目标效应，每组需 {required.n_per_group:,} 个样本。"
            ),
        }
    return {"available": False, "note": "基线指标为 0，无法核对样本量。"}


def _ratio_like(value: float) -> float:
    """把连续型基线折算成比率口径以便复用样本量公式（仅作量级参考）。"""
    return max(0.0001, min(0.9999, value / 1000.0))


def _decide(
    config: ExperimentConfig,
    srm,
    primary: dict[str, Any] | None,
    guard: dict[str, Any],
    comparisons: list[dict[str, Any]],
    sample_size: dict[str, Any],
    assigned_users: int,
) -> dict[str, Any]:
    """把统计结果翻译成可执行的决策。

    决策顺序是刻意的：SRM 不通过 → 直接阻断（不看 p 值）；
    样本量不足 → 继续观测；主指标不显著 → 继续观测；
    护栏失败 → 灰度；主指标显著为正且护栏通过 → 全量。
    """
    if not srm.passed:
        return {
            "status": "blocked",
            "label": "不可用：分流异常",
            "summary": "样本比例不符合设计比例，先排查分流与埋点，暂不解读实验结果。",
            "rationale": [f"SRM p 值 {srm.p_value:.6f} < {srm.threshold}"],
            "next_steps": ["检查分流 SDK / 实验配置", "核对曝光与下单埋点是否漏报", "修复后重跑实验"],
        }

    if primary is None:
        return {
            "status": "hold",
            "label": "数据不足",
            "summary": "缺少可用的分组指标，无法给出决策。",
            "rationale": ["对照组或实验组样本不足"],
            "next_steps": ["确认分流是否生效", "检查订单与支付数据是否落库"],
        }

    significant = primary.get("significant", False)
    lift = primary.get("relative_lift", 0.0)
    rationale: list[str] = []

    if sample_size.get("available") and not sample_size.get("sufficient", True):
        rationale.append(
            f"样本量未达目标：当前每组 {sample_size['n_per_group']}，"
            f"目标 MDE 需要 {sample_size['required_n_per_group_for_target_mde']} 个"
        )

    if not significant:
        return {
            "status": "hold",
            "label": "继续观测",
            "summary": "主指标差异不显著，当前样本不足以支持全量决策。",
            "rationale": [f"主指标提升 {lift:+.1%}，校正后 p = {primary.get('p_value_adjusted', primary.get('p_value')):.4f} ≥ {config.alpha}"]
            + rationale,
            "next_steps": ["延长实验周期或扩大样本", "复核指标口径与异常值", "评估是否值得继续投入"],
        }

    if lift > 0 and guard["pass"]:
        return {
            "status": "ship",
            "label": "建议全量",
            "summary": "主指标显著提升，护栏指标未出现负向回退，分流比例正常。",
            "rationale": [
                f"主指标提升 {lift:+.1%}，校正后 p = {primary.get('p_value_adjusted'):.4f} < {config.alpha}",
                "分流比例正常（SRM 通过）",
                "护栏指标全部通过",
            ],
            "next_steps": ["灰度放量并监控护栏", "固化实验结论到指标知识库", "纳入下一轮经营复盘"],
        }

    if lift > 0:
        return {
            "status": "canary",
            "label": "建议灰度观察",
            "summary": "主指标提升，但存在护栏指标回退，直接全量有业务风险。",
            "rationale": [
                f"主指标提升 {lift:+.1%}，校正后 p = {primary.get('p_value_adjusted'):.4f}",
                f"护栏异常：{'、'.join(guard['failures'])}",
            ],
            "next_steps": ["小流量灰度并设置止损线", "定位护栏回退原因", "确认可接受后再放量"],
        }

    return {
        "status": "stop",
        "label": "建议停止",
        "summary": "主指标显著下降，不建议继续推广该方案。",
        "rationale": [f"主指标变化 {lift:+.1%}，校正后 p = {primary.get('p_value_adjusted'):.4f}"],
        "next_steps": ["回滚实验方案", "复盘假设与实验设计", "提出下一版优化假设"],
    }


def _compose_answer(
    config: ExperimentConfig,
    control: str,
    treatment: str,
    summary: dict[str, dict[str, tuple[float, int]]],
    primary: dict[str, Any] | None,
    srm,
    guard: dict[str, Any],
    decision: dict[str, Any],
) -> str:
    if control not in summary or treatment not in summary:
        return "缺少分组数据，无法给出结论。"
    c = summary[control].get("avg_gmv", (0.0, 0))[0]
    t = summary[treatment].get("avg_gmv", (0.0, 0))[0]
    lift = (t - c) / c if c else 0.0
    base = (
        f"对照组（{control}）人均 GMV ¥{c:,.0f}，实验组（{treatment}）¥{t:,.0f}，"
        f"变化 {lift:+.1%}。"
    )
    if primary is not None:
        p_adj = primary.get("p_value_adjusted", primary.get("p_value"))
        base += (
            f"校正后 p = {p_adj:.4f}"
            + ("（显著）" if primary.get("significant") else "（不显著）")
            + "。"
        )
    if not srm.passed:
        base += " 但 SRM 未通过，样本构成存疑，结论不可用。"
    base += f"决策建议：{decision['label']}。"
    base += "（注：结论边界见报告的「分析局限」章节。）"
    return base
```


## 4. 核心执行逻辑


### `backend/api/__init__.py`

- 行数：0 ｜ 大小：0 bytes ｜ 语言：python

```python

```


### `backend/api/main.py`

- 行数：978 ｜ 大小：32397 bytes ｜ 语言：python

```python
from __future__ import annotations

from contextlib import asynccontextmanager
from functools import lru_cache
from pathlib import Path
import os
import time

from dotenv import load_dotenv
from fastapi import FastAPI, File, Query, UploadFile
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.agents.base import AgentResponse
from backend.agents.business_ops import BusinessOpsAgent
from backend.agents.ecommerce_ops import EcommerceOpsAgent
from backend.agents.llm_sql_agent import LlmSqlAgent
from backend.agents.pipeline import PipelineTrace
from backend.agents.sql_agent import SUPPORTED_INTENTS, SqlAgent
from backend.analysis import history as analysis_history
from backend.analysis import metrics_catalog
from backend.analysis import reports as analysis_reports
from backend.analysis import tasks as analysis_tasks
from backend.analysis import telemetry
from backend.database.connection import init_db
from backend.database.upload import drop_table, get_table_schema, ingest_csv, list_tables
from backend.evaluation import report as eval_report
from evaluation.benchmark import load_benchmark, run_llm_suite, run_oracle_suite, run_v1_suite
from evaluation.experiment_runner import (
    RESULTS_DIR,
    run_guardrail_ab,
    run_optimization_experiment,
)
from backend.optimization import cache_manager, cost_tracker, prompt_compressor, router
from backend.optimization.model_pricing import load_pricing
from backend.services.data_loader import load_data
from backend.tools.sql_executor import get_schema
from backend.tracing import trace_repository
from backend.validators.result_validator import validate_analysis_result


BASE_DIR = Path(__file__).resolve().parents[2]
FRONTEND_DIR = BASE_DIR / "frontend"
PRODUCT_DIR = FRONTEND_DIR / "product"

load_dotenv(BASE_DIR / ".env")


@asynccontextmanager
async def lifespan(app: FastAPI):
    result = init_db()
    print(f"[startup] daily_metrics 行数：{result['rows']}（本次新灌入 {result['inserted']}）")
    yield


app = FastAPI(
    title="DataInsight Studio",
    description=(
        "面向业务团队的智能数据分析与决策工作台：自然语言问答、指标分析、"
        "A/B 实验评估、智能报告与产品效果评测。"
    ),
    version="2.1.0",
    lifespan=lifespan,
)


class EventIn(BaseModel):
    event: str
    session_id: str | None = None
    module: str | None = None
    page: str | None = None
    status: str | None = None
    duration_ms: float | None = None
    meta: dict | None = None


class FeedbackIn(BaseModel):
    session_id: str | None = None
    target_type: str = "answer"
    target_id: str | None = None
    rating: int | None = Field(default=None, ge=1, le=5)
    helpful: bool | None = None
    comment: str | None = None


@lru_cache(maxsize=1)
def get_ecommerce_agent() -> EcommerceOpsAgent:
    return EcommerceOpsAgent(load_data())


@lru_cache(maxsize=1)
def get_sql_agent() -> SqlAgent:
    return SqlAgent()


def get_llm_agent() -> LlmSqlAgent | None:
    """懒加载 LLM Agent。无 ANTHROPIC_API_KEY 时返回 None。"""
    import os

    if not os.environ.get("ANTHROPIC_API_KEY"):
        return None
    return LlmSqlAgent()


@lru_cache(maxsize=1)
def get_business_agent() -> BusinessOpsAgent:
    return BusinessOpsAgent()


def _record(entry: dict) -> int | None:
    """把一次分析写入历史（失败不阻断主流程），返回历史 id。"""
    try:
        return analysis_history.record_history(entry)
    except Exception:
        return None


def _task_status(result: dict) -> str:
    """把 Agent / 分析结果状态归一化为任务状态。"""
    raw = result.get("status")
    if raw in (None, "ok", "success", "complete"):
        return "success"
    if raw in ("failed", "error"):
        return "failed"
    return str(raw)


def _task_summary(result: dict) -> dict:
    """任务结果摘要：只保留可读结论与关键证据，不把整页数据塞进任务表。"""
    summary: dict = {}
    for key in (
        "status",
        "answer",
        "sql",
        "metric",
        "metric_label",
        "data_range",
        "window",
        "change",
        "top_drivers",
        "bottleneck",
        "segments",
        "experiment",
        "lift",
        "decision",
        "trace_id",
        "reliability",
    ):
        if key in result:
            summary[key] = result[key]
    if "rows" in result:
        summary["row_count"] = len(result.get("rows") or [])
    if result.get("truncated"):
        summary["truncated"] = True
    return summary


# 这些分析结果有明确的业务约束（漏斗单调、贡献守恒、比率区间等），
# 执行完必须过一遍结果校验；sql_query / report 由各自链路自行校验。
_RELIABILITY_CHECK_KINDS = {
    "funnel",
    "retention",
    "dimension",
    "anomaly",
    "segmentation",
    "ab_experiment",
}


def _persist_trace(result: dict, task_id: str, kind: str, module: str) -> None:
    """把执行链路落库，并把 task_id ↔ trace_id 双向关联。

    持久化失败不能影响主流程：分析结果仍然返回，只是回到「无 Trace」状态。
    """
    trace = result.get("trace")
    if not isinstance(trace, dict):
        return
    reliability = result.get("reliability") or {}
    claims = result.get("claims") or (reliability.get("evidence") or {}).get("claims") or []
    try:
        trace_id = trace_repository.save_trace(
            trace,
            task_id=task_id,
            model=result.get("model"),
            usage=result.get("usage"),
            evidence=reliability.get("evidence_items"),
            claims=claims,
            final_report=result.get("answer"),
            error=result.get("error"),
            meta={"kind": kind, "module": module, "claims": claims},
        )
        analysis_tasks.attach_trace(task_id, trace_id)
        cost_tracker.bind_task(trace_id, task_id)
        result["trace_id"] = trace_id
    except Exception:  # noqa: BLE001 - Trace 是观测能力，不能反向阻断分析
        pass


def _run_tracked(
    kind: str,
    module: str,
    fn,
    *,
    mode: str | None = None,
    question: str | None = None,
    metric: str | None = None,
    params: dict | None = None,
) -> dict:
    """统一任务生命周期：创建任务 → 执行 → 结果校验 → 写历史 → 落 Trace → 结束任务。

    所有用户可见的分析入口都走这里，保证查询、诊断、漏斗、留存、分层、
    实验共用同一个 task_id 实体，而不是各写各的日志。
    """
    task_id = analysis_tasks.start_task(
        kind,
        module,
        mode=mode,
        question=question,
        metric=metric,
        params=params,
    )
    started = time.perf_counter()
    # 规则化分析没有自己的 Agent 循环，这里补一个最小执行链路；
    # LLM / v1 结果自带更细的 trace，优先使用它们。
    wrapper = PipelineTrace(question or f"{kind} 分析")
    try:
        with wrapper.stage(
            "analysis_execution",
            input_summary=f"kind={kind}, metric={metric or '-'}, params={params or {}}",
        ) as stage:
            result = fn()
            stage.output(_task_summary(result))
    except Exception as exc:
        wrapper.finish("failed")
        duration = round((time.perf_counter() - started) * 1000, 1)
        analysis_tasks.finish_task(task_id, "failed", error=str(exc), duration_ms=duration)
        try:
            trace_id = trace_repository.save_trace(
                wrapper.to_dict(),
                task_id=task_id,
                error=str(exc),
                meta={"kind": kind, "module": module},
            )
            analysis_tasks.attach_trace(task_id, trace_id)
        except Exception:  # noqa: BLE001
            pass
        raise

    result = dict(result)
    result["task_id"] = task_id
    if kind in _RELIABILITY_CHECK_KINDS:
        result_validation = validate_analysis_result(kind, result)
        existing = result.get("reliability")
        if isinstance(existing, dict):
            existing["result_validation"] = result_validation
            if not result_validation["passed"] and existing.get("overall") == "trusted":
                existing["overall"] = "needs_review"
        else:
            result["reliability"] = {
                "result_validation": result_validation,
                "overall": "trusted" if result_validation["passed"] else "needs_review",
            }
        wrapper.record_node(
            "result_validation",
            status="success" if result_validation["passed"] else "failed",
            input_summary=f"kind={kind}",
            output_summary=(
                f"passed={result_validation['passed']}，"
                f"errors={result_validation['error_count']}，"
                f"warnings={result_validation['warning_count']}"
            ),
        )
    duration_ms = round((time.perf_counter() - started) * 1000, 1)
    status = _task_status(result)
    if not isinstance(result.get("trace"), dict):
        wrapper.finish("success" if status == "success" else status)
        result["trace"] = wrapper.to_dict()
    _persist_trace(result, task_id, kind, module)
    usage = result.get("usage") or {}
    history_id = _record(
        {
            "task_id": task_id,
            "kind": kind,
            "mode": mode,
            "question": question,
            "metric": metric,
            "sql": result.get("sql"),
            "answer": result.get("answer"),
            "result": {"task_id": task_id, **_task_summary(result)},
            "latency_ms": duration_ms,
            "input_tokens": usage.get("input_tokens"),
            "output_tokens": usage.get("output_tokens"),
        }
    )
    if history_id:
        analysis_tasks.attach_history(task_id, history_id)
    analysis_tasks.finish_task(
        task_id, status, result=_task_summary(result), duration_ms=duration_ms
    )
    return result


def _record_sql_event(mode: str, question: str, result: dict, latency_ms: float) -> None:
    """记录一次 SQL 执行事件，供「SQL 执行成功率」指标使用。

    只统计「确实生成了 SQL」的请求；未命中规则/缺 key 等没有 SQL 的情况不计入分母，
    否则会把产品能力缺口误算成 SQL 执行失败。
    """
    if not result.get("sql") and not result.get("error"):
        return
    try:
        telemetry.record_event(
            {
                "event": "sql_executed",
                "module": "ask",
                "status": "success" if result.get("sql") and not result.get("error") else "failed",
                "duration_ms": round(latency_ms, 1),
                "meta": {"mode": mode, "question": question},
            }
        )
    except Exception:
        pass


# ---- 基础 ----
@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "datainsight-studio"}


# ---- 电商运营诊断（原有功能，迁入新结构）----
@app.get("/api/dashboard")
def dashboard() -> dict:
    return get_ecommerce_agent().analyze()


@app.get("/api/report")
def report() -> dict[str, str]:
    return {"report": get_ecommerce_agent().analyze()["report"]}


# ---- SQL Agent（新）----
@app.get("/api/sql-agent/query")
def sql_agent_query(question: str = Query(..., description="自然语言问题")) -> dict:
    start = time.perf_counter()
    result = _run_tracked(
        "sql_query",
        "ask",
        lambda: get_sql_agent().answer(question),
        mode="v1",
        question=question,
    )
    latency_ms = (time.perf_counter() - start) * 1000
    _record_sql_event("v1", question, result, latency_ms)
    return result


@app.get("/api/sql-agent/schema")
def sql_agent_schema() -> dict:
    return {"table": "daily_metrics", "columns": get_schema(), "intents": SUPPORTED_INTENTS}


@app.get("/api/sql-agent/llm")
def sql_agent_llm(question: str = Query(..., description="自然语言问题")) -> dict:
    agent = get_llm_agent()
    if agent is None:
        return AgentResponse(
            question=question,
            mode="llm",
            status="failed",
            suggestions=["切回规则模式 v1", "配置 ANTHROPIC_API_KEY 后重试"],
            error="未设置 ANTHROPIC_API_KEY，第二版 LLM Agent 不可用。请复制 .env.example 为 .env 并填入 key。",
        ).to_dict()
    start = time.perf_counter()
    result = _run_tracked(
        "sql_query",
        "ask",
        lambda: agent.answer(question),
        mode="llm",
        question=question,
    )
    latency_ms = (time.perf_counter() - start) * 1000
    _record_sql_event("llm", question, result, latency_ms)
    return result


@app.get("/api/sql-agent/auto")
def sql_agent_auto(question: str = Query(..., description="自然语言问题")) -> dict:
    """模型调用策略：规则能覆盖就不调用模型，覆盖不了才进 LLM。"""
    route = router.route_question(question)
    agent = get_llm_agent()
    if route["strategy"] == "rule":
        start = time.perf_counter()
        result = _run_tracked(
            "sql_query",
            "ask",
            lambda: get_sql_agent().answer(question),
            mode="auto",
            question=question,
        )
        result["optimization"] = {**(result.get("optimization") or {}), "routing": route}
        _record_sql_event("auto", question, result, (time.perf_counter() - start) * 1000)
        return result
    if agent is None:
        return AgentResponse(
            question=question,
            mode="auto",
            status="unsupported",
            suggestions=[
                "配置 ANTHROPIC_API_KEY 后重试",
                "改用规则可覆盖的问法，例如：最近 7 天各城市 GMV 排名？",
            ],
            answer="规则模式没有覆盖这个问法，且当前未配置 LLM。",
            optimization={"routing": route},
        ).to_dict()
    start = time.perf_counter()
    result = _run_tracked(
        "sql_query",
        "ask",
        lambda: agent.answer(question),
        mode="auto",
        question=question,
    )
    result["optimization"] = {**(result.get("optimization") or {}), "routing": route}
    _record_sql_event("auto", question, result, (time.perf_counter() - start) * 1000)
    return result


# ---- Token 成本 / 缓存 / Prompt 压缩观测 ----
@app.get("/api/cost/report")
def cost_report(days: int = Query(30, ge=1, le=365)) -> dict:
    return cost_tracker.cost_report(days)


@app.get("/api/cost/pricing")
def cost_pricing() -> dict:
    config = load_pricing()
    return {
        "currency": config.currency,
        "unit": config.unit,
        "effective_date": config.effective_date,
        "note": config.note,
        "path": config.path,
        "models": {name: entry.to_dict() for name, entry in config.models.items()},
        "default": config.default.to_dict() if config.default else None,
    }


@app.get("/api/cache/stats")
def cache_stats(days: int = Query(7, ge=1, le=90)) -> dict:
    return cache_manager.cache_report(days)


@app.post("/api/cache/clear")
def cache_clear() -> dict:
    return cache_manager.clear_cache()


@app.get("/api/optimization/prompt")
def optimization_prompt(question: str = Query(..., description="自然语言问题")) -> dict:
    """对比压缩前后的上下文大小；用于人工检查压缩是否丢掉了相关表。"""
    full = prompt_compressor.build_full_context(question)
    optimized = prompt_compressor.compress_context(question, full)
    return {
        "question": question,
        "baseline": {
            "chars": len(full),
            "estimated_tokens": prompt_compressor.estimate_tokens(full),
            "preview": full[:300],
        },
        "optimized": {
            **optimized.to_dict(),
            "preview": optimized.text[:300],
        },
        "estimated_token_saved": max(
            0,
            prompt_compressor.estimate_tokens(full) - optimized.estimated_tokens_after,
        ),
    }


# ---- 数据管理：上传 / 列表 / schema / 删除 / 爬取占位 ----
MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10MB


@app.post("/api/data/upload")
async def data_upload(file: UploadFile = File(...)) -> JSONResponse:
    """上传任意 CSV，自动建表灌数。同名覆盖。"""
    name = os.path.basename(file.filename or "")
    if not name.lower().endswith(".csv"):
        return JSONResponse(
            status_code=400, content={"error": "只支持 .csv 文件"}
        )
    content = await file.read()
    if len(content) > MAX_UPLOAD_BYTES:
        return JSONResponse(
            status_code=413, content={"error": f"文件超过 {MAX_UPLOAD_BYTES // 1024 // 1024}MB 限制"}
        )
    try:
        info = ingest_csv(name, content)
    except ValueError as e:
        return JSONResponse(status_code=400, content={"error": str(e)})
    return JSONResponse(content=info)


@app.get("/api/data/tables")
def data_tables() -> dict:
    return {"tables": list_tables()}


@app.get("/api/data/schema")
def data_schema(table: str = Query(..., description="表名")) -> dict:
    cols = get_table_schema(table)
    if cols is None:
        return JSONResponse(status_code=404, content={"error": f"表 {table} 不存在"})
    return {"table": table, "columns": cols}


@app.delete("/api/data/tables/{name}")
def data_delete(name: str) -> dict:
    ok = drop_table(name)
    if not ok:
        return JSONResponse(status_code=404, content={"error": f"表 {name} 不存在"})
    return {"deleted": name}


@app.post("/api/data/scrape")
def data_scrape() -> JSONResponse:
    """爬取采集功能占位——待开发。"""
    return JSONResponse(
        status_code=501,
        content={"status": "not_implemented", "error": "爬取采集功能待开发"},
    )


# ---- 经营分析：总览 / 漏斗 / 留存 / 多维 ----
@app.get("/api/business/overview")
def business_overview(
    current_days: int = Query(3, ge=1, le=6),
    baseline_days: int = Query(3, ge=1, le=6),
) -> dict:
    # 总览是首页/分析页的看板数据，不是用户显式发起的分析任务，不写入任务账本。
    return get_business_agent().overview(current_days, baseline_days)


@app.get("/api/business/funnel")
def business_funnel(
    days: int = Query(7, ge=1, le=7),
    dimension: str | None = Query("city", description="city / category / 空"),
) -> dict:
    try:
        return _run_tracked(
            "funnel",
            "analysis",
            lambda: get_business_agent().funnel(days, dimension or None),
            mode="business",
            params={"days": days, "dimension": dimension},
        )
    except ValueError as e:
        return JSONResponse(status_code=400, content={"error": str(e)})


@app.get("/api/business/retention")
def business_retention(days: int = Query(7, ge=2, le=7)) -> dict:
    return _run_tracked(
        "retention",
        "analysis",
        lambda: get_business_agent().retention(days),
        mode="business",
        params={"days": days},
    )


@app.get("/api/business/dimension")
def business_dimension(
    metric: str = Query("gmv"),
    dimension: str = Query("city"),
    current_days: int = Query(3, ge=1, le=6),
    baseline_days: int = Query(3, ge=1, le=6),
) -> dict:
    try:
        return _run_tracked(
            "dimension",
            "analysis",
            lambda: get_business_agent().dimension_analysis(
                metric, dimension, current_days, baseline_days
            ),
            mode="business",
            metric=metric,
            params={
                "dimension": dimension,
                "current_days": current_days,
                "baseline_days": baseline_days,
            },
        )
    except ValueError as e:
        return JSONResponse(status_code=400, content={"error": str(e)})


# ---- 经营分析：异动诊断 + 贡献度 ----
@app.get("/api/business/anomaly")
def business_anomaly(
    metric: str = Query("gmv", description="gmv/orders/clicks/impressions"),
    current_days: int = Query(3, ge=1, le=6),
    baseline_days: int = Query(3, ge=1, le=6),
) -> dict:
    try:
        return _run_tracked(
            "anomaly",
            "analysis",
            lambda: get_business_agent().diagnose_anomaly(
                metric, current_days, baseline_days
            ),
            mode="business",
            metric=metric,
            params={"current_days": current_days, "baseline_days": baseline_days},
        )
    except ValueError as e:
        return JSONResponse(status_code=400, content={"error": str(e)})


@app.get("/api/business/segments/users")
def business_user_segments() -> dict:
    return _run_tracked(
        "segmentation",
        "analysis",
        lambda: get_business_agent().segment_users(),
        mode="business",
        metric="users",
    )


@app.get("/api/business/segments/shops")
def business_shop_segments() -> dict:
    return _run_tracked(
        "segmentation",
        "analysis",
        lambda: get_business_agent().segment_shops(),
        mode="business",
        metric="shops",
    )


@app.get("/api/business/experiment")
def business_experiment() -> dict:
    return _run_tracked(
        "ab_experiment",
        "analysis",
        lambda: get_business_agent().analyze_experiment(),
        mode="business",
    )


# ---- 指标口径知识库 ----
@app.get("/api/metrics")
def metrics_list(
    q: str | None = Query(None, description="关键词"),
    category: str | None = Query(None),
) -> dict:
    return {
        "metrics": metrics_catalog.list_metrics(q, category),
        "categories": list(metrics_catalog.CATEGORIES),
        "summary": metrics_catalog.catalog_summary(),
    }


@app.get("/api/metrics/{key}")
def metrics_get(key: str) -> dict:
    item = metrics_catalog.get_metric(key)
    if item is None:
        return JSONResponse(status_code=404, content={"error": f"指标 {key} 不存在"})
    return item


# ---- 智能报告 ----
@app.post("/api/reports/generate")
def report_generate(
    report_type: str = Query("weekly", alias="type", description="weekly/experiment/adhoc"),
    metric: str = Query("gmv"),
) -> dict:
    try:
        result = analysis_reports.generate_report(report_type, metric)
    except ValueError as e:
        return JSONResponse(status_code=400, content={"error": str(e)})
    task_id = result.get("task_id") or result.get("meta", {}).get("task_id")
    history_id = _record(
        {
            "task_id": task_id,
            "kind": "report",
            "mode": "report",
            "metric": metric,
            "answer": result.get("summary"),
            "result": {
                "task_id": task_id,
                "report_id": result.get("id"),
                "title": result.get("title"),
                "report_type": report_type,
            },
        }
    )
    if task_id and history_id:
        analysis_tasks.attach_history(task_id, history_id)
    return result


@app.get("/api/reports")
def reports_list(limit: int = Query(20, ge=1, le=100)) -> dict:
    return {"reports": analysis_reports.list_reports(limit)}


@app.get("/api/reports/{report_id}")
def reports_get(report_id: int) -> dict:
    item = analysis_reports.get_report(report_id)
    if item is None:
        return JSONResponse(status_code=404, content={"error": f"报告 {report_id} 不存在"})
    return item


@app.get("/api/reports/{report_id}/markdown", response_class=PlainTextResponse)
def reports_markdown(report_id: int):
    item = analysis_reports.get_report(report_id)
    if item is None:
        return PlainTextResponse("报告不存在", status_code=404)
    return PlainTextResponse(item["markdown"], media_type="text/markdown; charset=utf-8")


@app.delete("/api/reports/{report_id}")
def reports_delete(report_id: int) -> dict:
    if not analysis_reports.delete_report(report_id):
        return JSONResponse(status_code=404, content={"error": f"报告 {report_id} 不存在"})
    return {"deleted": report_id}


# ---- 产品埋点与反馈（效果评估的数据基础）----
@app.post("/api/product/events", status_code=201)
def product_event(payload: EventIn) -> dict:
    try:
        event_id = telemetry.record_event(payload.model_dump())
    except ValueError as e:
        return JSONResponse(status_code=400, content={"error": str(e)})
    return {"id": event_id}


@app.post("/api/product/feedback", status_code=201)
def product_feedback(payload: FeedbackIn) -> dict:
    try:
        feedback_id = telemetry.record_feedback(payload.model_dump())
    except ValueError as e:
        return JSONResponse(status_code=400, content={"error": str(e)})
    return {"id": feedback_id}


@app.get("/api/product/metrics")
def product_metrics(days: int = Query(30, ge=1, le=365)) -> dict:
    return telemetry.product_metrics(days)


@app.get("/api/product/feedback")
def product_feedback_list(limit: int = Query(20, ge=1, le=200)) -> dict:
    return {"feedback": telemetry.list_feedback(limit)}


# ---- 统一分析任务 / 报告追踪 ----
@app.get("/api/tasks")
def tasks_list(
    limit: int = Query(50, ge=1, le=200),
    kind: str | None = Query(None, description="sql_query / anomaly / funnel / retention / report 等"),
) -> dict:
    return {"tasks": analysis_tasks.list_tasks(limit, kind)}


@app.get("/api/tasks/{task_id}")
def tasks_get(task_id: str) -> dict:
    item = analysis_tasks.get_task(task_id)
    if item is None:
        return JSONResponse(status_code=404, content={"error": f"任务 {task_id} 不存在"})
    if item.get("history_id"):
        item["history"] = analysis_history.get_history(item["history_id"])
    if item.get("report_id"):
        item["report"] = analysis_reports.get_report(item["report_id"])
    if item.get("trace_id"):
        item["trace"] = trace_repository.get_trace(item["trace_id"])
    return item


# ---- Agent 执行 Trace（可审计的分析过程）----
@app.get("/api/traces")
def traces_list(
    limit: int = Query(50, ge=1, le=200),
    status: str | None = Query(None, description="success / failed / needs_review 等"),
    days: int = Query(7, ge=1, le=90),
) -> dict:
    return {
        "traces": trace_repository.list_traces(limit, status),
        "summary": trace_repository.trace_summary(days),
    }


@app.get("/api/traces/{trace_id}")
def traces_get(trace_id: str) -> dict:
    item = trace_repository.get_trace(trace_id)
    if item is None:
        return JSONResponse(status_code=404, content={"error": f"Trace {trace_id} 不存在"})
    if item.get("task_id"):
        item["task"] = analysis_tasks.get_task(item["task_id"])
    return item


@app.delete("/api/traces/{trace_id}")
def traces_delete(trace_id: str) -> dict:
    if not trace_repository.delete_trace(trace_id):
        return JSONResponse(status_code=404, content={"error": f"Trace {trace_id} 不存在"})
    return {"deleted": trace_id}


# ---- 分析任务历史 / 报告追踪 ----
@app.get("/api/analysis/history")
def analysis_history_list(limit: int = Query(50, ge=1, le=200)) -> dict:
    return {"history": analysis_history.list_history(limit)}


@app.get("/api/analysis/history/{history_id}")
def analysis_history_get(history_id: int) -> dict:
    item = analysis_history.get_history(history_id)
    if item is None:
        return JSONResponse(status_code=404, content={"error": f"记录 {history_id} 不存在"})
    return item


@app.delete("/api/analysis/history")
def analysis_history_clear() -> dict:
    return {"deleted": analysis_history.clear_history()}


# ---- 60 条 Benchmark / 对照实验 ----
@app.get("/api/benchmark")
def benchmark_meta() -> dict:
    data = load_benchmark()
    return {
        "name": data["name"],
        "version": data.get("version"),
        "description": data.get("description"),
        "num_cases": len(data["cases"]),
        "categories": data.get("categories"),
        "cases": [
            {
                "id": c["id"],
                "category": c["category"],
                "question": c["question"],
                "difficulty": c.get("difficulty"),
            }
            for c in data["cases"]
        ],
    }


@app.post("/api/benchmark/run")
def benchmark_run(
    mode: str = Query("oracle", description="oracle / v1 / llm"),
    limit: int | None = Query(None, ge=1, le=60),
) -> dict:
    if mode == "oracle":
        suite = run_oracle_suite(limit)
    elif mode == "v1":
        suite = run_v1_suite(limit)
    elif mode == "llm":
        suite = run_llm_suite(limit or 5)
        if suite is None:
            return JSONResponse(
                status_code=400,
                content={"error": "未设置 ANTHROPIC_API_KEY，无法运行 LLM 评测"},
            )
    else:
        return JSONResponse(status_code=400, content={"error": "mode 只能是 oracle / v1 / llm"})
    run_id = eval_report.record_run(suite)
    return {"run_id": run_id, **suite}


@app.post("/api/experiments/optimization")
def experiment_optimization(limit: int | None = Query(None, ge=1, le=60)) -> dict:
    return run_optimization_experiment(limit)


@app.post("/api/experiments/guardrail")
def experiment_guardrail() -> dict:
    return run_guardrail_ab()


@app.get("/api/experiments/results/{name}")
def experiment_result(name: str) -> dict:
    allowed = {"benchmark_oracle", "benchmark_v1", "benchmark_llm", "optimization", "guardrail_ab"}
    if name not in allowed:
        return JSONResponse(status_code=404, content={"error": f"实验结果 {name} 不存在"})
    path = RESULTS_DIR / f"{name}.json"
    if not path.exists():
        return JSONResponse(status_code=404, content={"error": f"尚未生成 {name} 结果，请先运行实验"})
    import json

    return json.loads(path.read_text(encoding="utf-8"))


# ---- AI 评测工作台 ----
@app.get("/api/eval/runs")
def eval_runs() -> dict:
    return eval_report.compare_runs()


@app.get("/api/eval/runs/{run_id}")
def eval_run_detail(run_id: int) -> dict:
    item = eval_report.get_run(run_id)
    if item is None:
        return JSONResponse(status_code=404, content={"error": f"run {run_id} 不存在"})
    return item


@app.post("/api/eval/run")
def eval_run(
    mode: str = Query(
        "v1", description="v1 免 key；llm 需 ANTHROPIC_API_KEY；product 跑分析一致性"
    )
) -> dict:
    """触发一次评测并落库，返回 run 详情。v1 / product 免 key 可随时跑。"""
    if mode == "v1":
        from evaluation.run_eval import run_v1_suite

        suite = run_v1_suite()
        suite["label"] = "v1 手写 SQL"
    elif mode == "llm":
        from evaluation.run_eval import run_llm_suite

        suite = run_llm_suite()
        if suite is None:
            return JSONResponse(
                status_code=400,
                content={"error": "未设置 ANTHROPIC_API_KEY，无法跑 LLM 评测"},
            )
        suite["label"] = f"v2 LLM（{suite['model']}）"
    elif mode == "product":
        from evaluation.product_cases import run_product_suite

        suite = run_product_suite()
    else:
        return JSONResponse(status_code=400, content={"error": "mode 只能是 v1 / llm / product"})

    run_id = eval_report.record_run(suite)
    return {"run_id": run_id, **eval_report.get_run(run_id)}


# ---- 前端页面 ----
if FRONTEND_DIR.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIR), name="assets")

# 产品工作台（高保真可点击原型，也是实际使用界面）
if PRODUCT_DIR.exists():
    app.mount("/product", StaticFiles(directory=PRODUCT_DIR, html=True), name="product")


@app.get("/", include_in_schema=False)
def index():
    if PRODUCT_DIR.exists():
        return RedirectResponse("/product/")
    return FileResponse(FRONTEND_DIR / "sql_agent.html")


@app.get("/legacy/sql-agent", include_in_schema=False)
def legacy_sql_agent() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "sql_agent.html")


@app.get("/ecommerce", include_in_schema=False)
def ecommerce_page() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "ecommerce.html")


@app.get("/business", include_in_schema=False)
def business_page() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "business.html")
```


### `backend/database/connection.py`

- 行数：73 ｜ 大小：2661 bytes ｜ 语言：python

```python
from __future__ import annotations

import os
import sqlite3
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
SCHEMA_PATH = Path(__file__).resolve().parent / "schema.sql"
# 测试可通过 DI_DB_PATH 指向独立临时库，避免 pytest 写入开发库/评测工作台。
DB_PATH = Path(
    os.environ.get("DI_DB_PATH", str(ROOT_DIR / "data" / "processed" / "life_platform.db"))
)


def get_connection() -> sqlite3.Connection:
    """返回一个 row_factory=Row 且开启外键约束的 sqlite3 连接。调用方负责 close。"""
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    # 外键只在连接级开启：核心底座声明了外键，就必须真的约束住，
    # 否则「订单→用户」「支付→订单」的引用完整性只是文档里的说法。
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def table_exists(conn: sqlite3.Connection, table: str) -> bool:
    row = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name=?", (table,)
    ).fetchone()
    return row is not None


def table_row_count(conn: sqlite3.Connection, table: str) -> int:
    return int(conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])


def init_db() -> dict[str, int]:
    """建表 + 迁移 + 灌数（幂等：已有数据则跳过重灌）。返回各层行数统计。"""
    from backend.database.migrate import migrate
    from backend.database.seed import seed_daily_metrics
    from backend.database.seed_core import ensure_core_data
    from backend.database.seed_ecommerce import ensure_ecommerce_data

    conn = get_connection()
    try:
        with SCHEMA_PATH.open("r", encoding="utf-8") as f:
            conn.executescript(f.read())
        conn.commit()

        # 原地迁移：改名归档电商表、建核心表、把 user_orders 变成兼容视图。
        # 不换库、不丢数据，重复执行安全。
        migration = migrate(conn)

        need_seed = (
            not table_exists(conn, "daily_metrics")
            or table_row_count(conn, "daily_metrics") == 0
        )
        inserted = 0
        if need_seed:
            inserted = seed_daily_metrics(conn)
            conn.commit()

        core = ensure_core_data()
        ecommerce = ensure_ecommerce_data()
        return {
            "rows": table_row_count(conn, "daily_metrics"),
            "inserted": inserted,
            "business": core,
            "ecommerce": ecommerce,
            "migrated": int(migration.get("migrated_orders") or 0),
        }
    finally:
        conn.close()
```


### `backend/tools/__init__.py`

- 行数：0 ｜ 大小：0 bytes ｜ 语言：python

```python

```


### `backend/tools/sql_executor.py`

- 行数：106 ｜ 大小：3572 bytes ｜ 语言：python

```python
from __future__ import annotations

import sqlite3
import time
from dataclasses import dataclass, field
from typing import Any

from backend.database.connection import get_connection
from backend.validators.sql_validator import validate_sql

# 只读安全基线由 validators.sql_validator 统一判定（语法 / 范围 / 表授权）。
# 这里保留 UnsafeQueryError，保证所有调用方的异常契约不变。

# 资源上限：防止 LLM 生成的查询拖垮进程、全量结果撑爆上下文。
DEFAULT_MAX_ROWS = 200
DEFAULT_TIMEOUT_SECONDS = 5.0
_PROGRESS_EVERY_N_OPS = 10_000  # 每执行这么多条 SQLite VM 指令检查一次超时


class UnsafeQueryError(ValueError):
    """当 SQL 不是只读 SELECT 时抛出。"""


class QueryTimeoutError(RuntimeError):
    """当查询超过时间上限被中断时抛出。"""


@dataclass
class QueryResult:
    """一次查询的完整结果：行数据 + 截断标记 + 耗时。"""

    rows: list[dict[str, Any]] = field(default_factory=list)
    truncated: bool = False
    elapsed_ms: float = 0.0


def run_query(
    sql: str,
    params: tuple[Any, ...] = (),
    max_rows: int = DEFAULT_MAX_ROWS,
    timeout_seconds: float = DEFAULT_TIMEOUT_SECONDS,
) -> QueryResult:
    """在 SQLite 上执行只读 SELECT，带行数上限与超时保护。

    这是 SQL Agent 真正执行 SQL 的唯一入口——第一版手写 SQL 用它，
    第二版接 LLM 后，LLM 生成的 SQL 也走同一个函数。

    - max_rows：最多取回这么多行，超出则截断并置 truncated=True
      （截断信息会回喂给 LLM，提示它改用聚合或 LIMIT）
    - timeout_seconds：通过 progress_handler 中断长查询，抛 QueryTimeoutError
    """
    conn = get_connection()
    try:
        report = validate_sql(sql, conn=conn, strict_business=False)
    except Exception:
        conn.close()
        raise
    if not report.passed:
        conn.close()
        raise UnsafeQueryError(report.error_message())

    start = time.perf_counter()
    timed_out = False

    def _check_timeout() -> int:
        nonlocal timed_out
        if time.perf_counter() - start > timeout_seconds:
            timed_out = True
            return 1  # 非零 → SQLite 中断当前语句
        return 0

    conn.set_progress_handler(_check_timeout, _PROGRESS_EVERY_N_OPS)
    try:
        cursor = conn.execute(sql, params)
        fetched = cursor.fetchmany(max_rows + 1)
        truncated = len(fetched) > max_rows
        rows = [dict(row) for row in fetched[:max_rows]]
        return QueryResult(
            rows=rows,
            truncated=truncated,
            elapsed_ms=(time.perf_counter() - start) * 1000,
        )
    except sqlite3.OperationalError as e:
        if timed_out:
            raise QueryTimeoutError(
                f"查询超过 {timeout_seconds}s 被中断，请简化查询（加 WHERE / LIMIT / 聚合）。"
            ) from e
        raise
    finally:
        conn.set_progress_handler(None, 0)
        conn.close()


def execute_query(sql: str, params: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    """兼容入口：只要行数据。限额与超时保护同 run_query。"""
    return run_query(sql, params).rows


def get_schema() -> list[dict[str, Any]]:
    """返回 daily_metrics 表的列信息，供前端展示 / 未来 LLM 了解可查字段。"""
    conn = get_connection()
    try:
        rows = conn.execute("PRAGMA table_info(daily_metrics)").fetchall()
        return [dict(row) for row in rows]
    finally:
        conn.close()
```


### `backend/validators/__init__.py`

- 行数：35 ｜ 大小：732 bytes ｜ 语言：python

```python
from backend.validators.evidence_validator import (
    Claim,
    Evidence,
    EvidenceStore,
    EvidenceValidator,
    safe_eval_calculation,
    validate_report_evidence,
)
from backend.validators.result_validator import (
    ResultCheck,
    validate_analysis_result,
    validate_rows,
)
from backend.validators.sql_validator import (
    SQLValidationReport,
    ValidationIssue,
    mask_sql,
    validate_sql,
)

__all__ = [
    "Claim",
    "Evidence",
    "EvidenceStore",
    "EvidenceValidator",
    "ResultCheck",
    "SQLValidationReport",
    "ValidationIssue",
    "mask_sql",
    "safe_eval_calculation",
    "validate_analysis_result",
    "validate_report_evidence",
    "validate_rows",
    "validate_sql",
]
```


### `backend/validators/metric_bindings.py`

- 行数：81 ｜ 大小：3407 bytes ｜ 语言：python

```python
from __future__ import annotations

"""指标口径 ↔ SQL 字段的绑定表。

SQL 校验的第三层（业务语义）需要回答一个问题：用户问 GMV 时，这条 SQL
到底有没有按 GMV 的口径取数？

绑定从指标中心（metrics_catalog）的口径派生，但显式写在这里而不是塞进
指标定义里，原因有两个：
1. 口径定义是给人和 LLM 看的中文；字段绑定是给校验器看的机器规则，两者
   生命周期不同，混在一起会让指标中心越来越难读。
2. 同一指标可能有多种等价写法（daily_metrics.gmv / orders.total_amount），
   校验要允许多种正确写法，而不是把某一条 SQL 当成唯一答案。

规则里每个指标有两种约束：
- any_of：SQL 中至少出现一个字段/表名
- all_of：每个分组至少出现一个（用于比率类指标，如 CTR 必须同时有分子分母）
没有登记的指标不做业务语义校验。
"""

METRIC_SQL_RULES: dict[str, dict[str, tuple[tuple[str, ...], ...]]] = {
    "gmv": {"any_of": (("gmv", "total_amount"),)},
    "orders": {"any_of": (("orders", "order_id"),)},
    "impressions": {"any_of": (("impressions",),)},
    "clicks": {"any_of": (("clicks",),)},
    "ctr": {"all_of": (("clicks",), ("impressions",))},
    "order_cvr": {"all_of": (("orders", "order_id"), ("clicks",))},
    "aov": {"all_of": (("gmv", "total_amount"), ("orders", "order_id"))},
    "arpu": {"all_of": (("gmv", "total_amount"), ("user_id",))},
    "repurchase_rate": {"any_of": (("user_id", "order_id"),)},
    "active_users": {"any_of": (("user_id", "count(distinct"),)},
    "ab_lift": {"any_of": (("experiment_group", "variant", "experiment_assignments"),)},
    "shop_pareto": {"any_of": (("shop_id", "shops"),)},
    "task_completion_rate": {"any_of": (("product_events",),)},
    "sql_execution_success_rate": {"any_of": (("product_events",),)},
    "feedback_csat": {"any_of": (("product_feedback",),)},
    "report_success_rate": {"any_of": (("product_events", "reports"),)},
}

# 这些表数据量大，缺少时间过滤或 LIMIT 时给出查询范围预警（不阻断执行）。
SLOW_TABLES = frozenset(
    {
        "daily_metrics",
        "events",
        "sessions",
        "orders",
        "payments",
        "user_orders",
        "legacy_user_orders",
        "ec_orders",
        "ec_traffic",
    }
)

# 指标文字 → 允许出现在 SQL 中的字段/表。用于「问 A 却查 B」的拦截。
_METRIC_HINTS: dict[str, tuple[str, ...]] = {
    "gmv": ("gmv",),
    "orders": ("orders", "order_id"),
    "impressions": ("impressions",),
    "clicks": ("clicks",),
    "ctr": ("clicks", "impressions"),
    "order_cvr": ("orders", "clicks"),
    "aov": ("gmv", "total_amount", "orders"),
    "arpu": ("gmv", "total_amount", "user_id"),
    "active_users": ("user_id",),
    "repurchase_rate": ("user_id", "order_id"),
}


def rules_for(metric_key: str | None) -> dict[str, tuple[tuple[str, ...], ...]] | None:
    if not metric_key:
        return None
    return METRIC_SQL_RULES.get(metric_key)


def primary_metric_for_question(question: str) -> str | None:
    """问题命中的第一个指标（按指标中心的匹配得分）。用于业务语义校验。"""
    from backend.analysis.metrics_catalog import matched_metrics

    hits = matched_metrics(question, limit=1)
    return hits[0]["key"] if hits else None
```


### `backend/validators/sql_validator.py`

- 行数：348 ｜ 大小：12236 bytes ｜ 语言：python

```python
from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass, field
from typing import Any

from backend.database.connection import get_connection
from backend.validators.metric_bindings import (
    SLOW_TABLES,
    primary_metric_for_question,
    rules_for,
)

"""SQL 安全与口径校验（模块一 · 第一层到第三层）。

执行器里的正则是**最后一道防线**，不是唯一防线。这里把校验拆成三层，
每层都产出结构化 issue，既能阻断危险 SQL，也能作为 Trace / 评测的证据：

1. syntax   —— 只读、单语句、无危险关键字、表在授权清单内
2. scope    —— 大表无时间过滤、无 LIMIT、SELECT * 等范围风险（预警，不阻断）
3. semantics—— 用户问的指标与 SQL 实际取的字段是否一致（错误，阻断）

设计取舍：
- 判定结果不是布尔值，而是 issue 列表。上层可以把「为什么拒绝」原样回喂给
  LLM，让它修正 SQL，而不是只收到一句 "unsafe"。
- 字符串字面量和注释会先被掩码再分析，避免把 WHERE note = 'delete' 误判成写操作。
- 表清单从 sqlite_master 动态读取，上传表（u_*）自动获得授权，不需要维护白名单。
"""

# 写操作与 DDL：只允许 SELECT / WITH 开头，其余一律拒绝
_DANGEROUS = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|ATTACH|DETACH|PRAGMA|REPLACE|"
    r"VACUUM|REINDEX|TRUNCATE|GRANT|REVOKE)\b",
    re.IGNORECASE,
)
_READ_START = re.compile(r"^\s*(SELECT|WITH)\b", re.IGNORECASE)
_TABLE_REF = re.compile(
    r"\b(?:FROM|JOIN)\s+"
    r"(\"[^\"]+\"|`[^`]+`|[A-Za-z_][\w$]*)"
    r"(?:\s*\.\s*(\"[^\"]+\"|`[^`]+`|[A-Za-z_][\w$]*))?",
    re.IGNORECASE,
)
_CTE_NAME = re.compile(
    r"(?:\bWITH\s+(?:RECURSIVE\s+)?|,)\s*([A-Za-z_][\w$]*)"
    r"(?:\s*\([^)]*\))?\s+AS\s*\(",
    re.IGNORECASE,
)
_LIMIT = re.compile(r"\bLIMIT\s+\d+", re.IGNORECASE)
_AGGREGATE = re.compile(r"\b(COUNT|SUM|AVG|MIN|MAX|GROUP\s+BY)\b", re.IGNORECASE)
_SELECT_STAR = re.compile(r"\bSELECT\s+(?:DISTINCT\s+)?\*", re.IGNORECASE)
_TIME_FILTER = re.compile(
    r"\b(date|time|day|month|year|week|_at|_date|_time|strftime)\b", re.IGNORECASE
)
_INTERNAL_TABLES = frozenset({"_meta_tables", "sqlite_sequence"})


@dataclass
class ValidationIssue:
    layer: str  # syntax | scope | semantics
    code: str
    message: str
    severity: str = "error"  # error | warning

    def to_dict(self) -> dict[str, str]:
        return {
            "layer": self.layer,
            "code": self.code,
            "message": self.message,
            "severity": self.severity,
        }


@dataclass
class SQLValidationReport:
    sql: str
    issues: list[ValidationIssue] = field(default_factory=list)
    tables: list[str] = field(default_factory=list)
    metric: str | None = None

    @property
    def passed(self) -> bool:
        return not any(i.severity == "error" for i in self.issues)

    @property
    def errors(self) -> list[ValidationIssue]:
        return [i for i in self.issues if i.severity == "error"]

    @property
    def warnings(self) -> list[ValidationIssue]:
        return [i for i in self.issues if i.severity == "warning"]

    def error_message(self) -> str:
        return "；".join(f"[{i.layer}/{i.code}] {i.message}" for i in self.errors)

    def to_dict(self) -> dict[str, Any]:
        return {
            "passed": self.passed,
            "metric": self.metric,
            "tables": self.tables,
            "issues": [i.to_dict() for i in self.issues],
            "error_count": len(self.errors),
            "warning_count": len(self.warnings),
        }


def mask_sql(sql: str) -> str:
    """把字符串字面量与注释替换为空格，保留标识符（双引号/反引号）。

    这样 `WHERE note = 'delete'` 不会被当成 DELETE 语句，且位置不变，
    后续正则诊断给出的上下文仍然可读。
    """
    out = list(sql)
    i, n = 0, len(sql)
    while i < n:
        ch = sql[i]
        if ch == "'":
            j = i + 1
            while j < n:
                if sql[j] == "'":
                    if j + 1 < n and sql[j + 1] == "'":  # '' 转义
                        j += 2
                        continue
                    break
                j += 1
            for k in range(i, min(j + 1, n)):
                out[k] = " "
            i = j + 1
        elif ch == "-" and i + 1 < n and sql[i + 1] == "-":
            j = sql.find("\n", i)
            j = n if j == -1 else j
            for k in range(i, j):
                out[k] = " "
            i = j
        elif ch == "/" and i + 1 < n and sql[i + 1] == "*":
            j = sql.find("*/", i + 2)
            end = n if j == -1 else min(j + 2, n)
            for k in range(i, end):
                out[k] = " "
            i = end
        else:
            i += 1
    return "".join(out)


def _unquote(name: str) -> str:
    name = name.strip()
    if len(name) >= 2 and name[0] == name[-1] and name[0] in "\"`":
        return name[1:-1]
    return name


def extract_tables(sql: str, masked: str | None = None) -> list[str]:
    """从 SQL 中提取 FROM / JOIN 引用的表名（去掉别名与 schema 前缀）。"""
    masked = mask_sql(sql) if masked is None else masked
    names: list[str] = []
    for match in _TABLE_REF.finditer(masked):
        raw = match.group(2) or match.group(1)  # schema.table 取 table
        name = _unquote(raw)
        if name and name not in names:
            names.append(name)
    return names


def _available_tables(conn: sqlite3.Connection | None) -> set[str] | None:
    """返回数据库里真实存在的表/视图；无法连接时返回 None（跳过表授权检查）。

    调用方没传连接时主动开一个短连接：表授权是硬约束，不能因为调用方
    忘了传连接就被静默跳过（LLM Agent 直接调用校验器时正是这种情况）。
    """
    owned = False
    if conn is None:
        try:
            conn = get_connection()
            owned = True
        except Exception:  # noqa: BLE001 - 数据库不可用时退回其余两层校验
            return None
    try:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type IN ('table', 'view')"
        ).fetchall()
        return {r[0] for r in rows}
    except sqlite3.Error:
        return None
    finally:
        if owned:
            conn.close()


def _contains_token(text: str, token: str) -> bool:
    token = token.lower()
    if re.fullmatch(r"[a-z_][\w$]*", token):
        return re.search(rf"(?<![a-z0-9_]){re.escape(token)}(?![a-z0-9_])", text) is not None
    return token in text


def validate_sql(
    sql: str,
    *,
    question: str | None = None,
    metric_key: str | None = None,
    conn: sqlite3.Connection | None = None,
    strict_business: bool = True,
) -> SQLValidationReport:
    """执行三层校验。strict_business=False 时只做前两层（供执行器底座调用）。"""
    sql = (sql or "").strip()
    report = SQLValidationReport(sql=sql)
    masked = mask_sql(sql)
    normalized = re.sub(r"\s+", " ", masked.lower())

    if not sql:
        report.issues.append(ValidationIssue("syntax", "empty_sql", "SQL 为空"))
        return report

    if not _READ_START.search(masked):
        report.issues.append(
            ValidationIssue("syntax", "not_select", "只允许 SELECT / WITH 查询")
        )
        return report  # 结构不合法时不再做后续分析

    if _DANGEROUS.search(masked):
        hit = _DANGEROUS.search(masked)
        report.issues.append(
            ValidationIssue(
                "syntax",
                "write_operation",
                f"检测到写操作或 DDL 关键字 {hit.group(0).upper()}，只允许只读查询",
            )
        )

    # 多语句：去掉末尾分号后仍出现分号，说明一次提交了多条语句
    body = normalized.strip()
    body = body[:-1].rstrip() if body.endswith(";") else body
    if ";" in body:
        report.issues.append(
            ValidationIssue("syntax", "multiple_statements", "一次只允许执行一条 SELECT 语句")
        )

    tables = extract_tables(sql, masked)
    report.tables = tables
    cte_names = {m.group(1).lower() for m in _CTE_NAME.finditer(masked)}
    allowed = _available_tables(conn)
    if allowed is not None:
        unknown = [
            t
            for t in tables
            if t.lower() not in {a.lower() for a in allowed}
            and t.lower() not in cte_names
            and t.lower() not in _INTERNAL_TABLES
        ]
        if unknown:
            report.issues.append(
                ValidationIssue(
                    "syntax",
                    "unauthorized_table",
                    f"表不在可查询清单内：{', '.join(unknown)}",
                )
            )
        internal = [t for t in tables if t.lower() in _INTERNAL_TABLES]
        if internal:
            report.issues.append(
                ValidationIssue(
                    "syntax", "internal_table", f"内部表不允许直接查询：{', '.join(internal)}"
                )
            )

    # ---- 第二层：查询范围 ----
    if _SELECT_STAR.search(masked):
        report.issues.append(
            ValidationIssue(
                "scope",
                "select_star",
                "使用了 SELECT *，建议只取需要的列，减少传输与误读",
                severity="warning",
            )
        )
    slow_hits = [t for t in tables if t.lower() in SLOW_TABLES]
    has_limit = bool(_LIMIT.search(masked))
    has_time_filter = bool(_TIME_FILTER.search(masked)) and bool(
        re.search(r"\bWHERE\b", masked, re.IGNORECASE)
    )
    if slow_hits and not has_limit and not has_time_filter:
        report.issues.append(
            ValidationIssue(
                "scope",
                "missing_time_filter",
                f"查询大表 {', '.join(slow_hits)} 时缺少时间过滤或 LIMIT，可能扫描全表",
                severity="warning",
            )
        )
    if not _AGGREGATE.search(masked) and not has_limit:
        report.issues.append(
            ValidationIssue(
                "scope",
                "missing_limit",
                "明细查询未使用聚合或 LIMIT，结果可能被行数上限截断",
                severity="warning",
            )
        )

    # ---- 第三层：业务语义 ----
    if strict_business:
        metric = metric_key or (primary_metric_for_question(question) if question else None)
        report.metric = metric
        rules = rules_for(metric)
        if rules:
            any_of = rules.get("any_of")
            all_of = rules.get("all_of")
            ok = True
            missing: list[str] = []
            if any_of:
                ok = any(any(_contains_token(normalized, t) for t in group) for group in any_of)
                if not ok:
                    missing = [t for group in any_of for t in group]
            if ok and all_of:
                for group in all_of:
                    if not any(_contains_token(normalized, t) for t in group):
                        ok = False
                        missing.append(" / ".join(group))
            if not ok:
                report.issues.append(
                    ValidationIssue(
                        "semantics",
                        "metric_mismatch",
                        f"SQL 未按指标「{metric}」的口径取数字段，"
                        f"期望出现：{', '.join(dict.fromkeys(missing))}",
                    )
                )

    return report


def assert_safe(
    sql: str,
    *,
    conn: sqlite3.Connection | None = None,
    question: str | None = None,
    metric_key: str | None = None,
) -> SQLValidationReport:
    """校验并抛出不安全异常；供执行器 / Agent 在真正执行前调用。"""
    from backend.tools.sql_executor import UnsafeQueryError

    report = validate_sql(
        sql, conn=conn, question=question, metric_key=metric_key, strict_business=False
    )
    if not report.passed:
        raise UnsafeQueryError(report.error_message())
    return report
```


### `backend/validators/result_validator.py`

- 行数：345 ｜ 大小：11603 bytes ｜ 语言：python

```python
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

"""结果质量校验（模块一 · 第三道关）。

SQL 执行成功 ≠ 分析结果可信。这里检查「数据本身是否说得通」：

- 空结果 / 大量 NULL：结论没有数据基础
- 数值越界：GMV 为负、比率 > 100%、p 值不在 [0,1]
- 业务约束：漏斗下一层不能多于上一层、贡献度之和必须等于总变化、
  分群占比必须加总为 1

校验器不修改结果，只产出结构化 checks。API 层把它附加到响应的
reliability 字段，前端可以选择展示「可信 / 需复核」，而不是悄悄吞掉问题。
"""

_CHECK_ORDER = {"error": 2, "warning": 1}


@dataclass
class ResultCheck:
    name: str
    passed: bool
    message: str
    severity: str = "error"  # error | warning
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "passed": self.passed,
            "severity": self.severity,
            "message": self.message,
            "details": self.details,
        }


def _report(checks: list[ResultCheck]) -> dict[str, Any]:
    errors = [c for c in checks if not c.passed and c.severity == "error"]
    warnings = [c for c in checks if not c.passed and c.severity == "warning"]
    return {
        "passed": not errors,
        "checks": [c.to_dict() for c in checks],
        "error_count": len(errors),
        "warning_count": len(warnings),
    }


def _numbers(rows: list[dict[str, Any]]) -> list[tuple[str, float]]:
    out: list[tuple[str, float]] = []
    for row in rows:
        for key, value in row.items():
            if isinstance(value, bool):
                continue
            if isinstance(value, (int, float)):
                out.append((str(key), float(value)))
    return out


_RATIO_KEYS = (
    "rate",
    "share",
    "cvr",
    "ctr",
    "p_value",
    "rate_from_prev",
    "relative_lift",
)


def _is_ratio_key(key: str) -> bool:
    lowered = key.lower()
    return any(lowered == k or lowered.endswith(f"_{k}") for k in _RATIO_KEYS)


def validate_rows(
    rows: list[dict[str, Any]],
    *,
    metric_key: str | None = None,
    metric_unit: str | None = None,
    truncated: bool = False,
) -> dict[str, Any]:
    """校验一次 SQL 结果集。"""
    checks: list[ResultCheck] = []

    checks.append(
        ResultCheck(
            name="non_empty",
            passed=bool(rows),
            message="结果集非空" if rows else "查询返回 0 行，无法支撑结论",
            severity="error",
            details={"row_count": len(rows)},
        )
    )
    if not rows:
        return _report(checks)

    numbers = _numbers(rows)
    total_cells = sum(len(r) for r in rows)
    null_cells = sum(1 for r in rows for v in r.values() if v is None)
    null_ratio = null_cells / total_cells if total_cells else 0.0
    checks.append(
        ResultCheck(
            name="null_ratio",
            passed=null_ratio <= 0.5,
            message=(
                f"NULL 占比 {null_ratio:.1%}"
                if null_ratio <= 0.5
                else f"NULL 占比过高（{null_ratio:.1%}），结果可能不可用"
            ),
            severity="error" if null_ratio > 0.8 else "warning",
            details={"null_cells": null_cells, "total_cells": total_cells},
        )
    )

    negative = [(k, v) for k, v in numbers if v < 0]
    non_negative_metric = metric_key in {
        "gmv",
        "orders",
        "impressions",
        "clicks",
        "active_users",
    }
    checks.append(
        ResultCheck(
            name="non_negative",
            passed=not (negative and non_negative_metric),
            message=(
                "指标值均为非负"
                if not (negative and non_negative_metric)
                else f"指标 {metric_key} 出现负值：{negative[:3]}"
            ),
            severity="error",
            details={"negatives": negative[:5]} if negative else {},
        )
    )

    out_of_range = []
    for key, value in numbers:
        if _is_ratio_key(key):
            # 比率允许 0-1（小数口径）；字段名明确是百分数时允许 0-100
            upper = 100.0 if _percent_like(key) else 1.0
            if value < 0 or value > upper:
                out_of_range.append((key, value))
        elif metric_unit == "%" and (value < 0 or value > 100):
            out_of_range.append((key, value))
    checks.append(
        ResultCheck(
            name="ratio_range",
            passed=not out_of_range,
            message=(
                "比率字段在合理区间"
                if not out_of_range
                else f"比率字段越界：{out_of_range[:3]}"
            ),
            severity="error",
            details={"values": out_of_range[:5]} if out_of_range else {},
        )
    )

    checks.append(
        ResultCheck(
            name="not_truncated",
            passed=not truncated,
            message="结果未截断" if not truncated else "结果超过行数上限已截断，结论需改用聚合",
            severity="warning",
            details={"truncated": truncated},
        )
    )
    return _report(checks)


def _percent_like(key: str) -> bool:
    lowered = key.lower()
    return any(lowered.endswith(s) for s in ("_pct", "_percent", "_rate_pct"))


def _is_close(a: float, b: float, tol: float = 1e-6) -> bool:
    scale = max(abs(a), abs(b), 1.0)
    return abs(a - b) <= tol * scale


def _check_ratio_fields(value: Any, path: str = "") -> list[tuple[str, float]]:
    """递归找出明显越界（<0 或 >1 且不是百分数）的比率字段。"""
    bad: list[tuple[str, float]] = []
    if isinstance(value, dict):
        for key, item in value.items():
            child = f"{path}.{key}" if path else str(key)
            if isinstance(item, (int, float)) and not isinstance(item, bool):
                if _is_ratio_key(str(key)) and (item < 0 or item > 1):
                    # p 值与 relative 允许的区间不同，单独判断
                    if not _is_p_value_key(str(key)):
                        bad.append((child, float(item)))
            else:
                bad.extend(_check_ratio_fields(item, child))
    elif isinstance(value, list):
        for i, item in enumerate(value):
            bad.extend(_check_ratio_fields(item, f"{path}[{i}]"))
    return bad


def _is_p_value_key(key: str) -> bool:
    return "p_value" in key.lower()


def _check_funnel(result: dict[str, Any]) -> list[ResultCheck]:
    stages = result.get("stages") or []
    values = [float(s.get("value") or 0) for s in stages]
    monotonic = all(a >= b for a, b in zip(values, values[1:]))
    return [
        ResultCheck(
            name="funnel_monotonic",
            passed=monotonic,
            message="漏斗各层人数单调不增" if monotonic else "漏斗出现下一层人数多于上一层",
            severity="error",
            details={"values": values},
        )
    ]


def _check_contribution(result: dict[str, Any]) -> list[ResultCheck]:
    checks: list[ResultCheck] = []
    change = result.get("change") or {}
    if isinstance(change, dict) and "absolute" in change:
        total = float(change.get("absolute") or 0)
        for key in ("city_contributions", "category_contributions"):
            items = result.get(key) or []
            if not items:
                continue
            summed = sum(float(i.get("change") or 0) for i in items)
            ok = _is_close(summed, total)
            checks.append(
                ResultCheck(
                    name=f"contribution_conservation:{key}",
                    passed=ok,
                    message=(
                        f"{key} 贡献额之和 = 总变化"
                        if ok
                        else f"{key} 贡献额之和 {summed:.4f} ≠ 总变化 {total:.4f}"
                    ),
                    severity="error",
                    details={"sum": summed, "total": total},
                )
            )
    elif "total_change" in result:
        total = float(result.get("total_change") or 0)
        rows = result.get("rows") or []
        summed = sum(float(r.get("change") or 0) for r in rows)
        checks.append(
            ResultCheck(
                name="contribution_conservation",
                passed=_is_close(summed, total),
                message=(
                    "各维度变化之和 = 总变化"
                    if _is_close(summed, total)
                    else f"各维度变化之和 {summed:.4f} ≠ 总变化 {total:.4f}"
                ),
                severity="error",
                details={"sum": summed, "total": total},
            )
        )
    return checks


def _check_experiment(result: dict[str, Any]) -> list[ResultCheck]:
    checks: list[ResultCheck] = []
    stat = result.get("statistical_test") or {}
    p = stat.get("p_value")
    if isinstance(p, (int, float)):
        checks.append(
            ResultCheck(
                name="p_value_range",
                passed=0.0 <= float(p) <= 1.0,
                message=f"p 值 {p} 在 [0,1] 内" if 0 <= p <= 1 else f"p 值越界：{p}",
                severity="error",
            )
        )
    srm = result.get("srm") or {}
    sp = srm.get("p_value")
    if isinstance(sp, (int, float)):
        checks.append(
            ResultCheck(
                name="srm_p_value_range",
                passed=0.0 <= float(sp) <= 1.0,
                message="SRM p 值在 [0,1] 内",
                severity="error",
            )
        )
    return checks


def _check_segments(result: dict[str, Any]) -> list[ResultCheck]:
    checks: list[ResultCheck] = []
    segments = result.get("segments") or []
    shares = [s.get("gmv_share") for s in segments if isinstance(s, dict)]
    shares = [float(s) for s in shares if isinstance(s, (int, float))]
    if shares:
        total = sum(shares)
        checks.append(
            ResultCheck(
                name="segment_share_sum",
                passed=_is_close(total, 1.0, tol=1e-3),
                message=(
                    "分层占比加总为 100%"
                    if _is_close(total, 1.0, tol=1e-3)
                    else f"分层占比加总为 {total:.4f}，不等于 1"
                ),
                severity="error",
            )
        )
    return checks


def validate_analysis_result(kind: str, result: dict[str, Any]) -> dict[str, Any]:
    """按分析类型做业务约束校验；未知类型只做通用比率区间检查。"""
    checks: list[ResultCheck] = []
    bad_ratios = _check_ratio_fields(result)
    checks.append(
        ResultCheck(
            name="ratio_fields_range",
            passed=not bad_ratios,
            message=(
                "比率字段均在合理范围"
                if not bad_ratios
                else f"比率字段越界：{bad_ratios[:3]}"
            ),
            severity="error",
            details={"values": bad_ratios[:5]} if bad_ratios else {},
        )
    )

    if kind == "funnel":
        checks.extend(_check_funnel(result))
    elif kind in {"anomaly", "dimension"}:
        checks.extend(_check_contribution(result))
    elif kind == "ab_experiment":
        checks.extend(_check_experiment(result))
    elif kind == "segmentation":
        checks.extend(_check_segments(result))
    else:
        checks.extend(_check_contribution(result))

    return _report(checks)
```


### `backend/validators/evidence_validator.py`

- 行数：372 ｜ 大小：14055 bytes ｜ 语言：python

```python
from __future__ import annotations

import ast
import re
from dataclasses import dataclass, field
from typing import Any

"""结论证据校验（模块一 · 可信度的最后一关）。

普通 LLM 数据分析 Demo 的典型问题是：结论写得很像真的，但没有任何一条
结论能对应到某次查询。这里把「结论」和「证据」做成两个显式实体：

    Evidence（一次真实查询的结果摘要）
        ▲ evidence_ids
    Claim（报告/回答中的一条结论）

校验规则：
1. 每条 claim 必须绑定至少一个证据；
2. 绑定的证据必须真实存在（不能引用不存在的 query_001）；
3. claim 里声明的数值变化必须能被计算复现（observed / baseline / calculation）；
4. 证据里的观测值必须与 claim 引用的一致（容差内）。

没有通过校验的 claim 不会被删除或改写，而是标记 verified=False 并给出原因——
让「不可信」可见，比假装可信更重要。
"""

_NUMBER = re.compile(r"-?\d[\d,]*(?:\.\d+)?")
_PERCENT = re.compile(r"(-?\d[\d,]*(?:\.\d+)?)\s*%")
_CLAIM_SPLIT = re.compile(r"[。！？!?；;\n]+")


@dataclass
class Evidence:
    evidence_id: str
    query: str = ""
    result_summary: str = ""
    observed_value: float | None = None
    baseline_value: float | None = None
    row_count: int = 0
    numbers: list[float] = field(default_factory=list)
    step_id: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "evidence_id": self.evidence_id,
            "query": self.query,
            "result_summary": self.result_summary,
            "observed_value": self.observed_value,
            "baseline_value": self.baseline_value,
            "row_count": self.row_count,
            "step_id": self.step_id,
        }


@dataclass
class Claim:
    claim_id: str
    text: str
    evidence_ids: list[str] = field(default_factory=list)
    metric: str | None = None
    observed_value: float | None = None
    baseline_value: float | None = None
    calculation: str | None = None
    verified: bool = False
    reasons: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "claim_id": self.claim_id,
            "claim": self.text,
            "evidence_ids": self.evidence_ids,
            "metric": self.metric,
            "observed_value": self.observed_value,
            "baseline_value": self.baseline_value,
            "calculation": self.calculation,
            "verified": self.verified,
            "reasons": self.reasons,
        }


class EvidenceStore:
    """一次分析任务内的证据集合（不落库；模块二再持久化到 agent_evidence）。"""

    def __init__(self) -> None:
        self._items: dict[str, Evidence] = {}

    def add(
        self,
        *,
        query: str,
        rows: list[dict[str, Any]] | None = None,
        result_summary: str = "",
        observed_value: float | None = None,
        baseline_value: float | None = None,
        step_id: int | None = None,
        evidence_id: str | None = None,
    ) -> Evidence:
        eid = evidence_id or f"EV-{len(self._items) + 1:03d}"
        numbers: list[float] = []
        for row in rows or []:
            for value in row.values():
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    numbers.append(float(value))
        evidence = Evidence(
            evidence_id=eid,
            query=query,
            result_summary=result_summary or (f"返回 {len(rows or [])} 行" if rows else ""),
            observed_value=observed_value,
            baseline_value=baseline_value,
            row_count=len(rows or []),
            numbers=numbers,
            step_id=step_id,
        )
        self._items[eid] = evidence
        return evidence

    def get(self, evidence_id: str) -> Evidence | None:
        return self._items.get(evidence_id)

    def all(self) -> list[Evidence]:
        return list(self._items.values())

    def __len__(self) -> int:
        return len(self._items)

    def to_dict(self) -> dict[str, Any]:
        return {"count": len(self._items), "items": [e.to_dict() for e in self._items.values()]}


def safe_eval_calculation(expression: str) -> float | None:
    """只允许数值常量的四则运算 / 乘方，拒绝变量、函数调用与属性访问。"""
    try:
        tree = ast.parse(str(expression).strip(), mode="eval")
    except SyntaxError:
        return None

    def _ev(node: ast.AST) -> float:
        if isinstance(node, ast.Expression):
            return _ev(node.body)
        if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
            return float(node.value)
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            value = _ev(node.operand)
            return -value if isinstance(node.op, ast.USub) else value
        if isinstance(node, ast.BinOp) and isinstance(
            node.op, (ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow)
        ):
            left, right = _ev(node.left), _ev(node.right)
            if isinstance(node.op, ast.Add):
                return left + right
            if isinstance(node.op, ast.Sub):
                return left - right
            if isinstance(node.op, ast.Mult):
                return left * right
            if isinstance(node.op, ast.Div):
                return left / right
            return left**right
        raise ValueError("不支持的表达式")

    try:
        return _ev(tree)
    except (ValueError, ZeroDivisionError, OverflowError):
        return None


def _numbers(text: str) -> list[float]:
    out: list[float] = []
    for match in _NUMBER.finditer(text or ""):
        try:
            out.append(float(match.group(0).replace(",", "")))
        except ValueError:
            continue
    return out


def _percent(text: str) -> float | None:
    match = _PERCENT.search(text or "")
    if not match:
        return None
    try:
        return float(match.group(1).replace(",", ""))
    except ValueError:
        return None


def _close(a: float, b: float, *, rel_tol: float = 0.01, abs_tol: float = 0.01) -> bool:
    return abs(a - b) <= max(abs_tol, rel_tol * max(abs(a), abs(b)))


_NEGATIVE_WORDS = ("下降", "减少", "下滑", "降低", "负增长", "拖累")
_POSITIVE_WORDS = ("增长", "上升", "提升", "增加", "上涨")


def _direction_ok(text: str, actual_pct: float) -> bool:
    """「下降 -12%」在中文里说得通，「下降 +12%」则是结论与证据方向相反。"""
    if any(w in text for w in _NEGATIVE_WORDS) and actual_pct > 0:
        return False
    if any(w in text for w in _POSITIVE_WORDS) and actual_pct < 0:
        return False
    return True


def _matches_evidence(value: float, numbers: list[float]) -> bool:
    """结论写 41.2% / 0.412 两种口径，都应该能对上证据里的比率。"""
    for candidate in (value, value / 100.0, value * 100.0):
        if any(_close(candidate, n) for n in numbers):
            return True
    return False


class EvidenceValidator:
    def __init__(self, store: EvidenceStore | None = None) -> None:
        # 注意：不能用 `store or EvidenceStore()`——EvidenceStore 定义了 __len__，
        # 空集合是 falsy，会把调用方传入的空 store 替换掉，导致后续证据绑定全部失败。
        self.store = store if store is not None else EvidenceStore()
        self._claim_seq = 0

    def new_claim(
        self,
        text: str,
        *,
        evidence_ids: list[str] | None = None,
        metric: str | None = None,
        observed_value: float | None = None,
        baseline_value: float | None = None,
        calculation: str | None = None,
    ) -> Claim:
        self._claim_seq += 1
        return Claim(
            claim_id=f"CL-{self._claim_seq:03d}",
            text=text,
            evidence_ids=list(evidence_ids or []),
            metric=metric,
            observed_value=observed_value,
            baseline_value=baseline_value,
            calculation=calculation,
        )

    def verify_claim(self, claim: Claim) -> Claim:
        reasons: list[str] = list(claim.reasons)

        if not claim.evidence_ids:
            reasons.append("结论未绑定任何数据证据")
        missing = [eid for eid in claim.evidence_ids if self.store.get(eid) is None]
        if missing:
            reasons.append(f"引用了不存在的证据：{', '.join(missing)}")

        evidence_objs = [self.store.get(eid) for eid in claim.evidence_ids]
        evidence_objs = [e for e in evidence_objs if e is not None]

        # 无 observed/baseline 时，至少要求结论里的数字能在证据结果中找到
        if (
            claim.observed_value is None
            and evidence_objs
            and any(ev.numbers for ev in evidence_objs)
        ):
            significant = [
                n
                for n in _numbers(claim.text)
                if abs(n) >= 100 or "%" in claim.text or "¥" in claim.text
            ]
            if significant and not any(
                _matches_evidence(n, ev.numbers) for n in significant for ev in evidence_objs
            ):
                reasons.append("结论中的数值未能在绑定证据中找到")

        # 数值一致性：能否用 observed / baseline / calculation 复现结论
        if claim.observed_value is not None and claim.baseline_value is not None:
            if claim.baseline_value == 0:
                reasons.append("基线为 0，无法计算相对变化")
            else:
                computed = None
                if claim.calculation:
                    computed = safe_eval_calculation(claim.calculation)
                    if computed is None:
                        reasons.append("计算式无法解析，不能复核结论")
                if computed is None:
                    computed = (claim.observed_value - claim.baseline_value) / claim.baseline_value
                claimed_pct = _percent(claim.text)
                if claimed_pct is not None and computed is not None:
                    actual_pct = computed * 100
                    magnitude_ok = _close(abs(actual_pct), abs(claimed_pct), rel_tol=0.01, abs_tol=0.6)
                    if not magnitude_ok or not _direction_ok(claim.text, actual_pct):
                        reasons.append(
                            f"结论声称 {claimed_pct:g}%，按证据计算为 {actual_pct:.2f}%"
                        )

            # 证据记录里的观测值也要对得上
            for ev in evidence_objs:
                if ev.observed_value is not None and not _close(
                    ev.observed_value, claim.observed_value, rel_tol=0.001, abs_tol=0.5
                ):
                    reasons.append(
                        f"证据 {ev.evidence_id} 观测值 {ev.observed_value:g} "
                        f"与结论 {claim.observed_value:g} 不一致"
                    )
                    break

        claim.reasons = reasons
        claim.verified = not reasons
        return claim

    def verify_claims(self, claims: list[Claim]) -> dict[str, Any]:
        verified = [self.verify_claim(c) for c in claims]
        total = len(verified)
        passed = sum(1 for c in verified if c.verified)
        return {
            "passed": total == 0 or passed == total,
            "total": total,
            "verified": passed,
            "unverified": total - passed,
            "verified_rate": round(passed / total, 4) if total else 0.0,
            "claims": [c.to_dict() for c in verified],
        }

    def claims_from_text(
        self,
        text: str,
        *,
        metric: str | None = None,
        evidence_ids: list[str] | None = None,
    ) -> dict[str, Any]:
        """从自然语言回答中抽取「带数字的结论句」，再逐条对照证据。

        这是启发式兜底：LLM 没有按结构化格式提交 claims 时使用。
        它不验证语义是否正确，只回答「这句话里的数字有没有出现在真实结果里」，
        因此未通过的 claim 会明确标注 needs_review，而不是被当成事实。
        """
        all_ids = evidence_ids or [e.evidence_id for e in self.store.all()]
        claims: list[Claim] = []
        for sentence in _CLAIM_SPLIT.split(text or ""):
            sentence = sentence.strip()
            if not sentence:
                continue
            nums = _numbers(sentence)
            # 过滤“最近 7 天”“2026 年”等非结论数字：只保留金额 / 小数 / 百分数
            significant = [
                n
                for n in nums
                if abs(n) >= 100 or "." in sentence or "%" in sentence or "¥" in sentence
            ]
            if not significant:
                continue
            matched: list[str] = []
            for ev in self.store.all():
                if any(_close(n, v) for n in significant for v in ev.numbers):
                    matched.append(ev.evidence_id)
            claim = self.new_claim(
                sentence,
                evidence_ids=matched or all_ids,
                metric=metric,
            )
            if not matched:
                claim.reasons.append("结论中的数值未能在本次查询结果中找到")
            claim.verified = bool(matched)
            claims.append(claim)
        total = len(claims)
        passed = sum(1 for c in claims if c.verified)
        return {
            "passed": total == 0 or passed == total,
            "total": total,
            "verified": passed,
            "unverified": total - passed,
            "verified_rate": round(passed / total, 4) if total else 0.0,
            "claims": [c.to_dict() for c in claims],
        }


def validate_report_evidence(
    claims: list[Claim], store: EvidenceStore
) -> dict[str, Any]:
    return EvidenceValidator(store).verify_claims(claims)
```


### `backend/optimization/__init__.py`

- 行数：12 ｜ 大小：341 bytes ｜ 语言：python

```python
from backend.optimization import cache_manager, context_manager, cost_tracker, prompt_compressor, router
from backend.optimization.model_pricing import PricingConfig, estimate_cost

__all__ = [
    "PricingConfig",
    "cache_manager",
    "context_manager",
    "cost_tracker",
    "estimate_cost",
    "prompt_compressor",
    "router",
]
```


### `backend/optimization/model_pricing.py`

- 行数：159 ｜ 大小：5153 bytes ｜ 语言：python

```python
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

"""模型价格配置与成本估算（模块三 · 3.1）。

成本数字必须可追溯：
- 价格写在配置文件里，而不是散落在代码常量中；
- 每条价格带 source 与 effective_date；
- 明确标注 demo（演示价格），避免把示例数字当成供应商真实报价；
- 找不到价格时返回 cost=None，而不是用默认值悄悄算一个数字。

配置文件默认 `config/model_pricing.json`，可用环境变量 DI_MODEL_PRICING 覆盖。
"""

ROOT_DIR = Path(__file__).resolve().parents[2]
DEFAULT_CONFIG_PATH = ROOT_DIR / "config" / "model_pricing.json"


@dataclass
class PriceEntry:
    input: float | None
    output: float | None
    cache_read: float | None = None
    source: str = "unknown"
    demo: bool = False
    effective_date: str | None = None

    @property
    def complete(self) -> bool:
        return self.input is not None and self.output is not None

    def to_dict(self) -> dict[str, Any]:
        return {
            "input": self.input,
            "output": self.output,
            "cache_read": self.cache_read,
            "source": self.source,
            "demo": self.demo,
            "effective_date": self.effective_date,
        }


@dataclass
class PricingConfig:
    currency: str
    unit: str
    effective_date: str | None
    note: str
    models: dict[str, PriceEntry]
    default: PriceEntry | None
    path: str

    @classmethod
    def load(cls, path: str | Path | None = None) -> "PricingConfig":
        config_path = Path(
            path or os.environ.get("DI_MODEL_PRICING") or DEFAULT_CONFIG_PATH
        )
        if not config_path.exists():
            return cls(
                currency="USD",
                unit="per_1m_tokens",
                effective_date=None,
                note="未找到价格配置文件；成本显示为未知。",
                models={},
                default=None,
                path=str(config_path),
            )
        raw = json.loads(config_path.read_text(encoding="utf-8"))
        models = {
            str(name): _entry(data, raw.get("effective_date"))
            for name, data in (raw.get("models") or {}).items()
        }
        default = _entry(raw["default"], raw.get("effective_date")) if raw.get("default") else None
        return cls(
            currency=raw.get("currency", "USD"),
            unit=raw.get("unit", "per_1m_tokens"),
            effective_date=raw.get("effective_date"),
            note=raw.get("note", ""),
            models=models,
            default=default,
            path=str(config_path),
        )

    def price_for(self, model: str | None) -> PriceEntry | None:
        if model and model in self.models:
            return self.models[model]
        if model:
            # 中转常带后缀（如 claude-opus-5-20260101），按最长前缀匹配
            for name in sorted(self.models, key=len, reverse=True):
                if model.startswith(name):
                    return self.models[name]
        return self.default

    def estimate(
        self,
        model: str | None,
        input_tokens: int,
        output_tokens: int,
        cache_read_tokens: int = 0,
    ) -> dict[str, Any]:
        entry = self.price_for(model)
        if entry is None or not entry.complete:
            return {
                "cost": None,
                "currency": self.currency,
                "price_source": "missing",
                "demo": False,
                "reason": f"模型 {model or '(unknown)'} 未配置价格",
            }
        cost = (
            input_tokens / 1_000_000 * float(entry.input)
            + output_tokens / 1_000_000 * float(entry.output)
            + cache_read_tokens / 1_000_000 * float(entry.cache_read or 0)
        )
        return {
            "cost": round(cost, 8),
            "currency": self.currency,
            "price_source": entry.source,
            "demo": entry.demo,
            "unit": self.unit,
            "effective_date": entry.effective_date or self.effective_date,
            "reason": "",
        }


def _entry(data: dict[str, Any], effective_date: str | None) -> PriceEntry:
    def _num(value: Any) -> float | None:
        return float(value) if isinstance(value, (int, float)) else None

    return PriceEntry(
        input=_num(data.get("input")),
        output=_num(data.get("output")),
        cache_read=_num(data.get("cache_read")),
        source=str(data.get("source") or "config"),
        demo=bool(data.get("demo")),
        effective_date=data.get("effective_date") or effective_date,
    )


def load_pricing(path: str | Path | None = None) -> PricingConfig:
    return PricingConfig.load(path)


def estimate_cost(
    model: str | None,
    input_tokens: int,
    output_tokens: int,
    cache_read_tokens: int = 0,
    *,
    config: PricingConfig | None = None,
) -> dict[str, Any]:
    return (config or load_pricing()).estimate(
        model, input_tokens, output_tokens, cache_read_tokens
    )
```


### `backend/optimization/cost_tracker.py`

- 行数：223 ｜ 大小：7854 bytes ｜ 语言：python

```python
from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any

from backend.database.connection import get_connection
from backend.optimization.model_pricing import PricingConfig, load_pricing

"""模型调用成本记录与聚合（模块三 · 3.1）。

每次模型调用落一行 model_calls：模型、输入/输出/缓存命中 token、延迟、
估算成本、价格来源（含 demo 标记）。成本按调用时的配置计算并冻结，
后续改价格不会追溯修改历史成本。

聚合口径：
- 平均每次分析 = 按 trace_id 去重的 token / 成本
- 缓存命中 token 单独展示，不混入「节省的 prompt token」
- 未配置价格的调用单列，不用 0 或默认价掩盖未知成本
"""

_TABLE = "model_calls"


def _ensure_table(conn) -> None:
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {_TABLE} (
            id                INTEGER PRIMARY KEY AUTOINCREMENT,
            trace_id          TEXT,
            task_id           TEXT,
            stage             TEXT,
            model             TEXT,
            input_tokens      INTEGER NOT NULL DEFAULT 0,
            output_tokens     INTEGER NOT NULL DEFAULT 0,
            cache_read_tokens INTEGER NOT NULL DEFAULT 0,
            latency_ms        REAL,
            estimated_cost    REAL,
            currency          TEXT,
            price_source      TEXT,
            is_demo_price     INTEGER NOT NULL DEFAULT 0,
            created_at        TEXT NOT NULL
        )
        """
    )
    conn.execute(
        f"CREATE INDEX IF NOT EXISTS idx_{_TABLE}_created ON {_TABLE}(created_at DESC)"
    )
    conn.execute(
        f"CREATE INDEX IF NOT EXISTS idx_{_TABLE}_trace ON {_TABLE}(trace_id)"
    )


def record_call(
    *,
    trace_id: str | None,
    model: str | None,
    usage: dict[str, Any] | None,
    latency_ms: float | None = None,
    task_id: str | None = None,
    stage: str = "llm_call",
    pricing: PricingConfig | None = None,
) -> dict[str, Any]:
    """记录一次模型调用，返回含估算成本的字典。"""
    usage = usage or {}
    input_tokens = int(usage.get("input_tokens") or 0)
    output_tokens = int(usage.get("output_tokens") or 0)
    cache_read = int(usage.get("cache_read_input_tokens") or 0)
    config = pricing or load_pricing()
    estimate = config.estimate(model, input_tokens, output_tokens, cache_read)

    conn = get_connection()
    try:
        _ensure_table(conn)
        conn.execute(
            f"""
            INSERT INTO {_TABLE}
                (trace_id, task_id, stage, model, input_tokens, output_tokens,
                 cache_read_tokens, latency_ms, estimated_cost, currency,
                 price_source, is_demo_price, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                trace_id,
                task_id,
                stage,
                model,
                input_tokens,
                output_tokens,
                cache_read,
                latency_ms,
                estimate.get("cost"),
                estimate.get("currency"),
                estimate.get("price_source"),
                1 if estimate.get("demo") else 0,
                datetime.now().isoformat(timespec="seconds"),
            ),
        )
        conn.commit()
    finally:
        conn.close()
    return {
        "model": model,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cache_read_tokens": cache_read,
        "latency_ms": latency_ms,
        **estimate,
    }


def bind_task(trace_id: str, task_id: str) -> None:
    """Trace 落库后，把此前记录的模型调用补上统一任务号。"""
    conn = get_connection()
    try:
        _ensure_table(conn)
        conn.execute(
            f"UPDATE {_TABLE} SET task_id = ? WHERE trace_id = ? AND task_id IS NULL",
            (task_id, trace_id),
        )
        conn.commit()
    finally:
        conn.close()


def cost_report(days: int = 30) -> dict[str, Any]:
    days = max(1, min(365, int(days)))
    since = (datetime.now() - timedelta(days=days)).isoformat(timespec="seconds")
    conn = get_connection()
    try:
        _ensure_table(conn)
        rows = [
            dict(r)
            for r in conn.execute(
                f"SELECT * FROM {_TABLE} WHERE created_at >= ? ORDER BY created_at",
                (since,),
            ).fetchall()
        ]
    finally:
        conn.close()

    def _sum(rows_: list[dict[str, Any]], key: str) -> float:
        return sum(float(r.get(key) or 0) for r in rows_)

    by_model: dict[str, dict[str, Any]] = {}
    for r in rows:
        item = by_model.setdefault(
            r.get("model") or "(unknown)",
            {
                "model": r.get("model") or "(unknown)",
                "calls": 0,
                "input_tokens": 0,
                "output_tokens": 0,
                "cache_read_tokens": 0,
                "estimated_cost": 0.0,
                "unknown_price_calls": 0,
                "demo_price_calls": 0,
            },
        )
        item["calls"] += 1
        item["input_tokens"] += int(r.get("input_tokens") or 0)
        item["output_tokens"] += int(r.get("output_tokens") or 0)
        item["cache_read_tokens"] += int(r.get("cache_read_tokens") or 0)
        if r.get("estimated_cost") is None:
            item["unknown_price_calls"] += 1
        else:
            item["estimated_cost"] += float(r["estimated_cost"])
        if r.get("is_demo_price"):
            item["demo_price_calls"] += 1

    trace_ids = {r["trace_id"] for r in rows if r.get("trace_id")}
    trace_count = len(trace_ids)
    total_input = int(_sum(rows, "input_tokens"))
    total_output = int(_sum(rows, "output_tokens"))
    total_cache = int(_sum(rows, "cache_read_tokens"))
    total_cost = sum(float(r["estimated_cost"]) for r in rows if r.get("estimated_cost") is not None)
    unknown = sum(1 for r in rows if r.get("estimated_cost") is None)

    daily: dict[str, dict[str, Any]] = {}
    for r in rows:
        day = (r.get("created_at") or "")[:10]
        item = daily.setdefault(
            day, {"date": day, "calls": 0, "tokens": 0, "cost": 0.0}
        )
        item["calls"] += 1
        item["tokens"] += int(r.get("input_tokens") or 0) + int(r.get("output_tokens") or 0)
        item["cost"] += float(r.get("estimated_cost") or 0)

    pricing = load_pricing()
    return {
        "window_days": days,
        "has_data": bool(rows),
        "currency": pricing.currency,
        "pricing_note": pricing.note,
        "pricing_effective_date": pricing.effective_date,
        "calls": len(rows),
        "traces": trace_count,
        "input_tokens": total_input,
        "output_tokens": total_output,
        "cache_read_tokens": total_cache,
        "total_tokens": total_input + total_output,
        "estimated_cost": round(total_cost, 6),
        "unknown_price_calls": unknown,
        "avg_tokens_per_call": round((total_input + total_output) / len(rows), 1) if rows else 0.0,
        "avg_tokens_per_trace": (
            round((total_input + total_output) / trace_count, 1) if trace_count else 0.0
        ),
        "avg_cost_per_trace": round(total_cost / trace_count, 6) if trace_count else 0.0,
        "avg_calls_per_trace": round(len(rows) / trace_count, 2) if trace_count else 0.0,
        "by_model": sorted(by_model.values(), key=lambda x: x["calls"], reverse=True),
        "daily": [daily[d] for d in sorted(daily)],
    }


def clear_calls() -> int:
    conn = get_connection()
    try:
        _ensure_table(conn)
        n = conn.execute(f"SELECT COUNT(*) FROM {_TABLE}").fetchone()[0]
        conn.execute(f"DELETE FROM {_TABLE}")
        conn.commit()
        return int(n)
    finally:
        conn.close()
```


### `backend/optimization/prompt_compressor.py`

- 行数：220 ｜ 大小：7910 bytes ｜ 语言：python

```python
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Any

from backend.optimization import cache_manager
from rag.knowledge import build_prompt_context

"""Prompt 压缩（模块三 · 优化一）。

原始做法：把全部表结构、全部术语、全部指标口径塞进 system prompt。
问题：上传表越多，prompt 越大，成本越高，模型被无关信息干扰的概率也越高。

压缩做法：
1. 先用指标中心匹配问题涉及的指标，拿到指标的数据源表；
2. 对 schema 按「表名 / 字段 / 显示名是否出现在问题中」打分，只保留相关表；
3. 未选中的表只保留表名清单，明确告诉模型「还有这些表」，而不是假装不存在；
4. 业务术语与指标口径本来就只注入命中的条目，保持不变；
5. 总长度超过预算时，先丢低分表，再硬截断并留下说明。

压缩是可解释的：返回保留了哪些表、丢了哪些表、字符前后对比与估算 token。
token 用字符数 / 2 估算（中英混合），明确标注是估算值，不冒充 tokenizer 结果。
"""

_SECTION_DB = "【数据库结构】"
_SECTION_GLOSSARY = "【业务术语】"
_SECTION_METRIC = "【指标口径】"
_CHARS_PER_TOKEN = 2.0


@dataclass
class CompressionResult:
    text: str
    original_chars: int
    compressed_chars: int
    kept_tables: list[str] = field(default_factory=list)
    dropped_tables: list[str] = field(default_factory=list)
    estimated_tokens_before: int = 0
    estimated_tokens_after: int = 0
    schema_cache_hit: bool = False
    note: str = ""

    @property
    def ratio(self) -> float:
        if not self.original_chars:
            return 0.0
        return round(self.compressed_chars / self.original_chars, 4)

    def to_dict(self) -> dict[str, Any]:
        return {
            "original_chars": self.original_chars,
            "compressed_chars": self.compressed_chars,
            "ratio": self.ratio,
            "estimated_tokens_before": self.estimated_tokens_before,
            "estimated_tokens_after": self.estimated_tokens_after,
            "kept_tables": self.kept_tables,
            "dropped_tables": self.dropped_tables,
            "schema_cache_hit": self.schema_cache_hit,
            "note": self.note or "token 为字符数 / 2 的估算值，不是 tokenizer 实测。",
        }


def estimate_tokens(text: str) -> int:
    return max(1, int(math.ceil(len(text or "") / _CHARS_PER_TOKEN)))


def _split_sections(context: str) -> dict[str, str]:
    sections: dict[str, list[str]] = {"db": [], "glossary": [], "metric": [], "other": []}
    current = "other"
    for line in (context or "").splitlines():
        if line.strip() == _SECTION_DB:
            current = "db"
            continue
        if line.strip() == _SECTION_GLOSSARY:
            current = "glossary"
            continue
        if line.strip() == _SECTION_METRIC:
            current = "metric"
            continue
        sections[current].append(line)
    return {key: "\n".join(lines).strip() for key, lines in sections.items()}


def _split_table_blocks(schema_text: str) -> list[dict[str, Any]]:
    blocks: list[dict[str, Any]] = []
    current: list[str] = []
    for line in (schema_text or "").splitlines():
        if line.startswith("表名：") and current:
            blocks.append(_table_block(current))
            current = [line]
        else:
            current.append(line)
    if current:
        blocks.append(_table_block(current))
    return [b for b in blocks if b["name"]]


def _table_block(lines: list[str]) -> dict[str, Any]:
    first = lines[0] if lines else ""
    name_match = re.match(r"表名：([^\s　（(]+)", first)
    name = name_match.group(1) if name_match else ""
    display_match = re.search(r"显示名：([^\s　]+)", first)
    columns: list[str] = []
    for line in lines:
        if line.startswith("字段："):
            columns = [
                c.strip().split()[0]
                for c in line[len("字段：") :].split(",")
                if c.strip()
            ]
    return {
        "name": name,
        "display": display_match.group(1) if display_match else "",
        "columns": columns,
        "text": "\n".join(lines).strip(),
    }


def _score_table(block: dict[str, Any], question: str, metric_tables: set[str]) -> int:
    q = (question or "").lower()
    score = 0
    if block["name"].lower() in q:
        score += 4
    if block["display"] and block["display"] in question:
        score += 3
    if block["name"] in metric_tables:
        score += 3
    for column in block["columns"]:
        if column.lower() in q:
            score += 2
    return score


def _metric_tables(question: str) -> set[str]:
    try:
        from backend.analysis.metrics_catalog import matched_metrics

        names: set[str] = set()
        for metric in matched_metrics(question, limit=4):
            source = str(metric.get("source") or "")
            # 数据源里常写「daily_metrics（派生）」或「user_orders / users」
            names.update(re.findall(r"[A-Za-z_][\w]*", source))
        return names
    except Exception:  # noqa: BLE001
        return set()


def compress_context(
    question: str,
    context: str,
    *,
    max_tables: int = 4,
    max_chars: int = 2200,
) -> CompressionResult:
    sections = _split_sections(context)
    blocks = _split_table_blocks(sections.get("db", ""))
    metric_tables = _metric_tables(question)

    scored = [
        (_score_table(block, question, metric_tables), index, block)
        for index, block in enumerate(blocks)
    ]
    scored.sort(key=lambda x: (-x[0], x[1]))
    keep_count = min(max_tables, len(scored))

    # 有相关表时只保留相关表；全都无关时保留前 max_tables，避免把上下文清空
    positive = [item for item in scored if item[0] > 0]
    chosen = scored[:keep_count] if positive else scored[: min(2, keep_count)]
    chosen.sort(key=lambda x: x[1])
    dropped = [block for _, index, block in scored if index not in {i for _, i, _ in chosen}]

    schema_lines = [block["text"] for _, _, block in chosen]
    if dropped:
        names = "、".join(block["name"] for block in dropped)
        schema_lines.append(f"其他可用表：{names}（未展开字段；如问题涉及请明确提问）")

    parts = [_SECTION_DB, "\n\n".join(schema_lines)]
    if sections.get("glossary"):
        parts += ["", _SECTION_GLOSSARY, sections["glossary"]]
    if sections.get("metric"):
        parts += ["", _SECTION_METRIC, sections["metric"]]
    text = "\n".join(parts).strip()

    note = ""
    if len(text) > max_chars:
        text = text[: max_chars - 30].rstrip() + "\n…（上下文已按预算截断）"
        note = f"压缩后仍超过 {max_chars} 字符，已截断。"

    return CompressionResult(
        text=text,
        original_chars=len(context or ""),
        compressed_chars=len(text),
        kept_tables=[block["name"] for _, _, block in chosen],
        dropped_tables=[block["name"] for block in dropped],
        estimated_tokens_before=estimate_tokens(context or ""),
        estimated_tokens_after=estimate_tokens(text),
        note=note,
    )


def build_optimized_context(
    question: str,
    *,
    max_tables: int = 4,
    max_chars: int = 2200,
) -> CompressionResult:
    """带 Schema Cache 的压缩上下文构建。"""
    raw, hit = cache_manager.get_or_build_schema(
        f"prompt::{question}", lambda: build_prompt_context(question)
    )
    result = compress_context(question, str(raw), max_tables=max_tables, max_chars=max_chars)
    result.schema_cache_hit = hit
    return result


def build_full_context(question: str) -> str:
    """基线版本：不压缩的完整上下文（用于对照实验）。"""
    return build_prompt_context(question)
```


### `backend/optimization/context_manager.py`

- 行数：96 ｜ 大小：3321 bytes ｜ 语言：python

```python
from __future__ import annotations

import json
from typing import Any

"""上下文裁剪（模块三 · 优化二）。

LLM Agent 的成本不只来自 system prompt，还来自每一轮工具结果回喂：
一次 200 行的查询足以把上下文撑到几万 token，而且其中大部分行对结论没有
增量信息。这里做两件事：

1. compact_rows：工具结果最多回喂 N 行 / 字符预算，超出部分明确告诉模型
   「已省略，请改用聚合或 LIMIT」——而不是悄悄截断让它误以为数据只有这些。
2. trim_messages：多轮工具调用只保留最近 K 轮，更早的轮次丢掉；
   第一轮用户问题始终保留，否则模型会忘记任务。

裁剪只影响「喂给模型的内容」，不影响落库的完整结果与 Trace。
"""

DEFAULT_MAX_ROWS = 20
DEFAULT_MAX_CHARS = 4000
DEFAULT_KEEP_EXCHANGES = 2


def compact_rows(
    rows: list[dict[str, Any]] | None,
    *,
    max_rows: int = DEFAULT_MAX_ROWS,
    max_chars: int = DEFAULT_MAX_CHARS,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    rows = rows or []
    if not rows:
        return [], {
            "original_rows": 0,
            "sent_rows": 0,
            "omitted_rows": 0,
            "chars": 2,
            "truncated": False,
        }

    sent: list[dict[str, Any]] = []
    for row in rows[:max_rows]:
        candidate = sent + [row]
        text = json.dumps(candidate, ensure_ascii=False)
        if len(text) > max_chars and sent:
            break
        sent = candidate
        if len(text) > max_chars:
            break
    text = json.dumps(sent, ensure_ascii=False)
    return sent, {
        "original_rows": len(rows),
        "sent_rows": len(sent),
        "omitted_rows": max(0, len(rows) - len(sent)),
        "chars": len(text),
        "truncated": len(sent) < len(rows),
    }


def tool_result_text(
    rows: list[dict[str, Any]] | None,
    *,
    max_rows: int = DEFAULT_MAX_ROWS,
    max_chars: int = DEFAULT_MAX_CHARS,
) -> tuple[str, dict[str, Any]]:
    """把查询结果压成回喂模型的一段 JSON；返回文本与裁剪元信息。"""
    sent, meta = compact_rows(rows, max_rows=max_rows, max_chars=max_chars)
    text = json.dumps(sent, ensure_ascii=False)
    if meta["omitted_rows"]:
        text += (
            f"\n（注意：原始结果 {meta['original_rows']} 行，为保证上下文效率只回传前 "
            f"{meta['sent_rows']} 行。如需精确结论请改用聚合或 LIMIT。）"
        )
    return text, meta


def trim_messages(
    messages: list[dict[str, Any]],
    *,
    keep_exchanges: int = DEFAULT_KEEP_EXCHANGES,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """保留首轮用户问题 + 最近 K 轮 assistant/tool_result 交互。

    调用方保证 messages[1:] 是成对的 (assistant, user)，因此按偶数从尾部
    截取不会把 tool_use 与 tool_result 拆散。
    """
    if keep_exchanges < 1:
        keep_exchanges = 1
    max_tail = keep_exchanges * 2
    if len(messages) <= 1 + max_tail:
        return messages, {"dropped_messages": 0, "kept_exchanges": keep_exchanges}
    trimmed = [messages[0]] + messages[-max_tail:]
    return trimmed, {
        "dropped_messages": len(messages) - len(trimmed),
        "kept_exchanges": keep_exchanges,
    }
```


### `backend/optimization/cache_manager.py`

- 行数：273 ｜ 大小：9074 bytes ｜ 语言：python

```python
from __future__ import annotations

import hashlib
import json
import time
from datetime import datetime, timedelta
from typing import Any, Callable

from backend.database.connection import get_connection
from backend.validators.sql_validator import extract_tables

"""缓存管理（模块三 · 优化三）。

两类缓存：
- Schema Cache：缓存「问题 → 检索到的表结构 / 术语 / 口径上下文」，避免
  同一问题反复扫描 sqlite_master。
- Query Cache：相同 SQL + 相同参数 + 相同数据版本直接复用结果。

失效策略不是「过一段时间就当新的」，而是数据版本：
表结构 SQL + 行数 + 主键上界 + 时间列最大值 的指纹。
数据 append / delete / 结构变化 / 时间列更新都会导致版本变化，缓存自动失效。
原地 UPDATE 且没有时间列的场景无法由指纹发现，需要调用 invalidate_all()
（数据上传 / 导入流程会主动调用）。

缓存命中与未命中分开记录到 cache_events，避免把「缓存返回」误写成
「模型 token 下降」——两者是不同来源的节省，必须分开统计。
"""

_QUERY_CACHE: dict[str, dict[str, Any]] = {}
_SCHEMA_CACHE: dict[str, tuple[float, str, Any]] = {}
_STATS = {"query_hit": 0, "query_miss": 0, "schema_hit": 0, "schema_miss": 0}
_QUERY_TTL_SECONDS = 300
_SCHEMA_TTL_SECONDS = 600
_EVENTS_TABLE = "cache_events"

_TIME_COLUMNS = ("updated_at", "created_at", "date", "order_date", "event_time", "paid_at")


def _ensure_events_table(conn) -> None:
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {_EVENTS_TABLE} (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            kind       TEXT NOT NULL,
            outcome    TEXT NOT NULL,
            cache_key  TEXT,
            created_at TEXT NOT NULL
        )
        """
    )


def _record_event(kind: str, outcome: str, cache_key: str | None = None) -> None:
    try:
        conn = get_connection()
        try:
            _ensure_events_table(conn)
            conn.execute(
                f"INSERT INTO {_EVENTS_TABLE} (kind, outcome, cache_key, created_at) VALUES (?, ?, ?, ?)",
                (kind, outcome, cache_key, datetime.now().isoformat(timespec="seconds")),
            )
            conn.commit()
        finally:
            conn.close()
    except Exception:  # noqa: BLE001 - 观测失败不影响缓存本身
        pass


def _objects(conn) -> dict[str, str]:
    return {
        r["name"]: r["type"]
        for r in conn.execute(
            "SELECT name, type FROM sqlite_master WHERE type IN ('table', 'view') "
            "AND name NOT LIKE 'sqlite_%'"
        ).fetchall()
    }


def _fingerprint(conn, name: str, obj_type: str) -> str:
    try:
        count = conn.execute(f'SELECT COUNT(*) FROM "{name}"').fetchone()[0]
    except Exception:  # noqa: BLE001
        return f"{name}:missing"
    parts = [name, obj_type, str(count)]
    schema = conn.execute(
        "SELECT sql FROM sqlite_master WHERE name = ?", (name,)
    ).fetchone()
    if schema and schema[0]:
        parts.append(hashlib.sha1(str(schema[0]).encode("utf-8")).hexdigest()[:8])
    if obj_type == "table":
        try:
            columns = {
                r["name"] for r in conn.execute(f'PRAGMA table_info("{name}")').fetchall()
            }
            for column in _TIME_COLUMNS:
                if column in columns:
                    value = conn.execute(
                        f'SELECT MAX("{column}") FROM "{name}"'
                    ).fetchone()[0]
                    parts.append(f"{column}={value}")
                    break
        except Exception:  # noqa: BLE001
            pass
    return "|".join(parts)


def data_version(tables: list[str] | str | None = None) -> str:
    """业务数据版本指纹；tables 为空时覆盖全部表。"""
    conn = get_connection()
    try:
        objects = _objects(conn)
        if isinstance(tables, str):
            tables = [tables]
        names = list(tables) if tables else sorted(objects)
        parts = [
            _fingerprint(conn, name, objects.get(name, "unknown"))
            for name in names
        ]
        return hashlib.sha1("||".join(parts).encode("utf-8")).hexdigest()
    finally:
        conn.close()


def _query_key(sql: str, params: Any) -> str:
    raw = f"{sql}||{json.dumps(params, ensure_ascii=False, default=str)}"
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()


def get_query(sql: str, params: Any = ()) -> dict[str, Any] | None:
    """命中返回缓存值（含 cached=True），否则 None 并记录 miss。"""
    key = _query_key(sql, params)
    entry = _QUERY_CACHE.get(key)
    if entry is None:
        _STATS["query_miss"] += 1
        _record_event("query", "miss", key[:12])
        return None
    if time.time() - entry["ts"] > _QUERY_TTL_SECONDS:
        _QUERY_CACHE.pop(key, None)
        _STATS["query_miss"] += 1
        _record_event("query", "miss", key[:12])
        return None
    if entry["version"] != data_version(entry["tables"]):
        _QUERY_CACHE.pop(key, None)
        _STATS["query_miss"] += 1
        _record_event("query", "invalidated", key[:12])
        return None
    _STATS["query_hit"] += 1
    _record_event("query", "hit", key[:12])
    value = dict(entry["value"])
    value["cached"] = True
    value["cached_at"] = entry["ts"]
    return value


def put_query(
    sql: str,
    params: Any,
    *,
    rows: list[dict[str, Any]],
    truncated: bool = False,
    elapsed_ms: float = 0.0,
) -> None:
    key = _query_key(sql, params)
    tables = extract_tables(sql)
    _QUERY_CACHE[key] = {
        "ts": time.time(),
        "version": data_version(tables),
        "tables": tables,
        "value": {
            "rows": rows,
            "truncated": truncated,
            "elapsed_ms": elapsed_ms,
        },
    }


def get_schema(key: str) -> Any | None:
    entry = _SCHEMA_CACHE.get(key)
    if entry is None:
        _STATS["schema_miss"] += 1
        _record_event("schema", "miss", key[:12])
        return None
    ts, version, value = entry
    if time.time() - ts > _SCHEMA_TTL_SECONDS or version != data_version():
        _SCHEMA_CACHE.pop(key, None)
        _STATS["schema_miss"] += 1
        _record_event("schema", "invalidated", key[:12])
        return None
    _STATS["schema_hit"] += 1
    _record_event("schema", "hit", key[:12])
    return value


def put_schema(key: str, value: Any) -> None:
    _SCHEMA_CACHE[key] = (time.time(), data_version(), value)


def get_or_build_schema(key: str, builder: Callable[[], Any]) -> tuple[Any, bool]:
    cached = get_schema(key)
    if cached is not None:
        return cached, True
    value = builder()
    put_schema(key, value)
    return value, False


def invalidate_all() -> None:
    _QUERY_CACHE.clear()
    _SCHEMA_CACHE.clear()


def clear_cache() -> dict[str, int]:
    n_query = len(_QUERY_CACHE)
    n_schema = len(_SCHEMA_CACHE)
    invalidate_all()
    return {"query_entries": n_query, "schema_entries": n_schema}


def in_memory_stats() -> dict[str, Any]:
    query_total = _STATS["query_hit"] + _STATS["query_miss"]
    schema_total = _STATS["schema_hit"] + _STATS["schema_miss"]
    return {
        **_STATS,
        "query_entries": len(_QUERY_CACHE),
        "schema_entries": len(_SCHEMA_CACHE),
        "query_hit_rate": round(_STATS["query_hit"] / query_total, 4) if query_total else 0.0,
        "schema_hit_rate": round(_STATS["schema_hit"] / schema_total, 4) if schema_total else 0.0,
    }


def cache_report(days: int = 7) -> dict[str, Any]:
    """缓存命中 / 未命中分别统计。"""
    days = max(1, min(90, int(days)))
    since = (datetime.now() - timedelta(days=days)).isoformat(timespec="seconds")
    conn = get_connection()
    try:
        _ensure_events_table(conn)
        rows = [
            dict(r)
            for r in conn.execute(
                f"SELECT kind, outcome, COUNT(*) AS n FROM {_EVENTS_TABLE} "
                f"WHERE created_at >= ? GROUP BY kind, outcome",
                (since,),
            ).fetchall()
        ]
    finally:
        conn.close()

    by_kind: dict[str, dict[str, int]] = {}
    for row in rows:
        item = by_kind.setdefault(row["kind"], {})
        item[row["outcome"]] = int(row["n"])
    summary = []
    for kind, outcomes in sorted(by_kind.items()):
        hits = outcomes.get("hit", 0)
        misses = outcomes.get("miss", 0) + outcomes.get("invalidated", 0)
        total = hits + misses
        summary.append(
            {
                "kind": kind,
                "hits": hits,
                "misses": outcomes.get("miss", 0),
                "invalidated": outcomes.get("invalidated", 0),
                "total": total,
                "hit_rate": round(hits / total, 4) if total else 0.0,
            }
        )
    return {
        "window_days": days,
        "by_kind": summary,
        "in_memory": in_memory_stats(),
        "note": "缓存命中与非命中分开统计；命中结果不计入模型 token 节省。",
    }
```


### `backend/optimization/router.py`

- 行数：32 ｜ 大小：976 bytes ｜ 语言：python

```python
from __future__ import annotations

from typing import Any

from backend.skills.local_life_skills import match_skill

"""模型调用策略（模块三 · 优化四）。

不是每个问题都值得调用模型：
- 规则模板能覆盖的固定问法 → 直接走 v1，零 token；
- 规则覆盖不了 → 才进入 LLM Agent。

路由结果本身也是可观测的：响应里记录为什么选这条路径，方便评测时区分
「规则命中率」与「模型能力」。
"""


def route_question(question: str) -> dict[str, Any]:
    skill = match_skill(question or "")
    if skill:
        return {
            "strategy": "rule",
            "intent": skill["intent"],
            "requires_llm": False,
            "reason": f"命中规则模板 {skill['intent']}，跳过模型调用",
        }
    return {
        "strategy": "llm",
        "intent": None,
        "requires_llm": True,
        "reason": "规则模板未覆盖，交给 LLM Agent",
    }
```


### `backend/tracing/__init__.py`

- 行数：3 ｜ 大小：77 bytes ｜ 语言：python

```python
from backend.tracing import trace_repository

__all__ = ["trace_repository"]
```


### `backend/tracing/trace_repository.py`

- 行数：382 ｜ 大小：13733 bytes ｜ 语言：python

```python
from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from backend.database.connection import get_connection

"""Agent 执行 Trace 的持久化（模块二）。

三张表：
- agent_traces      一次分析任务的整体信息（状态、耗时、Token、最终报告）
- agent_trace_steps 每个执行节点的摘要（不存原始数据 / 完整结果集）
- agent_evidence    查询结果与结论之间的证据关系

设计原则：
1. **只存摘要与证据**：step 的输入/输出在写入前已被 PipelineTrace 裁剪到 180 字；
   完整结果集不进 Trace，避免把日志系统变成第二个数据仓库。
2. **与统一任务号关联**：trace.task_id 指向 analysis_tasks，既能从任务找到
   执行链路，也能从链路回到任务 / 历史 / 报告。
3. **可重复写入**：同一 trace_id 重写时先清空旧 steps / evidence，便于重跑与修正。
4. 证据表以 (trace_id, evidence_id) 为主键：EV-001 只在单次任务内唯一，
   全局展示时用 trace_id + 本地 id 共同定位。

这里不展示模型隐藏思维链，只记录可审计的执行事实：调用了什么工具、输入输出
摘要、耗时、是否重试、失败原因。
"""

_TRACES = "agent_traces"
_STEPS = "agent_trace_steps"
_EVIDENCE = "agent_evidence"


def _ensure_tables(conn) -> None:
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {_TRACES} (
            trace_id           TEXT PRIMARY KEY,
            task_id            TEXT,
            user_query         TEXT,
            status             TEXT NOT NULL,
            model              TEXT,
            started_at         TEXT,
            finished_at        TEXT,
            total_duration_ms  REAL,
            total_tokens       INTEGER,
            total_cost         REAL,
            evidence_total     INTEGER,
            evidence_verified  INTEGER,
            final_report       TEXT,
            error_message      TEXT,
            meta_json          TEXT,
            created_at         TEXT NOT NULL
        )
        """
    )
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {_STEPS} (
            step_id        INTEGER PRIMARY KEY AUTOINCREMENT,
            trace_id       TEXT NOT NULL,
            step_index     INTEGER,
            step_name      TEXT NOT NULL,
            status         TEXT NOT NULL,
            input_summary  TEXT,
            output_summary TEXT,
            duration_ms    REAL,
            token_usage    INTEGER,
            retry_count    INTEGER NOT NULL DEFAULT 0,
            error_message  TEXT,
            created_at     TEXT NOT NULL
        )
        """
    )
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {_EVIDENCE} (
            evidence_id         TEXT NOT NULL,
            trace_id            TEXT NOT NULL,
            step_id             INTEGER,
            evidence_type       TEXT,
            source_query        TEXT,
            result_summary      TEXT,
            observed_value      REAL,
            baseline_value      REAL,
            verification_status TEXT,
            created_at          TEXT NOT NULL,
            PRIMARY KEY (trace_id, evidence_id)
        )
        """
    )
    conn.execute(
        f"CREATE INDEX IF NOT EXISTS idx_{_TRACES}_created ON {_TRACES}(created_at DESC)"
    )
    conn.execute(
        f"CREATE INDEX IF NOT EXISTS idx_{_TRACES}_task ON {_TRACES}(task_id)"
    )
    conn.execute(
        f"CREATE INDEX IF NOT EXISTS idx_{_STEPS}_trace ON {_STEPS}(trace_id, step_index)"
    )
    conn.execute(
        f"CREATE INDEX IF NOT EXISTS idx_{_EVIDENCE}_trace ON {_EVIDENCE}(trace_id)"
    )


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _evidence_status(evidence_id: str, claims: list[dict[str, Any]]) -> str:
    """根据引用该证据的结论，给出 verification_status。"""
    refs = [c for c in claims if evidence_id in (c.get("evidence_ids") or [])]
    if not refs:
        return "unreferenced"
    return "verified" if all(c.get("verified") for c in refs) else "unverified"


def save_trace(
    trace: dict[str, Any],
    *,
    task_id: str | None = None,
    model: str | None = None,
    usage: dict[str, Any] | None = None,
    evidence: dict[str, Any] | None = None,
    claims: list[dict[str, Any]] | None = None,
    final_report: str | None = None,
    error: str | None = None,
    cost: float | None = None,
    meta: dict[str, Any] | None = None,
) -> str:
    """把一次 PipelineTrace 写库（幂等）。返回 trace_id。"""
    trace_id = (trace or {}).get("trace_id")
    if not trace_id:
        raise ValueError("trace 缺少 trace_id")

    steps = trace.get("stages") or []
    items = (evidence or {}).get("items") or []
    claims = claims or []
    tokens = None
    if usage:
        tokens = int(usage.get("input_tokens") or 0) + int(usage.get("output_tokens") or 0)
    statuses = [_evidence_status(item.get("evidence_id"), claims) for item in items]
    verified = sum(1 for status in statuses if status == "verified")

    conn = get_connection()
    try:
        _ensure_tables(conn)
        conn.execute(f"DELETE FROM {_STEPS} WHERE trace_id = ?", (trace_id,))
        conn.execute(f"DELETE FROM {_EVIDENCE} WHERE trace_id = ?", (trace_id,))
        conn.execute(
            f"""
            INSERT OR REPLACE INTO {_TRACES}
                (trace_id, task_id, user_query, status, model, started_at, finished_at,
                 total_duration_ms, total_tokens, total_cost, evidence_total,
                 evidence_verified, final_report, error_message, meta_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                trace_id,
                task_id,
                trace.get("question"),
                trace.get("status") or "unknown",
                model,
                trace.get("started_at"),
                trace.get("finished_at"),
                trace.get("total_duration_ms"),
                tokens,
                cost,
                len(items),
                verified if claims else None,
                final_report,
                error,
                json.dumps(meta or {}, ensure_ascii=False),
                _now(),
            ),
        )

        # step_index → 数据库 step_id，供证据关联到具体执行节点
        step_ids: dict[int, int] = {}
        for step in steps:
            cur = conn.execute(
                f"""
                INSERT INTO {_STEPS}
                    (trace_id, step_index, step_name, status, input_summary,
                     output_summary, duration_ms, token_usage, retry_count,
                     error_message, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    trace_id,
                    step.get("step_index"),
                    step.get("node_name") or "unknown",
                    step.get("status") or "unknown",
                    step.get("input_summary"),
                    step.get("output_summary"),
                    step.get("duration_ms"),
                    step.get("token_usage"),
                    step.get("retry_count") or 0,
                    step.get("error_message"),
                    _now(),
                ),
            )
            if step.get("step_index") is not None:
                step_ids[int(step["step_index"])] = int(cur.lastrowid)

        # 证据按执行顺序关联到 sql_execution 节点；规则化报告没有 SQL 节点，
        # 退回到 analysis_execution，保证证据至少能定位到产生它的分析步骤。
        execution_step_ids = [
            step_ids[s["step_index"]]
            for s in steps
            if s.get("node_name") == "sql_execution" and s.get("step_index") in step_ids
        ]
        if not execution_step_ids:
            execution_step_ids = [
                step_ids[s["step_index"]]
                for s in steps
                if s.get("node_name") == "analysis_execution"
                and s.get("step_index") in step_ids
            ][:1]
        for i, item in enumerate(items):
            step_id = execution_step_ids[i] if i < len(execution_step_ids) else None
            verification = statuses[i] if i < len(statuses) else "unreferenced"
            conn.execute(
                f"""
                INSERT INTO {_EVIDENCE}
                    (evidence_id, trace_id, step_id, evidence_type, source_query,
                     result_summary, observed_value, baseline_value,
                     verification_status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    item.get("evidence_id"),
                    trace_id,
                    step_id,
                    item.get("evidence_type") or "sql_result",
                    item.get("query"),
                    item.get("result_summary"),
                    item.get("observed_value"),
                    item.get("baseline_value"),
                    verification,
                    _now(),
                ),
            )
        conn.commit()
        return trace_id
    finally:
        conn.close()


def _trace_row(row) -> dict[str, Any]:
    item = dict(row)
    item["meta"] = json.loads(item.pop("meta_json")) if item.get("meta_json") else {}
    return item


def get_trace(trace_id: str) -> dict[str, Any] | None:
    conn = get_connection()
    try:
        _ensure_tables(conn)
        row = conn.execute(
            f"SELECT * FROM {_TRACES} WHERE trace_id = ?", (trace_id,)
        ).fetchone()
        if row is None:
            return None
        trace = _trace_row(row)
        steps = [
            dict(r)
            for r in conn.execute(
                f"SELECT * FROM {_STEPS} WHERE trace_id = ? ORDER BY step_index, step_id",
                (trace_id,),
            ).fetchall()
        ]
        evidence = [
            dict(r)
            for r in conn.execute(
                f"SELECT * FROM {_EVIDENCE} WHERE trace_id = ? ORDER BY evidence_id",
                (trace_id,),
            ).fetchall()
        ]
        trace["steps"] = steps
        trace["evidence"] = evidence
        return trace
    finally:
        conn.close()


def list_traces(limit: int = 50, status: str | None = None) -> list[dict[str, Any]]:
    limit = max(1, min(200, int(limit)))
    conn = get_connection()
    try:
        _ensure_tables(conn)
        if status:
            rows = conn.execute(
                f"SELECT * FROM {_TRACES} WHERE status = ? ORDER BY created_at DESC LIMIT ?",
                (status, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                f"SELECT * FROM {_TRACES} ORDER BY created_at DESC LIMIT ?", (limit,)
            ).fetchall()
        return [_trace_row(r) for r in rows]
    finally:
        conn.close()


def delete_trace(trace_id: str) -> bool:
    conn = get_connection()
    try:
        _ensure_tables(conn)
        found = conn.execute(
            f"SELECT 1 FROM {_TRACES} WHERE trace_id = ?", (trace_id,)
        ).fetchone()
        if not found:
            return False
        conn.execute(f"DELETE FROM {_STEPS} WHERE trace_id = ?", (trace_id,))
        conn.execute(f"DELETE FROM {_EVIDENCE} WHERE trace_id = ?", (trace_id,))
        conn.execute(f"DELETE FROM {_TRACES} WHERE trace_id = ?", (trace_id,))
        conn.commit()
        return True
    finally:
        conn.close()


def clear_traces() -> int:
    conn = get_connection()
    try:
        _ensure_tables(conn)
        n = conn.execute(f"SELECT COUNT(*) FROM {_TRACES}").fetchone()[0]
        conn.execute(f"DELETE FROM {_STEPS}")
        conn.execute(f"DELETE FROM {_EVIDENCE}")
        conn.execute(f"DELETE FROM {_TRACES}")
        conn.commit()
        return int(n)
    finally:
        conn.close()


def trace_summary(days: int = 7) -> dict[str, Any]:
    """Trace 看板摘要：成功率、平均耗时、失败节点分布、Token 总量。"""
    from datetime import timedelta

    since = (datetime.now() - timedelta(days=max(1, int(days)))).isoformat(timespec="seconds")
    conn = get_connection()
    try:
        _ensure_tables(conn)
        rows = [
            dict(r)
            for r in conn.execute(
                f"SELECT * FROM {_TRACES} WHERE created_at >= ? ORDER BY created_at DESC",
                (since,),
            ).fetchall()
        ]
        failed_nodes = [
            dict(r)
            for r in conn.execute(
                f"""
                SELECT step_name, COUNT(*) AS n
                  FROM {_STEPS}
                 WHERE status = 'failed'
                 GROUP BY step_name
                 ORDER BY n DESC
                """,
            ).fetchall()
        ]
    finally:
        conn.close()

    total = len(rows)
    success = sum(1 for r in rows if r["status"] == "success")
    durations = [float(r["total_duration_ms"]) for r in rows if r.get("total_duration_ms") is not None]
    tokens = [int(r["total_tokens"]) for r in rows if r.get("total_tokens") is not None]
    return {
        "window_days": days,
        "total": total,
        "success": success,
        "failed": sum(1 for r in rows if r["status"] == "failed"),
        "success_rate": round(success / total, 4) if total else 0.0,
        "avg_duration_ms": round(sum(durations) / len(durations), 1) if durations else 0.0,
        "total_tokens": sum(tokens),
        "avg_tokens": round(sum(tokens) / len(tokens), 1) if tokens else 0.0,
        "failed_nodes": failed_nodes,
    }
```


## 5. 评测体系


### `backend/evaluation/report.py`

- 行数：198 ｜ 大小：6943 bytes ｜ 语言：python

```python
from __future__ import annotations

import json
from datetime import datetime
from typing import Any

from backend.database.connection import get_connection
from backend.optimization.model_pricing import load_pricing

"""评测工作台：把每次评测运行落库，支持版本对比与成本统计。

一次 run 存进 eval_runs（总览）+ eval_results（逐 case 明细），
前端工作台可：跑 v1 评测（免 key）、看历史、按 mode/model 对比
正确率 / 延迟 / token 消耗 / 估算成本。

价格不再写死在代码里：统一从 config/model_pricing.json 读取，并返回
price_source / cost_known，避免把「未知价格」展示成 $0。
"""

_RUN_TABLE = "eval_runs"
_RESULT_TABLE = "eval_results"


def _ensure_tables(conn) -> None:
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {_RUN_TABLE} (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            label           TEXT NOT NULL,
            mode            TEXT NOT NULL,
            model           TEXT,
            num_cases       INTEGER NOT NULL,
            passed          INTEGER NOT NULL,
            total_latency_ms REAL,
            input_tokens    INTEGER,
            output_tokens   INTEGER,
            cache_read_tokens INTEGER,
            created_at      TEXT NOT NULL
        )
        """
    )
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {_RESULT_TABLE} (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            run_id     INTEGER NOT NULL,
            case_id    TEXT NOT NULL,
            passed     INTEGER NOT NULL,
            failures_json TEXT,
            latency_ms REAL
        )
        """
    )


def record_run(run: dict[str, Any]) -> int:
    """落库一次评测运行。run 含 label/mode/model/num_cases/passed/cases/tokens 等。"""
    conn = get_connection()
    try:
        _ensure_tables(conn)
        cases = run.get("cases", [])
        cur = conn.execute(
            f"""
            INSERT INTO {_RUN_TABLE}
                (label, mode, model, num_cases, passed, total_latency_ms,
                 input_tokens, output_tokens, cache_read_tokens, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                run.get("label", f"{run.get('mode', '')} 评测"),
                run.get("mode", "v1"),
                run.get("model"),
                run.get("num_cases", len(cases)),
                run.get("passed", sum(1 for c in cases if c.get("passed"))),
                run.get("total_latency_ms"),
                run.get("input_tokens", 0),
                run.get("output_tokens", 0),
                run.get("cache_read_tokens", 0),
                datetime.now().isoformat(timespec="seconds"),
            ),
        )
        run_id = int(cur.lastrowid)
        conn.executemany(
            f"""
            INSERT INTO {_RESULT_TABLE} (run_id, case_id, passed, failures_json, latency_ms)
            VALUES (?, ?, ?, ?, ?)
            """,
            [
                (
                    run_id,
                    c.get("case_id", ""),
                    1 if c.get("passed") else 0,
                    json.dumps(c.get("failures", []), ensure_ascii=False),
                    c.get("latency_ms"),
                )
                for c in cases
            ],
        )
        conn.commit()
        return run_id
    finally:
        conn.close()


def _estimate(run: dict[str, Any]) -> dict[str, Any]:
    return load_pricing().estimate(
        run.get("model"),
        int(run.get("input_tokens") or 0),
        int(run.get("output_tokens") or 0),
        int(run.get("cache_read_tokens") or 0),
    )


def _apply_cost(item: dict[str, Any]) -> dict[str, Any]:
    estimate = _estimate(item)
    known = estimate.get("cost") is not None
    item["est_cost_usd"] = round(float(estimate["cost"]), 4) if known else 0.0
    item["cost_known"] = known
    item["price_source"] = estimate.get("price_source")
    item["price_demo"] = bool(estimate.get("demo"))
    return item


def list_runs(limit: int = 50) -> list[dict[str, Any]]:
    """返回评测 run 列表（含成本），供工作台展示。"""
    conn = get_connection()
    try:
        _ensure_tables(conn)
        rows = conn.execute(f"SELECT * FROM {_RUN_TABLE} ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
        out = []
        for r in rows:
            item = dict(r)
            item["accuracy"] = item["passed"] / item["num_cases"] if item["num_cases"] else 0.0
            out.append(_apply_cost(item))
        return out
    finally:
        conn.close()


def get_run(run_id: int) -> dict[str, Any] | None:
    """单次 run 的完整明细（含逐 case 结果）。"""
    conn = get_connection()
    try:
        _ensure_tables(conn)
        row = conn.execute(f"SELECT * FROM {_RUN_TABLE} WHERE id = ?", (run_id,)).fetchone()
        if not row:
            return None
        item = _apply_cost(dict(row))
        item["accuracy"] = item["passed"] / item["num_cases"] if item["num_cases"] else 0.0
        cases = conn.execute(
            f"SELECT case_id, passed, failures_json, latency_ms FROM {_RESULT_TABLE} WHERE run_id = ? ORDER BY id",
            (run_id,),
        ).fetchall()
        item["cases"] = [
            {
                "case_id": c["case_id"],
                "passed": bool(c["passed"]),
                "failures": json.loads(c["failures_json"]) if c["failures_json"] else [],
                "latency_ms": c["latency_ms"],
            }
            for c in cases
        ]
        return item
    finally:
        conn.close()


def compare_runs(limit: int = 20) -> dict[str, Any]:
    """按 (mode, model) 聚合历史 run，输出版本对比。"""
    runs = list_runs(limit)
    groups: dict[str, dict[str, Any]] = {}
    for r in runs:
        key = f"{r['mode']} / {r.get('model') or '（规则）'}"
        g = groups.setdefault(
            key,
            {
                "mode": r["mode"],
                "model": r.get("model"),
                "run_count": 0,
                "avg_accuracy": 0.0,
                "avg_latency_ms": 0.0,
                "total_input_tokens": 0,
                "total_output_tokens": 0,
                "total_cost_usd": 0.0,
            },
        )
        g["run_count"] += 1
        g["avg_accuracy"] += r["accuracy"]
        g["avg_latency_ms"] += r.get("total_latency_ms") or 0.0
        g["total_input_tokens"] += r.get("input_tokens") or 0
        g["total_output_tokens"] += r.get("output_tokens") or 0
        g["total_cost_usd"] += r.get("est_cost_usd") or 0.0
    for g in groups.values():
        n = g["run_count"] or 1
        g["avg_accuracy"] = round(g["avg_accuracy"] / n, 4)
        g["avg_latency_ms"] = round(g["avg_latency_ms"] / n, 1)
        g["total_cost_usd"] = round(g["total_cost_usd"], 4)
    return {"comparison": list(groups.values()), "runs": runs}
```


### `evaluation/__init__.py`

- 行数：0 ｜ 大小：0 bytes ｜ 语言：python

```python

```


### `evaluation/cases.py`

- 行数：165 ｜ 大小：5665 bytes ｜ 语言：python

```python
from __future__ import annotations

from typing import Any

"""评测集：问题 → 期望 SQL（ground truth）。

每条 case 声明：
- modes：适用于哪些模式（v1 手写规则 / llm 自动生成）
- expected_sql：人工校对过的「标准答案 SQL」，运行时执行它拿期望结果集，
  与 agent 实际查到的 rows 做结果集比对（execution accuracy，见 scoring.py）
- answer_contains（可选）：回答里必须额外出现的静态关键词；
  期望结果中的文本实体（品类名/城市名）会自动校验，不必写在这里

期望 SQL 约定写成「只返回关键实体/关键数值」的形态（top-1、单聚合值），
宽松包含比对下同时兼容 v1 全量排序与 LLM 的 LIMIT 1 两种形态。
"""

CASES: list[dict[str, Any]] = [
    # ---- v1 + llm：品类 GMV top1（覆盖全部 4 城市）----
    {
        "id": "c01",
        "question": "最近天津哪个品类的 GMV 最高？",
        "modes": ["v1", "llm"],
        "expected_sql": (
            "SELECT category FROM daily_metrics WHERE city='天津' "
            "GROUP BY category ORDER BY SUM(gmv) DESC LIMIT 1"
        ),
        "answer_contains": ["天津"],
    },
    {
        "id": "c02",
        "question": "最近北京哪个品类 GMV 最高？",
        "modes": ["v1", "llm"],
        "expected_sql": (
            "SELECT category FROM daily_metrics WHERE city='北京' "
            "GROUP BY category ORDER BY SUM(gmv) DESC LIMIT 1"
        ),
        "answer_contains": ["北京"],
    },
    {
        "id": "c03",
        "question": "最近上海哪个品类 GMV 最高？",
        "modes": ["v1", "llm"],
        "expected_sql": (
            "SELECT category FROM daily_metrics WHERE city='上海' "
            "GROUP BY category ORDER BY SUM(gmv) DESC LIMIT 1"
        ),
        "answer_contains": ["上海"],
    },
    {
        "id": "c04",
        "question": "最近广州哪个品类的 GMV 最高？",
        "modes": ["v1", "llm"],
        "expected_sql": (
            "SELECT category FROM daily_metrics WHERE city='广州' "
            "GROUP BY category ORDER BY SUM(gmv) DESC LIMIT 1"
        ),
        "answer_contains": ["广州"],
    },
    # ---- v1 + llm：城市 GMV ----
    {
        "id": "c05",
        "question": "哪个城市的 GMV 最高？",
        "modes": ["v1", "llm"],
        "expected_sql": (
            "SELECT city FROM daily_metrics GROUP BY city ORDER BY SUM(gmv) DESC LIMIT 1"
        ),
    },
    {
        "id": "c06",
        "question": "各城市 GMV 排名怎么样？",
        "modes": ["v1", "llm"],
        "expected_sql": (
            "SELECT city FROM daily_metrics GROUP BY city ORDER BY SUM(gmv) DESC LIMIT 1"
        ),
    },
    # ---- 仅 llm：聚合数值 ----
    {
        "id": "c07",
        "question": "全平台总 GMV 是多少？",
        "modes": ["llm"],
        "expected_sql": "SELECT SUM(gmv) AS total_gmv FROM daily_metrics",
    },
    {
        "id": "c08",
        "question": "天津餐饮品类的总订单量是多少？",
        "modes": ["llm"],
        "expected_sql": (
            "SELECT SUM(orders) AS total_orders FROM daily_metrics "
            "WHERE city='天津' AND category='餐饮'"
        ),
    },
    {
        "id": "c09",
        "question": "北京的总曝光量是多少？",
        "modes": ["llm"],
        "expected_sql": (
            "SELECT SUM(impressions) AS total_impressions FROM daily_metrics WHERE city='北京'"
        ),
    },
    {
        "id": "c10",
        "question": "最近一天全平台的 GMV 是多少？",
        "modes": ["llm"],
        "expected_sql": (
            "SELECT SUM(gmv) AS total_gmv FROM daily_metrics "
            "WHERE date=(SELECT MAX(date) FROM daily_metrics)"
        ),
    },
    # ---- 仅 llm：排序 / 极值 / 派生指标 ----
    {
        "id": "c11",
        "question": "哪个品类的总点击量最多？",
        "modes": ["llm"],
        "expected_sql": (
            "SELECT category FROM daily_metrics GROUP BY category "
            "ORDER BY SUM(clicks) DESC LIMIT 1"
        ),
    },
    {
        "id": "c12",
        "question": "上海订单量最高的品类是什么？",
        "modes": ["llm"],
        "expected_sql": (
            "SELECT category FROM daily_metrics WHERE city='上海' "
            "GROUP BY category ORDER BY SUM(orders) DESC LIMIT 1"
        ),
    },
    {
        "id": "c13",
        "question": "天津 GMV 最低的品类是什么？",
        "modes": ["llm"],
        "expected_sql": (
            "SELECT category FROM daily_metrics WHERE city='天津' "
            "GROUP BY category ORDER BY SUM(gmv) ASC LIMIT 1"
        ),
    },
    {
        "id": "c14",
        "question": "全平台 GMV 排名第二的品类是哪个？",
        "modes": ["llm"],
        "expected_sql": (
            "SELECT category FROM daily_metrics GROUP BY category "
            "ORDER BY SUM(gmv) DESC LIMIT 1 OFFSET 1"
        ),
    },
    {
        "id": "c15",
        "question": "整体点击率（点击除以曝光）最高的城市是哪个？",
        "modes": ["llm"],
        "expected_sql": (
            "SELECT city FROM daily_metrics GROUP BY city "
            "ORDER BY SUM(clicks)*1.0/SUM(impressions) DESC LIMIT 1"
        ),
    },
    {
        "id": "c16",
        "question": "平均客单价（GMV 除以订单数）最高的品类是哪个？",
        "modes": ["llm"],
        "expected_sql": (
            "SELECT category FROM daily_metrics GROUP BY category "
            "ORDER BY SUM(gmv)*1.0/SUM(orders) DESC LIMIT 1"
        ),
    },
]
```


### `evaluation/scoring.py`

- 行数：79 ｜ 大小：3251 bytes ｜ 语言：python

```python
from __future__ import annotations

from typing import Any

"""评测判分：结果集比对（execution accuracy）。

每条 case 配一条「期望 SQL」（ground truth），运行时执行它拿到期望结果集，
再和 agent 实际查到的 rows 比对——不再硬编码期望答案文本，种子数据变了评测依然成立。

比对规则（宽松包含，适配 LLM SQL 形态可变）：
- 列名无关、列序无关：只比单元格的值
- 行序无关：期望结果的每一行，能在实际结果中找到一行「包含它全部单元格值」即算命中
- 数值按两位小数归一（SUM(gmv) 的 332800 与 332800.0 视为相等）

这样「期望 SQL 返回 top-1 行」既能匹配 v1 的全量排序结果（期望行 ⊆ 实际行），
也能匹配 LLM 直接 LIMIT 1 的结果。
"""


def norm_cell(value: Any) -> str:
    """把单元格值归一成可比较的字符串：数值取两位小数，其余 strip 后转 str。"""
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, (int, float)):
        return f"{float(value):.2f}"
    return str(value).strip()


def rows_contain(
    expected: list[dict[str, Any]], actual: list[dict[str, Any]]
) -> bool:
    """期望结果的每一行，都能在实际结果中找到一行包含它全部单元格值（一对一匹配）。"""
    used: set[int] = set()
    for erow in expected:
        evals = [norm_cell(v) for v in erow.values()]
        hit = None
        for i, arow in enumerate(actual):
            if i in used:
                continue
            avals = {norm_cell(v) for v in arow.values()}
            if all(ev in avals for ev in evals):
                hit = i
                break
        if hit is None:
            return False
        used.add(hit)
    return True


def expected_text_entities(expected: list[dict[str, Any]]) -> list[str]:
    """从期望结果第一行提取文本单元格（如品类名/城市名），用于校验回答里提到了关键实体。

    数值不参与回答校验——回答里的 ¥332,800.00 等格式多变，交给结果集比对兜底。
    """
    if not expected:
        return []
    return [str(v).strip() for v in expected[0].values() if isinstance(v, str) and str(v).strip()]


def check_case(case: dict[str, Any], result: dict[str, Any], expected_rows: list[dict[str, Any]]) -> list[str]:
    """返回失败原因列表；空列表表示通过。

    1. 结果集比对（主指标）：agent 查到的 rows 必须包含期望结果集
    2. 回答实体校验（辅指标）：期望结果中的文本实体 + case 自带关键词必须出现在回答里
    """
    failures: list[str] = []
    if not expected_rows:
        failures.append("期望 SQL 返回 0 行——case 配置有误")
        return failures

    rows = result.get("rows") or []
    if not rows_contain(expected_rows, rows):
        failures.append("结果集比对未通过：实际 rows 不包含期望结果")

    answer = result.get("answer", "") or ""
    for needle in expected_text_entities(expected_rows) + list(case.get("answer_contains", [])):
        if needle not in answer:
            failures.append(f"answer 缺少「{needle}」")
    return failures
```


### `evaluation/run_eval.py`

- 行数：179 ｜ 大小：6052 bytes ｜ 语言：python

```python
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
```


### `evaluation/product_cases.py`

- 行数：232 ｜ 大小：9501 bytes ｜ 语言：python

```python
from __future__ import annotations

import time
from typing import Any, Callable

from backend.agents.business_ops import BusinessOpsAgent
from backend.analysis import metrics_catalog, telemetry
from backend.analysis.reports import REQUIRED_SECTIONS, generate_report
from backend.database.connection import init_db

"""产品分析一致性评测（Product Analysis Suite）。

NL2SQL 评测衡量「SQL 查得对不对」；这一套衡量「分析结论是否自洽、报告是否完整」。
它不是与人工标注逐条比对的准确率，而是对可验证性质做校验：

- 贡献度之和 = 总变化（异动归因的可信度锚点）
- 漏斗阶段单调、转化率在 [0,1]
- 分层占比之和 = 1
- 实验：显著性、置信区间、SRM、护栏结论相互一致
- 报告：必填章节齐全、每条建议都有证据
- 指标知识库：核心指标口径字段完整
- 产品指标：埋点聚合返回契约完整

这些检查全部可在无 key、无外部依赖的情况下运行，适合放进 CI。
"""

CheckFn = Callable[[], list[str]]


def _check(fn: CheckFn) -> tuple[bool, list[str]]:
    try:
        failures = fn()
        return (not failures, failures)
    except Exception as e:  # noqa: BLE001 - 评测需要把异常记为失败而不是中断
        return (False, [f"异常：{e}"])


def _anomaly_consistency() -> list[str]:
    r = BusinessOpsAgent().diagnose_anomaly("gmv")
    total = r["change"]["absolute"]
    failures = []
    for key in ("city_contributions", "category_contributions", "cross_contributions"):
        diff = sum(c["change"] for c in r[key]) - total
        if abs(diff) > 1e-6:
            failures.append(f"{key} 贡献额之和与总变化相差 {diff}")
    return failures


def _anomaly_driver() -> list[str]:
    r = BusinessOpsAgent().diagnose_anomaly("gmv")
    failures = []
    if not r["top_drivers"]:
        failures.append("缺少主要驱动维度")
    if not r["evidence"]:
        failures.append("缺少可读证据")
    if r["top_drivers"] and r["change"]["absolute"] != 0:
        top_sign = 1 if r["top_drivers"][0]["change"] >= 0 else -1
        total_sign = 1 if r["change"]["absolute"] >= 0 else -1
        if top_sign != total_sign:
            failures.append("最大驱动项方向与总变化方向不一致，需人工复核")
    return failures


def _funnel_monotonic() -> list[str]:
    r = BusinessOpsAgent().funnel()
    stages = r["stages"]
    failures = []
    values = [s["value"] for s in stages]
    if values != sorted(values, reverse=True):
        failures.append(f"漏斗阶段不单调：{values}")
    for s in stages:
        for key in ("rate_from_prev", "rate_from_top"):
            if not 0 <= s[key] <= 1:
                failures.append(f"{s['label']} 的 {key} 越界：{s[key]}")
    if r["bottleneck"]["key"] not in {s["key"] for s in stages}:
        failures.append("瓶颈环节不在漏斗阶段内")
    return failures


def _segment_consistency() -> list[str]:
    r = BusinessOpsAgent().segment_users()
    failures = []
    if sum(s["user_count"] for s in r["segments"]) != r["total_users"]:
        failures.append("分档用户数之和 != 总用户数")
    if abs(sum(s["gmv_share"] for s in r["segments"]) - 1.0) > 1e-6:
        failures.append("分档 GMV 占比之和 != 1")
    shops = BusinessOpsAgent().segment_shops()
    share = shops["pareto"]["top_20pct_shop_share"]
    if not 0 < share <= 1:
        failures.append(f"商家集中度越界：{share}")
    return failures


def _experiment_ground_truth() -> list[str]:
    """演示数据的已知真值：treatment 客单价 ×1.08，人均 GMV 应显著提升。"""
    r = BusinessOpsAgent().analyze_experiment()
    failures = []
    if r["treatment"]["avg_gmv"] <= r["control"]["avg_gmv"]:
        failures.append("实验组人均 GMV 未高于对照组")
    if not r["statistical_test"]["significant"]:
        failures.append(f"应检测到显著差异，实际 p={r['statistical_test']['p_value']}")
    if r["lift"]["relative"] <= 0:
        failures.append("提升幅度应大于 0")
    return failures


def _experiment_validity() -> list[str]:
    r = BusinessOpsAgent().analyze_experiment()
    failures = []
    ci = r["confidence_interval"]
    lift = r["lift"]["absolute"]
    if not (ci["low"] <= lift <= ci["high"]):
        failures.append("提升幅度不在置信区间内")
    if not ci["excludes_zero"]:
        failures.append("置信区间未排除 0")
    if not r["srm"]["pass"]:
        failures.append("SRM 分流检查未通过")
    if len(r["guardrails"]) < 2:
        failures.append("护栏指标不足 2 个")
    orders = next((g for g in r["guardrails"] if g["key"] == "orders_per_user"), None)
    if orders is None:
        failures.append("缺少人均订单数护栏")
    elif abs(orders["relative"]) > 0.05:
        failures.append(f"人均订单数护栏波动过大：{orders['relative']:.2%}")
    if r["decision"]["status"] not in {"ship", "canary", "hold", "stop", "blocked"}:
        failures.append(f"未知决策状态：{r['decision']['status']}")
    return failures


def _catalog_complete() -> list[str]:
    required = {
        "gmv", "orders", "impressions", "clicks", "ctr", "order_cvr", "aov",
        "arpu", "repurchase_rate", "ab_lift", "ab_p_value", "ab_srm",
        "task_completion_rate", "feedback_csat",
    }
    keys = {m["key"] for m in metrics_catalog.METRIC_CATALOG}
    failures = [f"缺少指标 {k}" for k in sorted(required - keys)]
    for m in metrics_catalog.METRIC_CATALOG:
        for field in ("definition", "formula", "source", "owner", "caveats"):
            if not m.get(field):
                failures.append(f"{m['key']} 缺少字段 {field}")
    if len(metrics_catalog.METRIC_CATALOG) < 12:
        failures.append("指标数量少于 12 个")
    return failures


def _report_complete() -> list[str]:
    r = generate_report("weekly", "gmv", save=False)
    ids = {s["id"] for s in r["sections"]}
    failures = [f"缺少报告章节 {sid}" for sid in REQUIRED_SECTIONS if sid not in ids]
    if "贡献" not in r["markdown"]:
        failures.append("报告缺少异动贡献证据")
    if "合成演示数据" not in r["markdown"]:
        failures.append("报告缺少数据边界声明")
    if not r["summary"]:
        failures.append("报告摘要为空")
    return failures


def _recommendation_evidence() -> list[str]:
    r = generate_report("weekly", "gmv", save=False)
    section = next((s for s in r["sections"] if s["id"] == "recommendations"), None)
    if not section:
        return ["缺少行动建议章节"]
    items = section["data"]["items"]
    if not items:
        return ["行动建议为空"]
    failures = []
    for i, rec in enumerate(items, start=1):
        for field in ("priority", "action", "evidence"):
            if not rec.get(field):
                failures.append(f"第 {i} 条建议缺少 {field}")
    if not any(x["priority"] == "P0" for x in items):
        failures.append("没有 P0 建议，优先级分层不完整")
    return failures


def _telemetry_contract() -> list[str]:
    r = telemetry.product_metrics(days=30)
    required = {
        "task_completion_rate", "tasks", "avg_task_duration_ms",
        "sql_execution_success_rate", "sql_executions",
        "feature_usage", "report_success_rate", "csat", "helpful_rate", "notes",
    }
    return [f"产品指标缺少字段 {k}" for k in sorted(required - set(r))]


CASES: list[tuple[str, str, CheckFn]] = [
    ("anomaly_contribution_consistency", "异动贡献度之和 = 总变化", _anomaly_consistency),
    ("anomaly_driver_evidence", "主要驱动维度与证据方向一致", _anomaly_driver),
    ("funnel_monotonic", "漏斗阶段单调且转化率合法", _funnel_monotonic),
    ("segment_share_consistency", "分层人数/占比自洽", _segment_consistency),
    ("experiment_ground_truth", "实验检测到演示数据已知效应", _experiment_ground_truth),
    ("experiment_validity", "实验置信区间/SRM/护栏/决策自洽", _experiment_validity),
    ("metric_catalog_complete", "指标口径字段完整", _catalog_complete),
    ("report_sections_complete", "报告必填章节与边界声明完整", _report_complete),
    ("recommendation_evidence", "每条行动建议都有证据与优先级", _recommendation_evidence),
    ("telemetry_contract", "产品指标聚合契约完整", _telemetry_contract),
]


def run_product_suite() -> dict[str, Any]:
    """跑分析一致性评测，返回与 NL2SQL 评测一致的 suite 结构，可落库对比。"""
    init_db()
    cases = []
    total_latency = 0.0
    for case_id, name, fn in CASES:
        start = time.perf_counter()
        passed, failures = _check(fn)
        latency_ms = (time.perf_counter() - start) * 1000
        total_latency += latency_ms
        cases.append(
            {
                "case_id": case_id,
                "name": name,
                "passed": passed,
                "failures": failures,
                "latency_ms": round(latency_ms, 1),
            }
        )
    return {
        "mode": "product",
        "model": None,
        "label": "分析一致性 + 产品指标校验",
        "num_cases": len(CASES),
        "passed": sum(1 for c in cases if c["passed"]),
        "cases": cases,
        "total_latency_ms": round(total_latency, 1),
        "input_tokens": 0,
        "output_tokens": 0,
        "cache_read_tokens": 0,
    }
```


### `evaluation/benchmark.py`

- 行数：330 ｜ 大小：12334 bytes ｜ 语言：python

```python
from __future__ import annotations

import json
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

from backend.agents.sql_agent import SqlAgent
from backend.tools.sql_executor import run_query
from backend.validators.evidence_validator import EvidenceStore, EvidenceValidator
from backend.validators.result_validator import validate_rows
from backend.validators.sql_validator import validate_sql
from evaluation.scoring import check_case

"""60 条标准 Benchmark 的加载与评测（模块四）。

三类可运行评测：
1. oracle —— 用每条 case 的期望 SQL 跑「可靠性层」：SQL 校验、结果校验、
   结论证据校验。它衡量的是质量保障机制能否接受正确分析，不是 NL2SQL 能力。
2. v1 —— 让规则 Agent 真实回答 60 个问题，再与期望结果集比对。
   规则只覆盖少数意图，低分是能力边界，不是评测 bug。
3. llm —— 让 LLM Agent 回答（需 key，按条计费；默认只跑少量样本）。

评测维度按用户要求拆成五类；离线无法判断「需求理解」时标为 None，
不把未知伪装成通过。
"""

BENCHMARK_PATH = Path(__file__).resolve().parents[1] / "evals" / "benchmark_60.json"


def load_benchmark(path: str | Path | None = None) -> dict[str, Any]:
    target = Path(path) if path else BENCHMARK_PATH
    return json.loads(target.read_text(encoding="utf-8"))


def _first_numeric(rows: list[dict[str, Any]]) -> float | None:
    for row in rows:
        for value in row.values():
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                return float(value)
    return None


def _rate(values: list[bool]) -> float:
    return round(sum(1 for v in values if v) / len(values), 4) if values else 0.0


def _category_summary(cases: list[dict[str, Any]]) -> list[dict[str, Any]]:
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for case in cases:
        groups[case["category"]].append(case)
    return [
        {
            "category": category,
            "total": len(items),
            "passed": sum(1 for c in items if c["passed"]),
            "accuracy": _rate([c["passed"] for c in items]),
        }
        for category, items in groups.items()
    ]


def run_oracle_suite(limit: int | None = None) -> dict[str, Any]:
    """可靠性层评测：期望 SQL 必须通过 SQL/结果/证据三层校验。"""
    data = load_benchmark()
    cases = data["cases"][: limit or None]
    started = time.perf_counter()
    results: list[dict[str, Any]] = []

    for case in cases:
        checks: dict[str, bool | None] = {}
        failures: list[str] = []

        validation = validate_sql(
            case["expected_sql"],
            question=case["question"],
            metric_key=case.get("metric"),
        )
        checks["sql_correctness"] = validation.passed
        if not validation.passed:
            failures.append(f"SQL 校验失败：{validation.error_message()}")

        rows: list[dict[str, Any]] = []
        try:
            rows = run_query(case["expected_sql"]).rows
        except Exception as exc:  # noqa: BLE001
            failures.append(f"执行失败：{exc}")

        checks["completeness"] = bool(rows)
        if not rows:
            failures.append("结果为空")

        result_validation = validate_rows(rows, metric_key=case.get("metric"))
        if not result_validation["passed"]:
            failures.extend(
                c["message"] for c in result_validation["checks"] if not c["passed"]
            )

        store = EvidenceStore()
        evidence = store.add(
            query=case["expected_sql"],
            rows=rows,
            result_summary=f"返回 {len(rows)} 行",
        )
        value = _first_numeric(rows)
        claim = EvidenceValidator(store).new_claim(
            f"{case['id']} 查询结果 {value}" if value is not None else f"{case['id']} 查询结果",
            evidence_ids=[evidence.evidence_id],
            metric=case.get("metric"),
        )
        claim = EvidenceValidator(store).verify_claim(claim)
        checks["factual_accuracy"] = claim.verified
        checks["traceability"] = bool(evidence.evidence_id)
        checks["requirement_understanding"] = None  # 离线语义判断不可得
        if not claim.verified:
            failures.append("结论证据校验未通过")

        applicable = [v for v in checks.values() if v is not None]
        results.append(
            {
                "case_id": case["id"],
                "category": case["category"],
                "question": case["question"],
                "passed": all(applicable),
                "checks": checks,
                "failures": failures,
                "row_count": len(rows),
            }
        )

    duration = round((time.perf_counter() - started) * 1000, 1)
    return _summarize(
        results,
        mode="benchmark_oracle",
        label="Benchmark 60 · 可靠性层（期望 SQL）",
        model=None,
        duration_ms=duration,
        extra={
            "note": "不调用模型；衡量 SQL/结果/证据三层校验，不代表 NL2SQL 正确率。",
        },
    )


def run_v1_suite(limit: int | None = None) -> dict[str, Any]:
    """规则 Agent 的 60 条评测：执行准确率 + 证据/可追溯覆盖。"""
    data = load_benchmark()
    cases = data["cases"][: limit or None]
    agent = SqlAgent()
    results: list[dict[str, Any]] = []
    total_latency = 0.0

    for case in cases:
        expected_rows = run_query(case["expected_sql"]).rows
        start = time.perf_counter()
        answer = agent.answer(case["question"])
        latency_ms = (time.perf_counter() - start) * 1000
        total_latency += latency_ms

        failures = check_case(case, answer, expected_rows)
        rows = answer.get("rows") or []
        claims = answer.get("claims") or []
        unverified = [c for c in claims if not c.get("verified")]
        trace = answer.get("trace") or {}

        checks: dict[str, bool | None] = {
            "requirement_understanding": answer.get("status") == "ok",
            "sql_correctness": not any("结果集比对" in f for f in failures),
            "factual_accuracy": None if not claims else not unverified,
            "completeness": bool(rows) and bool(answer.get("answer")),
            "traceability": bool(trace.get("trace_id")) and len(trace.get("stages") or []) >= 3,
        }
        applicable = [v for v in checks.values() if v is not None]
        results.append(
            {
                "case_id": case["id"],
                "category": case["category"],
                "question": case["question"],
                "passed": all(applicable),
                "checks": checks,
                "failures": failures,
                "status": answer.get("status"),
                "claim_count": len(claims),
                "unverified_claims": len(unverified),
                "latency_ms": round(latency_ms, 1),
                "trace_id": trace.get("trace_id"),
            }
        )

    return _summarize(
        results,
        mode="benchmark_v1",
        label="Benchmark 60 · 规则 Agent v1",
        model=None,
        duration_ms=round(total_latency, 1),
        extra={
            "note": "规则模式只覆盖少量意图；未覆盖的问题按执行准确率计为失败。",
            "total_latency_ms": round(total_latency, 1),
        },
    )


def run_llm_suite(limit: int = 5) -> dict[str, Any] | None:
    """LLM Agent 的抽样评测。按条计费，默认只跑 5 条。"""
    import os

    if not os.environ.get("ANTHROPIC_API_KEY"):
        return None
    from backend.agents.llm_sql_agent import LlmSqlAgent

    data = load_benchmark()
    cases = data["cases"][: max(1, limit)]
    agent = LlmSqlAgent()
    results: list[dict[str, Any]] = []
    total_latency = 0.0
    total_in = total_out = total_cache = 0

    for case in cases:
        expected_rows = run_query(case["expected_sql"]).rows
        start = time.perf_counter()
        answer = agent.answer(case["question"])
        latency_ms = (time.perf_counter() - start) * 1000
        total_latency += latency_ms
        usage = answer.get("usage") or {}
        total_in += int(usage.get("input_tokens") or 0)
        total_out += int(usage.get("output_tokens") or 0)
        total_cache += int(usage.get("cache_read_input_tokens") or 0)

        failures = check_case(case, answer, expected_rows)
        rows = answer.get("rows") or []
        claims = answer.get("claims") or []
        unverified = [c for c in claims if not c.get("verified")]
        trace = answer.get("trace") or {}
        checks: dict[str, bool | None] = {
            "requirement_understanding": answer.get("status") == "ok",
            "sql_correctness": not any("结果集比对" in f for f in failures),
            "factual_accuracy": None if not claims else not unverified,
            "completeness": bool(rows) and bool(answer.get("answer")),
            "traceability": bool(trace.get("trace_id")) and len(trace.get("stages") or []) >= 3,
        }
        applicable = [v for v in checks.values() if v is not None]
        results.append(
            {
                "case_id": case["id"],
                "category": case["category"],
                "question": case["question"],
                "passed": all(applicable),
                "checks": checks,
                "failures": failures,
                "status": answer.get("status"),
                "claim_count": len(claims),
                "unverified_claims": len(unverified),
                "latency_ms": round(latency_ms, 1),
                "trace_id": trace.get("trace_id"),
            }
        )

    return _summarize(
        results,
        mode="benchmark_llm",
        label=f"Benchmark 60 · LLM Agent（抽样 {len(cases)} 条）",
        model=agent.model,
        duration_ms=round(total_latency, 1),
        extra={
            "note": "抽样运行，按条计费；结果不可外推为全部 60 条的表现。",
            "input_tokens": total_in,
            "output_tokens": total_out,
            "cache_read_tokens": total_cache,
        },
    )


def _summarize(
    results: list[dict[str, Any]],
    *,
    mode: str,
    label: str,
    model: str | None,
    duration_ms: float,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    extra = extra or {}

    def dim(name: str) -> float:
        values = [
            r["checks"][name] for r in results if r.get("checks", {}).get(name) is not None
        ]
        return _rate([bool(v) for v in values])

    claim_total = sum(int(r.get("claim_count") or 0) for r in results)
    claim_unverified = sum(int(r.get("unverified_claims") or 0) for r in results)
    summary = {
        "mode": mode,
        "label": label,
        "model": model,
        "num_cases": len(results),
        "passed": sum(1 for r in results if r["passed"]),
        "accuracy": _rate([r["passed"] for r in results]),
        "dimensions": {
            "requirement_understanding": dim("requirement_understanding"),
            "sql_correctness": dim("sql_correctness"),
            "factual_accuracy": dim("factual_accuracy"),
            "completeness": dim("completeness"),
            "traceability": dim("traceability"),
        },
        "hallucination_rate": (
            round(claim_unverified / claim_total, 4) if claim_total else None
        ),
        "claim_count": claim_total,
        "unverified_claims": claim_unverified,
        "total_latency_ms": round(duration_ms, 1),
        "avg_latency_ms": round(duration_ms / len(results), 1) if results else 0.0,
        "categories": _category_summary(results),
        "cases": results,
        **extra,
    }
    return summary


def run_suite(suite: str, limit: int | None = None) -> dict[str, Any]:
    if suite == "oracle":
        return run_oracle_suite(limit)
    if suite == "v1":
        return run_v1_suite(limit)
    if suite == "llm":
        result = run_llm_suite(limit or 5)
        if result is None:
            raise RuntimeError("未设置 ANTHROPIC_API_KEY，无法运行 LLM 评测")
        return result
    raise ValueError(f"不支持的 suite：{suite}")
```


### `evaluation/experiment_runner.py`

- 行数：570 ｜ 大小：22734 bytes ｜ 语言：python

```python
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
```


### `evals/build_benchmark.py`

- 行数：161 ｜ 大小：17479 bytes ｜ 语言：python

```python
from __future__ import annotations

import json
from pathlib import Path

"""生成 60 条标准 Benchmark（6 类 × 10 条）。

每条 case 带一条可执行的期望 SQL。评测不比对 SQL 文本，而是执行期望 SQL
拿到结果集，再和 Agent 实际结果做 execution accuracy 比对（见
evaluation/scoring.py）。这样种子数据变化后 benchmark 依然成立。

运行：python evals/build_benchmark.py
输出：evals/benchmark_60.json
"""

CUR_START = "2026-09-12"
BASE_START = "2026-09-09"
BASE_END = "2026-09-12"

ANOMALY_DELTA = (
    f"SUM(CASE WHEN date >= '{CUR_START}' THEN __M__ ELSE 0 END) - "
    f"SUM(CASE WHEN date >= '{BASE_START}' AND date < '{CUR_START}' THEN __M__ ELSE 0 END)"
)

CASES: list[dict] = []


def add(category: str, question: str, sql: str, metric: str | None, tables: list[str],
        difficulty: str = "easy", checks: list[str] | None = None) -> None:
    prefix = {
        "基础指标查询": "basic",
        "多表关联分析": "join",
        "时间趋势分析": "trend",
        "异常归因": "anomaly",
        "用户行为分析": "behavior",
        "复杂业务问题": "complex",
    }[category]
    number = sum(1 for c in CASES if c["category"] == category) + 1
    CASES.append(
        {
            "id": f"{prefix}-{number:02d}",
            "category": category,
            "question": question,
            "expected_sql": " ".join(sql.split()),
            "metric": metric,
            "tables": tables,
            "difficulty": difficulty,
            "checks": checks or ["sql_valid", "non_empty", "evidence_verified"],
        }
    )


# ---------------- 1. 基础指标查询 ----------------
B = "基础指标查询"
add(B, "最近 7 天 GMV 合计是多少？", "SELECT SUM(gmv) AS total_gmv FROM daily_metrics", "gmv", ["daily_metrics"])
add(B, "哪个城市的 GMV 最高？", "SELECT city, SUM(gmv) AS total_gmv FROM daily_metrics GROUP BY city ORDER BY total_gmv DESC LIMIT 1", "gmv", ["daily_metrics"])
add(B, "哪个品类的 GMV 最高？", "SELECT category, SUM(gmv) AS total_gmv FROM daily_metrics GROUP BY category ORDER BY total_gmv DESC LIMIT 1", "gmv", ["daily_metrics"])
add(B, "最近 7 天总订单量是多少？", "SELECT SUM(orders) AS total_orders FROM daily_metrics", "orders", ["daily_metrics"])
add(B, "最近 7 天总点击量是多少？", "SELECT SUM(clicks) AS total_clicks FROM daily_metrics", "clicks", ["daily_metrics"])
add(B, "最近 7 天总曝光量是多少？", "SELECT SUM(impressions) AS total_impressions FROM daily_metrics", "impressions", ["daily_metrics"])
add(B, "最近 7 天整体客单价是多少？", "SELECT ROUND(SUM(gmv) * 1.0 / SUM(orders), 2) AS aov FROM daily_metrics", "aov", ["daily_metrics"])
add(B, "最近 7 天整体点击率是多少？", "SELECT ROUND(SUM(clicks) * 1.0 / SUM(impressions), 4) AS ctr FROM daily_metrics", "ctr", ["daily_metrics"])
add(B, "最近 7 天下单转化率是多少？", "SELECT ROUND(SUM(orders) * 1.0 / SUM(clicks), 4) AS order_cvr FROM daily_metrics", "order_cvr", ["daily_metrics"])
add(B, "天津最近 7 天 GMV 是多少？", "SELECT city, SUM(gmv) AS total_gmv FROM daily_metrics WHERE city = '天津' GROUP BY city", "gmv", ["daily_metrics"])

# ---------------- 2. 多表关联分析 ----------------
J = "多表关联分析"
add(J, "按支付成功订单看，GMV 最高的商家是谁？", "SELECT s.shop_name, SUM(o.total_amount) AS gmv FROM orders o JOIN shops s ON o.shop_id = s.shop_id WHERE o.pay_status = 'success' GROUP BY s.shop_id ORDER BY gmv DESC LIMIT 1", "gmv", ["orders", "shops"], "medium")
add(J, "每个城市有多少用户？", "SELECT city, COUNT(*) AS users FROM users GROUP BY city ORDER BY users DESC", None, ["users"], "easy")
add(J, "最近 7 天人均 GMV 是多少？", "SELECT ROUND(SUM(o.total_amount) * 1.0 / COUNT(DISTINCT o.user_id), 2) AS arpu FROM orders o WHERE o.pay_status = 'success'", "arpu", ["orders"], "medium")
add(J, "有多少用户下过至少两单？", "SELECT COUNT(*) AS repeat_users FROM (SELECT user_id FROM orders WHERE pay_status = 'success' GROUP BY user_id HAVING COUNT(*) >= 2)", "repurchase_rate", ["orders"], "medium")
add(J, "支付流水里支付成功率是多少？", "SELECT ROUND(SUM(CASE WHEN pay_status = 'success' THEN 1 ELSE 0 END) * 1.0 / COUNT(*), 4) AS success_rate FROM payments", None, ["payments"], "medium")
add(J, "订单明细里哪个品类的商品件数最多？", "SELECT p.category, SUM(oi.quantity) AS qty FROM order_items oi JOIN products p ON oi.product_id = p.product_id GROUP BY p.category ORDER BY qty DESC LIMIT 1", None, ["order_items", "products"], "medium")
add(J, "每个城市有多少商家？", "SELECT city, COUNT(*) AS shops FROM shops GROUP BY city ORDER BY shops DESC", None, ["shops"], "easy")
add(J, "用户按渠道如何分布？", "SELECT channel, COUNT(*) AS users FROM users GROUP BY channel ORDER BY users DESC", None, ["users"], "easy")
add(J, "有多少订单发生了退款？", "SELECT COUNT(*) AS refunded_orders FROM orders WHERE refund_amount > 0", "orders", ["orders"], "easy")
add(J, "实验分组各有多少用户？", "SELECT variant, COUNT(*) AS users FROM experiment_assignments GROUP BY variant ORDER BY variant", "ab_lift", ["experiment_assignments"], "easy")

# ---------------- 3. 时间趋势分析 ----------------
T = "时间趋势分析"
add(T, "最近 7 天每天 GMV 是多少？", "SELECT date, SUM(gmv) AS gmv FROM daily_metrics GROUP BY date ORDER BY date", "gmv", ["daily_metrics"], "easy")
add(T, "最近 7 天每天订单量是多少？", "SELECT date, SUM(orders) AS orders FROM daily_metrics GROUP BY date ORDER BY date", "orders", ["daily_metrics"], "easy")
add(T, "最近 7 天每天点击率是多少？", "SELECT date, ROUND(SUM(clicks) * 1.0 / SUM(impressions), 4) AS ctr FROM daily_metrics GROUP BY date ORDER BY date", "ctr", ["daily_metrics"])
add(T, "最近 3 天相比前 3 天 GMV 变化了多少？", f"WITH cur AS (SELECT SUM(gmv) v FROM daily_metrics WHERE date >= '{CUR_START}'), base AS (SELECT SUM(gmv) v FROM daily_metrics WHERE date >= '{BASE_START}' AND date < '{BASE_END}') SELECT ROUND((cur.v - base.v) * 1.0 / base.v, 4) AS relative_change FROM cur, base", "gmv", ["daily_metrics"], "medium")
add(T, "哪一天的 GMV 最高？", "SELECT date, SUM(gmv) AS gmv FROM daily_metrics GROUP BY date ORDER BY gmv DESC LIMIT 1", "gmv", ["daily_metrics"])
add(T, "哪一天的 GMV 最低？", "SELECT date, SUM(gmv) AS gmv FROM daily_metrics GROUP BY date ORDER BY gmv ASC LIMIT 1", "gmv", ["daily_metrics"])
add(T, "每天客单价如何变化？", "SELECT date, ROUND(SUM(gmv) * 1.0 / SUM(orders), 2) AS aov FROM daily_metrics GROUP BY date ORDER BY date", "aov", ["daily_metrics"], "medium")
add(T, "GMV 的累计走势是怎样的？", "SELECT date, SUM(SUM(gmv)) OVER (ORDER BY date) AS cumulative_gmv FROM daily_metrics GROUP BY date ORDER BY date", "gmv", ["daily_metrics"], "hard")
add(T, "最近 7 天每天点击量是多少？", "SELECT date, SUM(clicks) AS clicks FROM daily_metrics GROUP BY date ORDER BY date", "clicks", ["daily_metrics"])
add(T, "最近 7 天每天曝光量是多少？", "SELECT date, SUM(impressions) AS impressions FROM daily_metrics GROUP BY date ORDER BY date", "impressions", ["daily_metrics"])

# ---------------- 4. 异常归因 ----------------
A = "异常归因"
add(A, "最近 3 天 GMV 相比前 3 天变化了多少？", f"WITH cur AS (SELECT SUM(gmv) v FROM daily_metrics WHERE date >= '{CUR_START}'), base AS (SELECT SUM(gmv) v FROM daily_metrics WHERE date >= '{BASE_START}' AND date < '{BASE_END}') SELECT ROUND((cur.v - base.v) * 1.0 / base.v, 4) AS relative_change FROM cur, base", "gmv", ["daily_metrics"], "medium")
add(A, "最近 3 天哪个城市对 GMV 变化拖累最大？", f"SELECT city, {ANOMALY_DELTA.replace('__M__', 'gmv')} AS change_amt FROM daily_metrics GROUP BY city ORDER BY change_amt ASC LIMIT 1", "gmv", ["daily_metrics"], "hard")
add(A, "最近 3 天哪个品类对 GMV 变化拖累最大？", f"SELECT category, {ANOMALY_DELTA.replace('__M__', 'gmv')} AS change_amt FROM daily_metrics GROUP BY category ORDER BY change_amt ASC LIMIT 1", "gmv", ["daily_metrics"], "hard")
add(A, "最近 3 天城市×品类组合里哪个拖累最大？", f"SELECT city, category, {ANOMALY_DELTA.replace('__M__', 'gmv')} AS change_amt FROM daily_metrics GROUP BY city, category ORDER BY change_amt ASC LIMIT 1", "gmv", ["daily_metrics"], "hard")
add(A, "最近 3 天订单量相比前 3 天变化了多少？", f"WITH cur AS (SELECT SUM(orders) v FROM daily_metrics WHERE date >= '{CUR_START}'), base AS (SELECT SUM(orders) v FROM daily_metrics WHERE date >= '{BASE_START}' AND date < '{BASE_END}') SELECT ROUND((cur.v - base.v) * 1.0 / base.v, 4) AS relative_change FROM cur, base", "orders", ["daily_metrics"], "medium")
add(A, "最近 3 天点击量相比前 3 天变化了多少？", f"WITH cur AS (SELECT SUM(clicks) v FROM daily_metrics WHERE date >= '{CUR_START}'), base AS (SELECT SUM(clicks) v FROM daily_metrics WHERE date >= '{BASE_START}' AND date < '{BASE_END}') SELECT ROUND((cur.v - base.v) * 1.0 / base.v, 4) AS relative_change FROM cur, base", "clicks", ["daily_metrics"], "medium")
add(A, "最近 3 天曝光量相比前 3 天变化了多少？", f"WITH cur AS (SELECT SUM(impressions) v FROM daily_metrics WHERE date >= '{CUR_START}'), base AS (SELECT SUM(impressions) v FROM daily_metrics WHERE date >= '{BASE_START}' AND date < '{BASE_END}') SELECT ROUND((cur.v - base.v) * 1.0 / base.v, 4) AS relative_change FROM cur, base", "impressions", ["daily_metrics"], "medium")
add(A, "城市维度的贡献额加起来等于总变化吗？各城市贡献合计是多少？", f"SELECT SUM(delta) AS total_delta FROM (SELECT city, {ANOMALY_DELTA.replace('__M__', 'gmv')} AS delta FROM daily_metrics GROUP BY city)", "gmv", ["daily_metrics"], "hard")
add(A, "最近 3 天有多少个城市×品类组合是负贡献？", f"SELECT COUNT(*) AS negative_drivers FROM (SELECT city, category, {ANOMALY_DELTA.replace('__M__', 'gmv')} AS delta FROM daily_metrics GROUP BY city, category) WHERE delta < 0", "gmv", ["daily_metrics"], "hard")
add(A, "最近 3 天 GMV 下降最明显的城市是哪个？", f"SELECT city, {ANOMALY_DELTA.replace('__M__', 'gmv')} AS change_amt FROM daily_metrics GROUP BY city ORDER BY change_amt ASC LIMIT 1", "gmv", ["daily_metrics"], "medium")

# ---------------- 5. 用户行为分析 ----------------
U = "用户行为分析"
add(U, "最近 7 天漏斗各环节的量是多少？", "SELECT SUM(impressions) AS impressions, SUM(clicks) AS clicks, SUM(orders) AS orders FROM daily_metrics", "orders", ["daily_metrics"], "medium")
add(U, "最近 7 天点击率和下单转化率分别是多少？", "SELECT ROUND(SUM(clicks) * 1.0 / SUM(impressions), 4) AS ctr, ROUND(SUM(orders) * 1.0 / SUM(clicks), 4) AS order_cvr FROM daily_metrics", "order_cvr", ["daily_metrics"], "medium")
add(U, "用户的复购率是多少？", "SELECT ROUND(1.0 * COUNT(CASE WHEN cnt >= 2 THEN 1 END) / COUNT(*), 4) AS repurchase_rate FROM (SELECT user_id, COUNT(*) AS cnt FROM orders WHERE pay_status = 'success' GROUP BY user_id)", "repurchase_rate", ["orders"], "medium")
add(U, "有多少用户只下过一单？", "SELECT COUNT(*) AS one_order_users FROM (SELECT user_id FROM orders WHERE pay_status = 'success' GROUP BY user_id HAVING COUNT(*) = 1)", "orders", ["orders"], "medium")
add(U, "按 GMV 把用户分成高价值、中价值、低价值三档，各有多少人？", "SELECT CASE WHEN total >= 2000 THEN '高价值' WHEN total >= 800 THEN '中价值' ELSE '低价值' END AS tier, COUNT(*) AS users FROM (SELECT user_id, SUM(total_amount) AS total FROM orders WHERE pay_status = 'success' GROUP BY user_id) GROUP BY tier", "gmv", ["orders"], "hard")
add(U, "GMV 最高的用户是谁？", "SELECT user_id, SUM(total_amount) AS gmv FROM orders WHERE pay_status = 'success' GROUP BY user_id ORDER BY gmv DESC LIMIT 1", "gmv", ["orders"], "easy")
add(U, "每个城市的下单用户数是多少？", "SELECT u.city, COUNT(DISTINCT o.user_id) AS active_users FROM orders o JOIN users u ON o.user_id = u.user_id WHERE o.pay_status = 'success' GROUP BY u.city ORDER BY active_users DESC", "active_users", ["orders", "users"], "medium")
add(U, "用户下单次数的分布是怎样的？", "SELECT cnt AS order_count, COUNT(*) AS users FROM (SELECT user_id, COUNT(*) AS cnt FROM orders WHERE pay_status = 'success' GROUP BY user_id) GROUP BY cnt ORDER BY cnt", "orders", ["orders"], "medium")
add(U, "最近一天有多少活跃下单用户？", "SELECT order_date, COUNT(DISTINCT user_id) AS active_users FROM orders WHERE pay_status = 'success' GROUP BY order_date ORDER BY order_date DESC LIMIT 1", "active_users", ["orders"], "easy")
add(U, "前 20% 商家贡献了多少 GMV？", "WITH shop_gmv AS (SELECT shop_id, SUM(total_amount) AS gmv FROM orders WHERE pay_status = 'success' GROUP BY shop_id), ranked AS (SELECT gmv, ROW_NUMBER() OVER (ORDER BY gmv DESC) AS rn, COUNT(*) OVER () AS n FROM shop_gmv) SELECT ROUND(SUM(CASE WHEN rn <= CAST(n * 0.2 AS INT) THEN gmv ELSE 0 END) * 1.0 / SUM(gmv), 4) AS top20_share FROM ranked", "shop_pareto", ["orders"], "hard")

# ---------------- 6. 复杂业务问题 ----------------
C = "复杂业务问题"
add(C, "实验组人均 GMV 相对对照组提升了多少？", "SELECT ROUND((AVG(CASE WHEN a.variant = 'treatment' THEN t.gmv END) - AVG(CASE WHEN a.variant = 'control' THEN t.gmv END)) / AVG(CASE WHEN a.variant = 'control' THEN t.gmv END), 4) AS lift FROM (SELECT user_id, SUM(total_amount) AS gmv FROM orders WHERE pay_status = 'success' GROUP BY user_id) t JOIN experiment_assignments a ON a.user_id = t.user_id", "ab_lift", ["orders", "experiment_assignments"], "hard")
add(C, "实验的样本分流比例是否正常？两组各多少人？", "SELECT variant, COUNT(*) AS users FROM experiment_assignments GROUP BY variant ORDER BY variant", "ab_lift", ["experiment_assignments"], "medium")
add(C, "实验两组的人均订单数分别是多少？护栏指标是否稳定？", "WITH per_user AS (SELECT a.variant, t.user_id, COUNT(*) AS orders FROM orders t JOIN experiment_assignments a ON a.user_id = t.user_id WHERE t.pay_status = 'success' GROUP BY a.variant, t.user_id) SELECT variant, ROUND(AVG(orders), 4) AS orders_per_user FROM per_user GROUP BY variant", "ab_lift", ["orders", "experiment_assignments"], "hard")
add(C, "哪个城市的下单转化率最差？", "SELECT city, ROUND(SUM(orders) * 1.0 / SUM(clicks), 4) AS order_cvr FROM daily_metrics GROUP BY city ORDER BY order_cvr ASC LIMIT 1", "order_cvr", ["daily_metrics"], "medium")
add(C, "哪个品类的客单价最高？", "SELECT category, ROUND(SUM(gmv) * 1.0 / SUM(orders), 2) AS aov FROM daily_metrics GROUP BY category ORDER BY aov DESC LIMIT 1", "aov", ["daily_metrics"], "medium")
add(C, "各城市 GMV 占比是多少？", "SELECT city, ROUND(SUM(gmv) * 1.0 / (SELECT SUM(gmv) FROM daily_metrics), 4) AS share FROM daily_metrics GROUP BY city ORDER BY share DESC", "gmv", ["daily_metrics"], "medium")
add(C, "商家数量最多的城市是哪个？供给是否集中？", "SELECT city, COUNT(*) AS shops FROM shops GROUP BY city ORDER BY shops DESC LIMIT 1", None, ["shops"], "medium")
add(C, "最近 7 天的 GMV、订单量和客单价汇总是什么？", "SELECT SUM(gmv) AS gmv, SUM(orders) AS orders, ROUND(SUM(gmv) * 1.0 / SUM(orders), 2) AS aov FROM daily_metrics", "gmv", ["daily_metrics"], "medium")
add(C, "最近 3 天 GMV 和订单量的变化方向一致吗？", f"WITH cur AS (SELECT SUM(gmv) g, SUM(orders) o FROM daily_metrics WHERE date >= '{CUR_START}'), base AS (SELECT SUM(gmv) g, SUM(orders) o FROM daily_metrics WHERE date >= '{BASE_START}' AND date < '{BASE_END}') SELECT ROUND((cur.g - base.g) * 1.0 / base.g, 4) AS gmv_change, ROUND((cur.o - base.o) * 1.0 / base.o, 4) AS orders_change FROM cur, base", "gmv", ["daily_metrics"], "hard")
add(C, "城市×品类里 GMV 最高的组合是哪个？", "SELECT city, category, SUM(gmv) AS gmv FROM daily_metrics GROUP BY city, category ORDER BY gmv DESC LIMIT 1", "gmv", ["daily_metrics"], "medium")


def build() -> dict:
    categories = sorted({c["category"] for c in CASES})
    counts = {cat: sum(1 for c in CASES if c["category"] == cat) for cat in categories}
    assert len(CASES) == 60, f"expected 60 cases, got {len(CASES)}"
    assert all(v == 10 for v in counts.values()), counts
    assert len({c["id"] for c in CASES}) == 60
    return {
        "name": "DataInsight Studio Benchmark 60",
        "version": "1.0",
        "created_at": "2026-12-02",
        "description": (
            "6 类场景 × 10 条。每条包含可执行期望 SQL，评测使用结果集比对"
            "（execution accuracy），不比对 SQL 文本。数据为合成演示数据。"
        ),
        "data_window": {"start": "2026-09-08", "end": "2026-09-14"},
        "categories": [
            {"name": cat, "count": counts[cat]} for cat in [
                "基础指标查询", "多表关联分析", "时间趋势分析",
                "异常归因", "用户行为分析", "复杂业务问题",
            ]
        ],
        "cases": CASES,
    }


if __name__ == "__main__":
    output = Path(__file__).resolve().parent / "benchmark_60.json"
    payload = build()
    output.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote {len(payload['cases'])} cases to {output}")
```


### `evals/benchmark_60.json`

- 行数：1003 ｜ 大小：31968 bytes ｜ 语言：json

```json
{
  "name": "DataInsight Studio Benchmark 60",
  "version": "1.0",
  "created_at": "2026-12-02",
  "description": "6 类场景 × 10 条。每条包含可执行期望 SQL，评测使用结果集比对（execution accuracy），不比对 SQL 文本。数据为合成演示数据。",
  "data_window": {
    "start": "2026-09-08",
    "end": "2026-09-14"
  },
  "categories": [
    {
      "name": "基础指标查询",
      "count": 10
    },
    {
      "name": "多表关联分析",
      "count": 10
    },
    {
      "name": "时间趋势分析",
      "count": 10
    },
    {
      "name": "异常归因",
      "count": 10
    },
    {
      "name": "用户行为分析",
      "count": 10
    },
    {
      "name": "复杂业务问题",
      "count": 10
    }
  ],
  "cases": [
    {
      "id": "basic-01",
      "category": "基础指标查询",
      "question": "最近 7 天 GMV 合计是多少？",
      "expected_sql": "SELECT SUM(gmv) AS total_gmv FROM daily_metrics",
      "metric": "gmv",
      "tables": [
        "daily_metrics"
      ],
      "difficulty": "easy",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "basic-02",
      "category": "基础指标查询",
      "question": "哪个城市的 GMV 最高？",
      "expected_sql": "SELECT city, SUM(gmv) AS total_gmv FROM daily_metrics GROUP BY city ORDER BY total_gmv DESC LIMIT 1",
      "metric": "gmv",
      "tables": [
        "daily_metrics"
      ],
      "difficulty": "easy",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "basic-03",
      "category": "基础指标查询",
      "question": "哪个品类的 GMV 最高？",
      "expected_sql": "SELECT category, SUM(gmv) AS total_gmv FROM daily_metrics GROUP BY category ORDER BY total_gmv DESC LIMIT 1",
      "metric": "gmv",
      "tables": [
        "daily_metrics"
      ],
      "difficulty": "easy",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "basic-04",
      "category": "基础指标查询",
      "question": "最近 7 天总订单量是多少？",
      "expected_sql": "SELECT SUM(orders) AS total_orders FROM daily_metrics",
      "metric": "orders",
      "tables": [
        "daily_metrics"
      ],
      "difficulty": "easy",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "basic-05",
      "category": "基础指标查询",
      "question": "最近 7 天总点击量是多少？",
      "expected_sql": "SELECT SUM(clicks) AS total_clicks FROM daily_metrics",
      "metric": "clicks",
      "tables": [
        "daily_metrics"
      ],
      "difficulty": "easy",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "basic-06",
      "category": "基础指标查询",
      "question": "最近 7 天总曝光量是多少？",
      "expected_sql": "SELECT SUM(impressions) AS total_impressions FROM daily_metrics",
      "metric": "impressions",
      "tables": [
        "daily_metrics"
      ],
      "difficulty": "easy",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "basic-07",
      "category": "基础指标查询",
      "question": "最近 7 天整体客单价是多少？",
      "expected_sql": "SELECT ROUND(SUM(gmv) * 1.0 / SUM(orders), 2) AS aov FROM daily_metrics",
      "metric": "aov",
      "tables": [
        "daily_metrics"
      ],
      "difficulty": "easy",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "basic-08",
      "category": "基础指标查询",
      "question": "最近 7 天整体点击率是多少？",
      "expected_sql": "SELECT ROUND(SUM(clicks) * 1.0 / SUM(impressions), 4) AS ctr FROM daily_metrics",
      "metric": "ctr",
      "tables": [
        "daily_metrics"
      ],
      "difficulty": "easy",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "basic-09",
      "category": "基础指标查询",
      "question": "最近 7 天下单转化率是多少？",
      "expected_sql": "SELECT ROUND(SUM(orders) * 1.0 / SUM(clicks), 4) AS order_cvr FROM daily_metrics",
      "metric": "order_cvr",
      "tables": [
        "daily_metrics"
      ],
      "difficulty": "easy",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "basic-10",
      "category": "基础指标查询",
      "question": "天津最近 7 天 GMV 是多少？",
      "expected_sql": "SELECT city, SUM(gmv) AS total_gmv FROM daily_metrics WHERE city = '天津' GROUP BY city",
      "metric": "gmv",
      "tables": [
        "daily_metrics"
      ],
      "difficulty": "easy",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "join-01",
      "category": "多表关联分析",
      "question": "按支付成功订单看，GMV 最高的商家是谁？",
      "expected_sql": "SELECT s.shop_name, SUM(o.total_amount) AS gmv FROM orders o JOIN shops s ON o.shop_id = s.shop_id WHERE o.pay_status = 'success' GROUP BY s.shop_id ORDER BY gmv DESC LIMIT 1",
      "metric": "gmv",
      "tables": [
        "orders",
        "shops"
      ],
      "difficulty": "medium",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "join-02",
      "category": "多表关联分析",
      "question": "每个城市有多少用户？",
      "expected_sql": "SELECT city, COUNT(*) AS users FROM users GROUP BY city ORDER BY users DESC",
      "metric": null,
      "tables": [
        "users"
      ],
      "difficulty": "easy",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "join-03",
      "category": "多表关联分析",
      "question": "最近 7 天人均 GMV 是多少？",
      "expected_sql": "SELECT ROUND(SUM(o.total_amount) * 1.0 / COUNT(DISTINCT o.user_id), 2) AS arpu FROM orders o WHERE o.pay_status = 'success'",
      "metric": "arpu",
      "tables": [
        "orders"
      ],
      "difficulty": "medium",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "join-04",
      "category": "多表关联分析",
      "question": "有多少用户下过至少两单？",
      "expected_sql": "SELECT COUNT(*) AS repeat_users FROM (SELECT user_id FROM orders WHERE pay_status = 'success' GROUP BY user_id HAVING COUNT(*) >= 2)",
      "metric": "repurchase_rate",
      "tables": [
        "orders"
      ],
      "difficulty": "medium",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "join-05",
      "category": "多表关联分析",
      "question": "支付流水里支付成功率是多少？",
      "expected_sql": "SELECT ROUND(SUM(CASE WHEN pay_status = 'success' THEN 1 ELSE 0 END) * 1.0 / COUNT(*), 4) AS success_rate FROM payments",
      "metric": null,
      "tables": [
        "payments"
      ],
      "difficulty": "medium",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "join-06",
      "category": "多表关联分析",
      "question": "订单明细里哪个品类的商品件数最多？",
      "expected_sql": "SELECT p.category, SUM(oi.quantity) AS qty FROM order_items oi JOIN products p ON oi.product_id = p.product_id GROUP BY p.category ORDER BY qty DESC LIMIT 1",
      "metric": null,
      "tables": [
        "order_items",
        "products"
      ],
      "difficulty": "medium",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "join-07",
      "category": "多表关联分析",
      "question": "每个城市有多少商家？",
      "expected_sql": "SELECT city, COUNT(*) AS shops FROM shops GROUP BY city ORDER BY shops DESC",
      "metric": null,
      "tables": [
        "shops"
      ],
      "difficulty": "easy",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "join-08",
      "category": "多表关联分析",
      "question": "用户按渠道如何分布？",
      "expected_sql": "SELECT channel, COUNT(*) AS users FROM users GROUP BY channel ORDER BY users DESC",
      "metric": null,
      "tables": [
        "users"
      ],
      "difficulty": "easy",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "join-09",
      "category": "多表关联分析",
      "question": "有多少订单发生了退款？",
      "expected_sql": "SELECT COUNT(*) AS refunded_orders FROM orders WHERE refund_amount > 0",
      "metric": "orders",
      "tables": [
        "orders"
      ],
      "difficulty": "easy",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "join-10",
      "category": "多表关联分析",
      "question": "实验分组各有多少用户？",
      "expected_sql": "SELECT variant, COUNT(*) AS users FROM experiment_assignments GROUP BY variant ORDER BY variant",
      "metric": "ab_lift",
      "tables": [
        "experiment_assignments"
      ],
      "difficulty": "easy",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "trend-01",
      "category": "时间趋势分析",
      "question": "最近 7 天每天 GMV 是多少？",
      "expected_sql": "SELECT date, SUM(gmv) AS gmv FROM daily_metrics GROUP BY date ORDER BY date",
      "metric": "gmv",
      "tables": [
        "daily_metrics"
      ],
      "difficulty": "easy",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "trend-02",
      "category": "时间趋势分析",
      "question": "最近 7 天每天订单量是多少？",
      "expected_sql": "SELECT date, SUM(orders) AS orders FROM daily_metrics GROUP BY date ORDER BY date",
      "metric": "orders",
      "tables": [
        "daily_metrics"
      ],
      "difficulty": "easy",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "trend-03",
      "category": "时间趋势分析",
      "question": "最近 7 天每天点击率是多少？",
      "expected_sql": "SELECT date, ROUND(SUM(clicks) * 1.0 / SUM(impressions), 4) AS ctr FROM daily_metrics GROUP BY date ORDER BY date",
      "metric": "ctr",
      "tables": [
        "daily_metrics"
      ],
      "difficulty": "easy",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "trend-04",
      "category": "时间趋势分析",
      "question": "最近 3 天相比前 3 天 GMV 变化了多少？",
      "expected_sql": "WITH cur AS (SELECT SUM(gmv) v FROM daily_metrics WHERE date >= '2026-09-12'), base AS (SELECT SUM(gmv) v FROM daily_metrics WHERE date >= '2026-09-09' AND date < '2026-09-12') SELECT ROUND((cur.v - base.v) * 1.0 / base.v, 4) AS relative_change FROM cur, base",
      "metric": "gmv",
      "tables": [
        "daily_metrics"
      ],
      "difficulty": "medium",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "trend-05",
      "category": "时间趋势分析",
      "question": "哪一天的 GMV 最高？",
      "expected_sql": "SELECT date, SUM(gmv) AS gmv FROM daily_metrics GROUP BY date ORDER BY gmv DESC LIMIT 1",
      "metric": "gmv",
      "tables": [
        "daily_metrics"
      ],
      "difficulty": "easy",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "trend-06",
      "category": "时间趋势分析",
      "question": "哪一天的 GMV 最低？",
      "expected_sql": "SELECT date, SUM(gmv) AS gmv FROM daily_metrics GROUP BY date ORDER BY gmv ASC LIMIT 1",
      "metric": "gmv",
      "tables": [
        "daily_metrics"
      ],
      "difficulty": "easy",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "trend-07",
      "category": "时间趋势分析",
      "question": "每天客单价如何变化？",
      "expected_sql": "SELECT date, ROUND(SUM(gmv) * 1.0 / SUM(orders), 2) AS aov FROM daily_metrics GROUP BY date ORDER BY date",
      "metric": "aov",
      "tables": [
        "daily_metrics"
      ],
      "difficulty": "medium",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "trend-08",
      "category": "时间趋势分析",
      "question": "GMV 的累计走势是怎样的？",
      "expected_sql": "SELECT date, SUM(SUM(gmv)) OVER (ORDER BY date) AS cumulative_gmv FROM daily_metrics GROUP BY date ORDER BY date",
      "metric": "gmv",
      "tables": [
        "daily_metrics"
      ],
      "difficulty": "hard",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "trend-09",
      "category": "时间趋势分析",
      "question": "最近 7 天每天点击量是多少？",
      "expected_sql": "SELECT date, SUM(clicks) AS clicks FROM daily_metrics GROUP BY date ORDER BY date",
      "metric": "clicks",
      "tables": [
        "daily_metrics"
      ],
      "difficulty": "easy",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "trend-10",
      "category": "时间趋势分析",
      "question": "最近 7 天每天曝光量是多少？",
      "expected_sql": "SELECT date, SUM(impressions) AS impressions FROM daily_metrics GROUP BY date ORDER BY date",
      "metric": "impressions",
      "tables": [
        "daily_metrics"
      ],
      "difficulty": "easy",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "anomaly-01",
      "category": "异常归因",
      "question": "最近 3 天 GMV 相比前 3 天变化了多少？",
      "expected_sql": "WITH cur AS (SELECT SUM(gmv) v FROM daily_metrics WHERE date >= '2026-09-12'), base AS (SELECT SUM(gmv) v FROM daily_metrics WHERE date >= '2026-09-09' AND date < '2026-09-12') SELECT ROUND((cur.v - base.v) * 1.0 / base.v, 4) AS relative_change FROM cur, base",
      "metric": "gmv",
      "tables": [
        "daily_metrics"
      ],
      "difficulty": "medium",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "anomaly-02",
      "category": "异常归因",
      "question": "最近 3 天哪个城市对 GMV 变化拖累最大？",
      "expected_sql": "SELECT city, SUM(CASE WHEN date >= '2026-09-12' THEN gmv ELSE 0 END) - SUM(CASE WHEN date >= '2026-09-09' AND date < '2026-09-12' THEN gmv ELSE 0 END) AS change_amt FROM daily_metrics GROUP BY city ORDER BY change_amt ASC LIMIT 1",
      "metric": "gmv",
      "tables": [
        "daily_metrics"
      ],
      "difficulty": "hard",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "anomaly-03",
      "category": "异常归因",
      "question": "最近 3 天哪个品类对 GMV 变化拖累最大？",
      "expected_sql": "SELECT category, SUM(CASE WHEN date >= '2026-09-12' THEN gmv ELSE 0 END) - SUM(CASE WHEN date >= '2026-09-09' AND date < '2026-09-12' THEN gmv ELSE 0 END) AS change_amt FROM daily_metrics GROUP BY category ORDER BY change_amt ASC LIMIT 1",
      "metric": "gmv",
      "tables": [
        "daily_metrics"
      ],
      "difficulty": "hard",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "anomaly-04",
      "category": "异常归因",
      "question": "最近 3 天城市×品类组合里哪个拖累最大？",
      "expected_sql": "SELECT city, category, SUM(CASE WHEN date >= '2026-09-12' THEN gmv ELSE 0 END) - SUM(CASE WHEN date >= '2026-09-09' AND date < '2026-09-12' THEN gmv ELSE 0 END) AS change_amt FROM daily_metrics GROUP BY city, category ORDER BY change_amt ASC LIMIT 1",
      "metric": "gmv",
      "tables": [
        "daily_metrics"
      ],
      "difficulty": "hard",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "anomaly-05",
      "category": "异常归因",
      "question": "最近 3 天订单量相比前 3 天变化了多少？",
      "expected_sql": "WITH cur AS (SELECT SUM(orders) v FROM daily_metrics WHERE date >= '2026-09-12'), base AS (SELECT SUM(orders) v FROM daily_metrics WHERE date >= '2026-09-09' AND date < '2026-09-12') SELECT ROUND((cur.v - base.v) * 1.0 / base.v, 4) AS relative_change FROM cur, base",
      "metric": "orders",
      "tables": [
        "daily_metrics"
      ],
      "difficulty": "medium",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "anomaly-06",
      "category": "异常归因",
      "question": "最近 3 天点击量相比前 3 天变化了多少？",
      "expected_sql": "WITH cur AS (SELECT SUM(clicks) v FROM daily_metrics WHERE date >= '2026-09-12'), base AS (SELECT SUM(clicks) v FROM daily_metrics WHERE date >= '2026-09-09' AND date < '2026-09-12') SELECT ROUND((cur.v - base.v) * 1.0 / base.v, 4) AS relative_change FROM cur, base",
      "metric": "clicks",
      "tables": [
        "daily_metrics"
      ],
      "difficulty": "medium",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "anomaly-07",
      "category": "异常归因",
      "question": "最近 3 天曝光量相比前 3 天变化了多少？",
      "expected_sql": "WITH cur AS (SELECT SUM(impressions) v FROM daily_metrics WHERE date >= '2026-09-12'), base AS (SELECT SUM(impressions) v FROM daily_metrics WHERE date >= '2026-09-09' AND date < '2026-09-12') SELECT ROUND((cur.v - base.v) * 1.0 / base.v, 4) AS relative_change FROM cur, base",
      "metric": "impressions",
      "tables": [
        "daily_metrics"
      ],
      "difficulty": "medium",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "anomaly-08",
      "category": "异常归因",
      "question": "城市维度的贡献额加起来等于总变化吗？各城市贡献合计是多少？",
      "expected_sql": "SELECT SUM(delta) AS total_delta FROM (SELECT city, SUM(CASE WHEN date >= '2026-09-12' THEN gmv ELSE 0 END) - SUM(CASE WHEN date >= '2026-09-09' AND date < '2026-09-12' THEN gmv ELSE 0 END) AS delta FROM daily_metrics GROUP BY city)",
      "metric": "gmv",
      "tables": [
        "daily_metrics"
      ],
      "difficulty": "hard",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "anomaly-09",
      "category": "异常归因",
      "question": "最近 3 天有多少个城市×品类组合是负贡献？",
      "expected_sql": "SELECT COUNT(*) AS negative_drivers FROM (SELECT city, category, SUM(CASE WHEN date >= '2026-09-12' THEN gmv ELSE 0 END) - SUM(CASE WHEN date >= '2026-09-09' AND date < '2026-09-12' THEN gmv ELSE 0 END) AS delta FROM daily_metrics GROUP BY city, category) WHERE delta < 0",
      "metric": "gmv",
      "tables": [
        "daily_metrics"
      ],
      "difficulty": "hard",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "anomaly-10",
      "category": "异常归因",
      "question": "最近 3 天 GMV 下降最明显的城市是哪个？",
      "expected_sql": "SELECT city, SUM(CASE WHEN date >= '2026-09-12' THEN gmv ELSE 0 END) - SUM(CASE WHEN date >= '2026-09-09' AND date < '2026-09-12' THEN gmv ELSE 0 END) AS change_amt FROM daily_metrics GROUP BY city ORDER BY change_amt ASC LIMIT 1",
      "metric": "gmv",
      "tables": [
        "daily_metrics"
      ],
      "difficulty": "medium",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "behavior-01",
      "category": "用户行为分析",
      "question": "最近 7 天漏斗各环节的量是多少？",
      "expected_sql": "SELECT SUM(impressions) AS impressions, SUM(clicks) AS clicks, SUM(orders) AS orders FROM daily_metrics",
      "metric": "orders",
      "tables": [
        "daily_metrics"
      ],
      "difficulty": "medium",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "behavior-02",
      "category": "用户行为分析",
      "question": "最近 7 天点击率和下单转化率分别是多少？",
      "expected_sql": "SELECT ROUND(SUM(clicks) * 1.0 / SUM(impressions), 4) AS ctr, ROUND(SUM(orders) * 1.0 / SUM(clicks), 4) AS order_cvr FROM daily_metrics",
      "metric": "order_cvr",
      "tables": [
        "daily_metrics"
      ],
      "difficulty": "medium",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "behavior-03",
      "category": "用户行为分析",
      "question": "用户的复购率是多少？",
      "expected_sql": "SELECT ROUND(1.0 * COUNT(CASE WHEN cnt >= 2 THEN 1 END) / COUNT(*), 4) AS repurchase_rate FROM (SELECT user_id, COUNT(*) AS cnt FROM orders WHERE pay_status = 'success' GROUP BY user_id)",
      "metric": "repurchase_rate",
      "tables": [
        "orders"
      ],
      "difficulty": "medium",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "behavior-04",
      "category": "用户行为分析",
      "question": "有多少用户只下过一单？",
      "expected_sql": "SELECT COUNT(*) AS one_order_users FROM (SELECT user_id FROM orders WHERE pay_status = 'success' GROUP BY user_id HAVING COUNT(*) = 1)",
      "metric": "orders",
      "tables": [
        "orders"
      ],
      "difficulty": "medium",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "behavior-05",
      "category": "用户行为分析",
      "question": "按 GMV 把用户分成高价值、中价值、低价值三档，各有多少人？",
      "expected_sql": "SELECT CASE WHEN total >= 2000 THEN '高价值' WHEN total >= 800 THEN '中价值' ELSE '低价值' END AS tier, COUNT(*) AS users FROM (SELECT user_id, SUM(total_amount) AS total FROM orders WHERE pay_status = 'success' GROUP BY user_id) GROUP BY tier",
      "metric": "gmv",
      "tables": [
        "orders"
      ],
      "difficulty": "hard",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "behavior-06",
      "category": "用户行为分析",
      "question": "GMV 最高的用户是谁？",
      "expected_sql": "SELECT user_id, SUM(total_amount) AS gmv FROM orders WHERE pay_status = 'success' GROUP BY user_id ORDER BY gmv DESC LIMIT 1",
      "metric": "gmv",
      "tables": [
        "orders"
      ],
      "difficulty": "easy",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "behavior-07",
      "category": "用户行为分析",
      "question": "每个城市的下单用户数是多少？",
      "expected_sql": "SELECT u.city, COUNT(DISTINCT o.user_id) AS active_users FROM orders o JOIN users u ON o.user_id = u.user_id WHERE o.pay_status = 'success' GROUP BY u.city ORDER BY active_users DESC",
      "metric": "active_users",
      "tables": [
        "orders",
        "users"
      ],
      "difficulty": "medium",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "behavior-08",
      "category": "用户行为分析",
      "question": "用户下单次数的分布是怎样的？",
      "expected_sql": "SELECT cnt AS order_count, COUNT(*) AS users FROM (SELECT user_id, COUNT(*) AS cnt FROM orders WHERE pay_status = 'success' GROUP BY user_id) GROUP BY cnt ORDER BY cnt",
      "metric": "orders",
      "tables": [
        "orders"
      ],
      "difficulty": "medium",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "behavior-09",
      "category": "用户行为分析",
      "question": "最近一天有多少活跃下单用户？",
      "expected_sql": "SELECT order_date, COUNT(DISTINCT user_id) AS active_users FROM orders WHERE pay_status = 'success' GROUP BY order_date ORDER BY order_date DESC LIMIT 1",
      "metric": "active_users",
      "tables": [
        "orders"
      ],
      "difficulty": "easy",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "behavior-10",
      "category": "用户行为分析",
      "question": "前 20% 商家贡献了多少 GMV？",
      "expected_sql": "WITH shop_gmv AS (SELECT shop_id, SUM(total_amount) AS gmv FROM orders WHERE pay_status = 'success' GROUP BY shop_id), ranked AS (SELECT gmv, ROW_NUMBER() OVER (ORDER BY gmv DESC) AS rn, COUNT(*) OVER () AS n FROM shop_gmv) SELECT ROUND(SUM(CASE WHEN rn <= CAST(n * 0.2 AS INT) THEN gmv ELSE 0 END) * 1.0 / SUM(gmv), 4) AS top20_share FROM ranked",
      "metric": "shop_pareto",
      "tables": [
        "orders"
      ],
      "difficulty": "hard",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "complex-01",
      "category": "复杂业务问题",
      "question": "实验组人均 GMV 相对对照组提升了多少？",
      "expected_sql": "SELECT ROUND((AVG(CASE WHEN a.variant = 'treatment' THEN t.gmv END) - AVG(CASE WHEN a.variant = 'control' THEN t.gmv END)) / AVG(CASE WHEN a.variant = 'control' THEN t.gmv END), 4) AS lift FROM (SELECT user_id, SUM(total_amount) AS gmv FROM orders WHERE pay_status = 'success' GROUP BY user_id) t JOIN experiment_assignments a ON a.user_id = t.user_id",
      "metric": "ab_lift",
      "tables": [
        "orders",
        "experiment_assignments"
      ],
      "difficulty": "hard",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "complex-02",
      "category": "复杂业务问题",
      "question": "实验的样本分流比例是否正常？两组各多少人？",
      "expected_sql": "SELECT variant, COUNT(*) AS users FROM experiment_assignments GROUP BY variant ORDER BY variant",
      "metric": "ab_lift",
      "tables": [
        "experiment_assignments"
      ],
      "difficulty": "medium",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "complex-03",
      "category": "复杂业务问题",
      "question": "实验两组的人均订单数分别是多少？护栏指标是否稳定？",
      "expected_sql": "WITH per_user AS (SELECT a.variant, t.user_id, COUNT(*) AS orders FROM orders t JOIN experiment_assignments a ON a.user_id = t.user_id WHERE t.pay_status = 'success' GROUP BY a.variant, t.user_id) SELECT variant, ROUND(AVG(orders), 4) AS orders_per_user FROM per_user GROUP BY variant",
      "metric": "ab_lift",
      "tables": [
        "orders",
        "experiment_assignments"
      ],
      "difficulty": "hard",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "complex-04",
      "category": "复杂业务问题",
      "question": "哪个城市的下单转化率最差？",
      "expected_sql": "SELECT city, ROUND(SUM(orders) * 1.0 / SUM(clicks), 4) AS order_cvr FROM daily_metrics GROUP BY city ORDER BY order_cvr ASC LIMIT 1",
      "metric": "order_cvr",
      "tables": [
        "daily_metrics"
      ],
      "difficulty": "medium",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "complex-05",
      "category": "复杂业务问题",
      "question": "哪个品类的客单价最高？",
      "expected_sql": "SELECT category, ROUND(SUM(gmv) * 1.0 / SUM(orders), 2) AS aov FROM daily_metrics GROUP BY category ORDER BY aov DESC LIMIT 1",
      "metric": "aov",
      "tables": [
        "daily_metrics"
      ],
      "difficulty": "medium",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "complex-06",
      "category": "复杂业务问题",
      "question": "各城市 GMV 占比是多少？",
      "expected_sql": "SELECT city, ROUND(SUM(gmv) * 1.0 / (SELECT SUM(gmv) FROM daily_metrics), 4) AS share FROM daily_metrics GROUP BY city ORDER BY share DESC",
      "metric": "gmv",
      "tables": [
        "daily_metrics"
      ],
      "difficulty": "medium",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "complex-07",
      "category": "复杂业务问题",
      "question": "商家数量最多的城市是哪个？供给是否集中？",
      "expected_sql": "SELECT city, COUNT(*) AS shops FROM shops GROUP BY city ORDER BY shops DESC LIMIT 1",
      "metric": null,
      "tables": [
        "shops"
      ],
      "difficulty": "medium",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "complex-08",
      "category": "复杂业务问题",
      "question": "最近 7 天的 GMV、订单量和客单价汇总是什么？",
      "expected_sql": "SELECT SUM(gmv) AS gmv, SUM(orders) AS orders, ROUND(SUM(gmv) * 1.0 / SUM(orders), 2) AS aov FROM daily_metrics",
      "metric": "gmv",
      "tables": [
        "daily_metrics"
      ],
      "difficulty": "medium",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "complex-09",
      "category": "复杂业务问题",
      "question": "最近 3 天 GMV 和订单量的变化方向一致吗？",
      "expected_sql": "WITH cur AS (SELECT SUM(gmv) g, SUM(orders) o FROM daily_metrics WHERE date >= '2026-09-12'), base AS (SELECT SUM(gmv) g, SUM(orders) o FROM daily_metrics WHERE date >= '2026-09-09' AND date < '2026-09-12') SELECT ROUND((cur.g - base.g) * 1.0 / base.g, 4) AS gmv_change, ROUND((cur.o - base.o) * 1.0 / base.o, 4) AS orders_change FROM cur, base",
      "metric": "gmv",
      "tables": [
        "daily_metrics"
      ],
      "difficulty": "hard",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    },
    {
      "id": "complex-10",
      "category": "复杂业务问题",
      "question": "城市×品类里 GMV 最高的组合是哪个？",
      "expected_sql": "SELECT city, category, SUM(gmv) AS gmv FROM daily_metrics GROUP BY city, category ORDER BY gmv DESC LIMIT 1",
      "metric": "gmv",
      "tables": [
        "daily_metrics"
      ],
      "difficulty": "medium",
      "checks": [
        "sql_valid",
        "non_empty",
        "evidence_verified"
      ]
    }
  ]
}
```


## 6. 测试覆盖


### `conftest.py`

- 行数：14 ｜ 大小：527 bytes ｜ 语言：python

```python
# 让 pytest 无论从哪里启动都能 import backend / evaluation / rag（项目根进 sys.path）。
# 同时把测试数据库指向临时文件，避免 pytest 写入开发库、污染评测工作台与产品埋点。
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

_TEST_DB = Path(tempfile.gettempdir()) / "datainsight_studio_pytest.db"
_TEST_DB.unlink(missing_ok=True)
os.environ["DI_DB_PATH"] = str(_TEST_DB)

sys.path.insert(0, str(Path(__file__).resolve().parent))
```


### `tests/__init__.py`

- 行数：0 ｜ 大小：0 bytes ｜ 语言：python

```python

```


### `tests/test_analysis_platform.py`

- 行数：85 ｜ 大小：2523 bytes ｜ 语言：python

```python
from __future__ import annotations

from backend.analysis import history
from backend.database.connection import init_db
from backend.evaluation import report


def setup_module(module) -> None:
    init_db()


# ---- 分析历史 ----

def test_history_record_list_get_clear() -> None:
    history.clear_history()
    hid = history.record_history(
        {"kind": "sql_query", "mode": "v1", "question": "q", "answer": "a", "sql": "SELECT 1"}
    )
    assert hid > 0

    items = history.list_history()
    assert any(i["id"] == hid for i in items)

    item = history.get_history(hid)
    assert item["question"] == "q"
    assert item["answer"] == "a"
    assert item["mode"] == "v1"

    history.clear_history()
    assert history.list_history() == []


def test_history_result_json_roundtrip() -> None:
    history.clear_history()
    hid = history.record_history({"kind": "anomaly", "result": {"change": {"absolute": 100.0}}})
    item = history.get_history(hid)
    assert item["result"] == {"change": {"absolute": 100.0}}
    history.clear_history()


# ---- 评测工作台 ----

def test_eval_report_record_and_get() -> None:
    run = {
        "mode": "v1",
        "model": None,
        "num_cases": 2,
        "passed": 1,
        "cases": [
            {"case_id": "a", "passed": True, "failures": [], "latency_ms": 1.0},
            {"case_id": "b", "passed": False, "failures": ["结果集比对未通过"], "latency_ms": 2.0},
        ],
        "total_latency_ms": 3.0,
        "input_tokens": 0,
        "output_tokens": 0,
        "cache_read_tokens": 0,
    }
    rid = report.record_run(run)
    got = report.get_run(rid)
    assert got["num_cases"] == 2
    assert got["passed"] == 1
    assert got["accuracy"] == 0.5
    assert len(got["cases"]) == 2
    assert got["cases"][1]["passed"] is False


def test_eval_report_cost_and_compare() -> None:
    report.record_run(
        {
            "mode": "llm",
            "model": "test-model",
            "num_cases": 1,
            "passed": 1,
            "cases": [{"case_id": "x", "passed": True, "failures": [], "latency_ms": 1.0}],
            "input_tokens": 1_000_000,
            "output_tokens": 500_000,
            "cache_read_tokens": 0,
        }
    )
    cmp = report.compare_runs()
    modes = {g["mode"] for g in cmp["comparison"]}
    assert "llm" in modes
    llm_group = next(g for g in cmp["comparison"] if g["mode"] == "llm")
    # 成本 = 1M*3 + 0.5M*15 = 3 + 7.5 = 10.5 美元
    assert llm_group["total_cost_usd"] > 0
```


### `tests/test_business_ops.py`

- 行数：85 ｜ 大小：2904 bytes ｜ 语言：python

```python
from __future__ import annotations

import pytest

from backend.agents.business_ops import BusinessOpsAgent
from backend.database.connection import init_db


def setup_module(module) -> None:
    init_db()


def test_anomaly_structure_and_contribution_consistency() -> None:
    agent = BusinessOpsAgent()
    r = agent.diagnose_anomaly("gmv", current_days=3, baseline_days=3)

    assert r["type"] == "anomaly_diagnosis"
    assert r["metric_label"] == "GMV"
    assert r["current_period"]["days"] == 3
    assert r["baseline_period"]["days"] == 3

    total_change = r["change"]["absolute"]
    # 贡献度拆解的核心性质：各维度贡献额之和 == 总变化额
    for key in ("city_contributions", "category_contributions", "cross_contributions"):
        dim_sum = sum(c["change"] for c in r[key])
        assert abs(dim_sum - total_change) < 1e-6, f"{key} 贡献度之和应等于总变化"

    assert 0 < len(r["top_drivers"]) <= 6
    assert r["evidence"]
    assert r["answer"]


def test_anomaly_other_metrics() -> None:
    agent = BusinessOpsAgent()
    for metric in ("orders", "clicks", "impressions"):
        r = agent.diagnose_anomaly(metric)
        assert r["metric"] == metric
        assert r["metric_label"]


def test_anomaly_invalid_metric_rejected() -> None:
    with pytest.raises(ValueError):
        BusinessOpsAgent().diagnose_anomaly("hack; DROP TABLE")


def test_cross_contributions_have_city_and_category() -> None:
    r = BusinessOpsAgent().diagnose_anomaly("gmv")
    assert r["cross_contributions"], "应有 16 个城市×品类维度"
    first = r["cross_contributions"][0]
    assert "city" in first and "category" in first


# ---- 用户 / 商家分层 ----

def test_user_segmentation_tiers_cover_all() -> None:
    r = BusinessOpsAgent().segment_users()
    assert r["type"] == "user_segmentation"
    assert r["total_users"] == 120
    assert len(r["segments"]) == 3
    # 三档用户数之和 == 总用户，GMV 占比之和 ≈ 1
    assert sum(s["user_count"] for s in r["segments"]) == r["total_users"]
    assert abs(sum(s["gmv_share"] for s in r["segments"]) - 1.0) < 1e-6
    assert "高价值" in r["answer"]


def test_shop_segmentation_pareto() -> None:
    r = BusinessOpsAgent().segment_shops()
    assert r["type"] == "shop_segmentation"
    assert r["total_shops"] == 24
    assert 0 < r["pareto"]["top_20pct_shop_share"] <= 1
    assert r["top_shops"]


# ---- A/B 实验分析 ----

def test_experiment_detects_treatment_lift() -> None:
    r = BusinessOpsAgent().analyze_experiment()
    assert r["type"] == "ab_experiment"
    # treatment 组客单价 ×1.08，人均 GMV 应显著高于 control
    assert r["treatment"]["avg_gmv"] > r["control"]["avg_gmv"]
    assert r["lift"]["relative"] > 0
    assert r["statistical_test"]["z"] > 0
    assert r["statistical_test"]["significant"] is True
    assert "显著" in r["answer"]
```


### `tests/test_ecommerce_seed.py`

- 行数：39 ｜ 大小：1526 bytes ｜ 语言：python

```python
from __future__ import annotations

from backend.database.connection import init_db
from backend.database.upload import list_tables
from backend.tools.sql_executor import run_query


def setup_module(module) -> None:
    init_db()


def test_ecommerce_tables_are_queryable() -> None:
    # 电商 5 张 CSV 建表灌入 SQLite 后，能被 SQL 查询能力（run_query）查到。
    # 迁移后表名统一加 ec_ 前缀，避免与本地生活平台的 products / orders 同名不同义。
    n = run_query("SELECT COUNT(*) AS n FROM ec_products").rows
    assert n[0]["n"] > 0
    rev = run_query("SELECT SUM(revenue) AS total FROM ec_orders").rows
    assert rev[0]["total"] > 0


def test_ecommerce_cross_table_join() -> None:
    # 商品 × 订单 跨表 JOIN：卖得最好的商品
    rows = run_query(
        "SELECT p.product_name, SUM(o.revenue) AS rev "
        "FROM ec_products p JOIN ec_orders o ON p.product_id = o.product_id "
        "GROUP BY p.product_id ORDER BY rev DESC LIMIT 1"
    ).rows
    assert rows
    assert rows[0]["product_name"]
    assert rows[0]["rev"] > 0


def test_ecommerce_tables_in_dynamic_schema() -> None:
    tables = {t["table_name"] for t in list_tables()}
    for name in ("ec_products", "ec_orders", "ec_traffic", "ec_ads", "ec_reviews"):
        assert name in tables, f"电商表 {name} 应出现在动态 schema 里"
    # 同名不同义已在数据层解决：products / orders 属于标准业务底座
    assert "orders" in tables
    assert "ec_orders" in tables
```


### `tests/test_executor_and_llm.py`

- 行数：54 ｜ 大小：1576 bytes ｜ 语言：python

```python
from __future__ import annotations

import os

from backend.api.main import get_llm_agent
from backend.database.connection import init_db
from backend.tools.sql_executor import UnsafeQueryError, execute_query


def setup_module(module) -> None:
    init_db()


def test_select_is_allowed() -> None:
    rows = execute_query(
        "SELECT category, SUM(gmv) AS g FROM daily_metrics "
        "WHERE city = '天津' GROUP BY category ORDER BY g DESC LIMIT 1"
    )
    assert rows
    assert rows[0]["category"] == "酒店"


def test_write_operations_are_blocked() -> None:
    # DDL/DML 都该被拒——这是 v2 接 LLM 的安全基线
    for sql in [
        "DELETE FROM daily_metrics",
        "UPDATE daily_metrics SET gmv = 0",
        "DROP TABLE daily_metrics",
        "INSERT INTO daily_metrics VALUES ('x','x','x',0,0,0,0)",
    ]:
        try:
            execute_query(sql)
            assert False, f"应被拒绝：{sql}"
        except UnsafeQueryError:
            pass  # 期望


def test_llm_agent_requires_key(monkeypatch) -> None:
    # 清掉 env，模拟未配置 key
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    from backend.agents.llm_sql_agent import LlmSqlAgent

    raised = False
    try:
        LlmSqlAgent()
    except RuntimeError as e:
        raised = True
        assert "ANTHROPIC_API_KEY" in str(e)
    assert raised, "无 key 时应抛 RuntimeError"


def test_api_get_llm_agent_none_without_key(monkeypatch) -> None:
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert get_llm_agent() is None
```


### `tests/test_limits_and_dispatch.py`

- 行数：95 ｜ 大小：3285 bytes ｜ 语言：python

```python
from __future__ import annotations

import pytest

from backend.agents.sql_agent import SqlAgent
from backend.database.connection import init_db
from backend.skills.local_life_skills import SKILL_REGISTRY, match_skill
from backend.tools.sql_executor import QueryTimeoutError, run_query


def setup_module(module) -> None:
    init_db()


# ---- run_query 资源上限 ----

def test_run_query_row_cap_and_truncated_flag() -> None:
    result = run_query("SELECT * FROM daily_metrics", max_rows=5)
    assert len(result.rows) == 5
    assert result.truncated is True


def test_run_query_within_cap_not_truncated() -> None:
    result = run_query("SELECT * FROM daily_metrics")  # 112 行 < 默认 200
    assert len(result.rows) == 112
    assert result.truncated is False
    assert result.elapsed_ms >= 0


def test_run_query_timeout_interrupts_long_query() -> None:
    # 递归 CTE 制造长查询，0.1s 超时应被 progress_handler 中断
    slow_sql = (
        "WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM c WHERE x < 100000000) "
        "SELECT COUNT(*) FROM c"
    )
    with pytest.raises(QueryTimeoutError):
        run_query(slow_sql, timeout_seconds=0.1)


# ---- 统一返回格式 ----

UNIFIED_KEYS = {
    "question", "mode", "answer", "status", "missing", "suggestions",
    "intent", "sql", "params",
    "rows", "truncated", "steps", "model", "usage", "error",
    "reliability", "trace", "claims", "optimization",
}


def test_v1_response_has_unified_keys() -> None:
    result = SqlAgent().answer("最近天津哪个品类的 GMV 最高？")
    assert set(result.keys()) == UNIFIED_KEYS
    assert result["mode"] == "v1"
    assert result["status"] == "ok"
    assert result["error"] is None


def test_v1_unsupported_question_has_unified_keys() -> None:
    result = SqlAgent().answer("明天天气怎么样？")
    assert set(result.keys()) == UNIFIED_KEYS
    assert result["intent"] is None
    assert result["status"] == "unsupported"
    assert result["rows"] == []

    clarify = SqlAgent().answer("GMV 怎么样？")
    assert clarify["status"] == "needs_clarification"
    assert "时间范围" in clarify["missing"]
    assert clarify["suggestions"]

    # 信息齐全但规则模式没有对应能力：应诚实返回 unsupported，而不是继续要求补充
    unsupported = SqlAgent().answer("最近 7 天各城市订单转化率排名")
    assert unsupported["status"] == "unsupported"
    assert "转化率" in unsupported["answer"]


# ---- skill 注册表真派发 ----

def test_registry_skills_all_have_patterns() -> None:
    assert len(SKILL_REGISTRY) >= 2
    for skill in SKILL_REGISTRY.values():
        assert skill.patterns, f"skill {skill.intent} 没有触发模式"
        assert skill.description


def test_total_gmv_by_city_is_reachable() -> None:
    # 盘点发现的死 skill：注册了但 v1 路由不到。现在应能派发
    result = SqlAgent().answer("哪个城市的 GMV 最高？")
    assert result["intent"] == "total_gmv_by_city"
    assert result["rows"], "应返回各城市 GMV 汇总"
    top_city = result["rows"][0]["city"]
    assert top_city in result["answer"]


def test_match_skill_returns_none_for_unknown() -> None:
    assert match_skill("明天天气怎么样？") is None
```


### `tests/test_product_layer.py`

- 行数：256 ｜ 大小：10081 bytes ｜ 语言：python

```python
from __future__ import annotations

from fastapi.testclient import TestClient

from backend.agents.business_ops import BusinessOpsAgent
from backend.analysis import metrics_catalog, reports, tasks, telemetry
from backend.api.main import app
from backend.database.connection import init_db
from evaluation.product_cases import run_product_suite


def setup_module(module) -> None:
    init_db()


# ---- 指标口径知识库 ----

def test_metrics_catalog_complete_and_searchable() -> None:
    metrics = metrics_catalog.list_metrics()
    assert len(metrics) >= 12
    by_key = {m["key"]: m for m in metrics}
    for key in ("gmv", "ctr", "arpu", "ab_p_value", "task_completion_rate"):
        assert key in by_key
        for field in ("definition", "formula", "source", "owner", "caveats"):
            assert by_key[key][field]
        for field in ("metric_type", "period", "version", "updated_at", "scenarios", "change_history"):
            assert by_key[key][field]

    assert any(m["key"] == "gmv" for m in metrics_catalog.list_metrics("成交总额"))
    assert metrics_catalog.get_metric("gmv")["name"] == "GMV"
    assert metrics_catalog.get_metric("not-exist") is None


def test_metric_context_is_injected_for_gmv_question() -> None:
    ctx = metrics_catalog.build_metric_context("最近 GMV 为什么下降？")
    assert "【指标口径】" in ctx
    assert "GMV" in ctx
    assert "SUM(daily_metrics.gmv)" in ctx


# ---- 总览 / 漏斗 / 留存 / 多维 ----

def test_overview_has_kpis_and_trend() -> None:
    o = BusinessOpsAgent().overview()
    assert o["type"] == "overview"
    assert len(o["kpis"]) == 4
    assert len(o["trend"]) == 7
    for k in o["kpis"]:
        assert k["trend"]
        assert k["format"] in ("currency", "number", "percent")
    assert o["data_quality"]["source"] == "合成演示数据"
    assert o["data_quality"]["last_updated"]
    assert o["data_quality"]["status"] in ("normal", "delayed", "error")
    assert o["data_quality"]["coverage"]


def test_funnel_monotonic_and_dimensions() -> None:
    f = BusinessOpsAgent().funnel()
    values = [s["value"] for s in f["stages"]]
    assert values == sorted(values, reverse=True)
    assert f["bottleneck"]["key"] in {s["key"] for s in f["stages"]}
    assert len(f["by_dimension"]) == 4
    for row in f["by_dimension"]:
        assert 0 <= row["ctr"] <= 1
        assert 0 <= row["order_cvr"] <= 1


def test_retention_activity_distribution_covers_users() -> None:
    r = BusinessOpsAgent().retention()
    assert r["total_users"] == 120
    assert r["cohorts"]
    assert abs(sum(x["users"] for x in r["activity_distribution"]) - r["total_users"]) <= 0
    assert abs(sum(x["share"] for x in r["activity_distribution"]) - 1.0) < 1e-6


def test_dimension_analysis_share_sums_to_one() -> None:
    d = BusinessOpsAgent().dimension_analysis("gmv", "city")
    assert abs(sum(r["share"] for r in d["rows"]) - 1.0) < 1e-6
    assert abs(sum(r["change"] for r in d["rows"]) - d["total_change"]) < 1e-6


# ---- 实验评估 ----

def test_experiment_has_guardrails_ci_srm_and_decision() -> None:
    r = BusinessOpsAgent().analyze_experiment()
    assert r["statistical_test"]["significant"] is True
    assert r["confidence_interval"]["excludes_zero"] is True
    assert r["srm"]["pass"] is True
    assert len(r["guardrails"]) == 2
    orders = next(g for g in r["guardrails"] if g["key"] == "orders_per_user")
    assert abs(orders["relative"]) < 1e-9
    assert r["decision"]["status"] in {"ship", "canary", "hold", "stop", "blocked"}
    assert "决策建议" in r["answer"]


# ---- 智能报告 ----

def test_report_generation_persistence_and_markdown() -> None:
    reports.clear_reports()
    r = reports.generate_report("weekly", "gmv")
    assert r["id"] > 0
    ids = {s["id"] for s in r["sections"]}
    for required in reports.REQUIRED_SECTIONS:
        assert required in ids
    assert "贡献" in r["markdown"]
    assert "合成演示数据" in r["markdown"]
    assert "## 8. 行动建议" in r["markdown"]

    listed = reports.list_reports()
    assert any(x["id"] == r["id"] for x in listed)
    got = reports.get_report(r["id"])
    assert got["title"] == r["title"]
    assert got["sections"]
    assert reports.delete_report(r["id"]) is True
    assert reports.get_report(r["id"]) is None


def test_report_types_have_expected_sections() -> None:
    exp = reports.generate_report("experiment", "gmv", save=False)
    exp_ids = {s["id"] for s in exp["sections"]}
    assert "experiment" in exp_ids
    assert "anomaly" not in exp_ids

    adhoc = reports.generate_report("adhoc", "gmv", save=False)
    adhoc_ids = {s["id"] for s in adhoc["sections"]}
    assert "anomaly" in adhoc_ids
    assert "retention" not in adhoc_ids


# ---- 产品埋点 ----

def test_telemetry_event_feedback_and_metrics() -> None:
    telemetry.record_event(
        {"event": "task_started", "module": "ask", "session_id": "test"}
    )
    telemetry.record_event(
        {"event": "task_completed", "module": "ask", "session_id": "test", "duration_ms": 120}
    )
    telemetry.record_event(
        {"event": "report_generated", "module": "reports", "status": "success"}
    )
    telemetry.record_event(
        {"event": "sql_executed", "module": "ask", "status": "success", "duration_ms": 12}
    )
    fid = telemetry.record_feedback(
        {"target_type": "answer", "rating": 5, "helpful": True, "session_id": "test"}
    )
    assert fid > 0

    m = telemetry.product_metrics(days=30)
    assert 0 <= m["task_completion_rate"] <= 1
    assert m["tasks"]["denominator"] >= m["tasks"]["completed"]
    assert 0 <= m["sql_execution_success_rate"] <= 1
    assert m["sql_executions"]["attempts"] >= 1
    assert m["feedback_count"] >= 1
    assert 1 <= m["csat"] <= 5
    assert m["report_attempts"] >= 1


def test_telemetry_rejects_invalid_feedback() -> None:
    import pytest

    with pytest.raises(ValueError):
        telemetry.record_feedback({"target_type": "answer", "rating": 9})


# ---- 分析一致性评测 ----

def test_product_suite_passes_all_checks() -> None:
    suite = run_product_suite()
    assert suite["num_cases"] == 10
    assert suite["passed"] == 10, [c for c in suite["cases"] if not c["passed"]]


def test_unified_task_links_analysis_history_and_report() -> None:
    """统一任务号必须是真的实体：分析 / 报告 / 历史共用同一个 task_id。"""
    with TestClient(app) as client:
        anomaly = client.get("/api/business/anomaly?metric=gmv").json()
        task_id = anomaly["task_id"]
        assert task_id.startswith("AN-")

        task = client.get(f"/api/tasks/{task_id}").json()
        assert task["kind"] == "anomaly"
        assert task["status"] == "success"
        assert task["history_id"]
        assert task["history"]["task_id"] == task_id

        report = client.post("/api/reports/generate?type=weekly&metric=gmv").json()
        report_id = report["id"]
        report_task_id = report["task_id"]
        assert report_task_id.startswith("AN-")
        assert report_task_id != task_id

        report_task = client.get(f"/api/tasks/{report_task_id}").json()
        assert report_task["kind"] == "report"
        assert report_task["report_id"] == report_id
        assert report_task["report"]["id"] == report_id
        assert report_task["history_id"]
        assert report_task["history"]["result"]["report_id"] == report_id

        by_kind = client.get("/api/tasks?kind=report").json()["tasks"]
        assert any(t["task_id"] == report_task_id for t in by_kind)

        hist = client.get("/api/analysis/history?limit=100").json()["history"]
        assert any(h["task_id"] == report_task_id for h in hist)


def test_task_lifecycle_and_status() -> None:
    task_id = tasks.start_task("funnel", "analysis", mode="business", metric="gmv")
    assert task_id.startswith("AN-")
    running = tasks.get_task(task_id)
    assert running["status"] == "running"
    tasks.finish_task(task_id, "failed", error="test failure", duration_ms=12.3)
    done = tasks.get_task(task_id)
    assert done["status"] == "failed"
    assert done["error"] == "test failure"
    assert done["duration_ms"] == 12.3


# ---- API 契约 ----

def test_new_api_endpoints() -> None:
    with TestClient(app) as client:
        assert client.get("/api/business/overview").status_code == 200
        assert client.get("/api/business/funnel?days=7&dimension=city").status_code == 200
        assert client.get("/api/business/retention").status_code == 200
        assert client.get("/api/business/dimension?metric=gmv&dimension=city").status_code == 200

        metrics = client.get("/api/metrics").json()
        assert metrics["metrics"]
        assert client.get("/api/metrics/gmv").status_code == 200
        assert client.get("/api/metrics/not-exist").status_code == 404

        report = client.post("/api/reports/generate?type=weekly&metric=gmv")
        assert report.status_code == 200
        body = report.json()
        assert body["meta"]["report_no"].startswith("RPT-")
        assert body["meta"]["task_id"].startswith("AN-")
        assert body["meta"]["data_updated_at"]
        assert body["meta"]["metric_version"] == "V1.0"
        assert "报告编号" in body["markdown"]
        assert "数据更新时间" in body["markdown"]
        rid = body["id"]
        assert client.get(f"/api/reports/{rid}").status_code == 200
        assert client.get(f"/api/reports/{rid}/markdown").status_code == 200
        assert client.delete(f"/api/reports/{rid}").status_code == 200

        ev = client.post("/api/product/events", json={"event": "task_completed", "module": "ask"})
        assert ev.status_code == 201
        fb = client.post("/api/product/feedback", json={"target_type": "answer", "rating": 4})
        assert fb.status_code == 201
        assert client.get("/api/product/metrics").status_code == 200

        product_eval = client.post("/api/eval/run?mode=product")
        assert product_eval.status_code == 200
        assert product_eval.json()["mode"] == "product"
```


### `tests/test_rag.py`

- 行数：40 ｜ 大小：1374 bytes ｜ 语言：python

```python
from __future__ import annotations

from rag.knowledge import build_prompt_context, retrieve_context


def test_retrieve_matches_relevant_terms() -> None:
    ctx = retrieve_context("最近天津哪个品类的 GMV 最高？")
    terms = [e["term"] for e in ctx["glossary"]]
    # GMV、品类、城市、最高 都应该命中
    assert "GMV" in terms
    assert "品类" in terms
    assert "城市" in terms
    assert "最高" in terms


def test_retrieve_skips_irrelevant_question() -> None:
    ctx = retrieve_context("你好呀")
    assert ctx["glossary"] == []


def test_schema_always_in_context() -> None:
    # 单表必备：表结构总在上下文里，无论问题是什么
    ctx = retrieve_context("随便问点啥")
    assert "daily_metrics" in ctx["schema"]
    assert "category" in ctx["schema"]


def test_prompt_context_contains_both_sections() -> None:
    text = build_prompt_context("哪个品类的曝光最高？")
    assert "【数据库结构】" in text
    assert "【业务术语】" in text
    assert "曝光" in text  # 命中的术语


def test_each_glossary_entry_has_required_fields() -> None:
    ctx = retrieve_context("GMV")
    for entry in ctx["glossary"]:
        assert "term" in entry and entry["term"]
        assert "definition" in entry and entry["definition"]
        assert "keywords" in entry and entry["keywords"]
```


### `tests/test_scoring.py`

- 行数：60 ｜ 大小：2136 bytes ｜ 语言：python

```python
from __future__ import annotations

from evaluation.scoring import check_case, expected_text_entities, norm_cell, rows_contain


# ---- 单元格归一 ----

def test_norm_cell_numeric_equivalence() -> None:
    assert norm_cell(332800) == norm_cell(332800.0) == "332800.00"
    assert norm_cell(" 酒店 ") == "酒店"


# ---- 结果集包含比对 ----

def test_rows_contain_ignores_column_names_and_order() -> None:
    expected = [{"category": "酒店"}]
    actual = [
        {"cat_name": "酒店", "total_gmv": 332800.0},
        {"cat_name": "餐饮", "total_gmv": 120000.0},
    ]
    assert rows_contain(expected, actual)


def test_rows_contain_numeric_normalization() -> None:
    expected = [{"total": 100}]
    actual = [{"sum_gmv": 100.0}]
    assert rows_contain(expected, actual)


def test_rows_contain_fails_on_missing_value() -> None:
    expected = [{"category": "酒店"}]
    actual = [{"category": "餐饮"}]
    assert not rows_contain(expected, actual)


def test_rows_contain_one_to_one_matching() -> None:
    # 期望两行相同值，实际只有一行——不能重复匹配同一行
    expected = [{"c": "酒店"}, {"c": "酒店"}]
    actual = [{"c": "酒店"}]
    assert not rows_contain(expected, actual)


# ---- 回答实体提取与整体判分 ----

def test_expected_text_entities_only_strings() -> None:
    assert expected_text_entities([{"city": "上海", "total": 99.0}]) == ["上海"]
    assert expected_text_entities([{"total": 99.0}]) == []


def test_check_case_pass_and_fail() -> None:
    case = {"id": "x", "question": "q", "answer_contains": []}
    expected = [{"category": "酒店"}]
    ok = {"rows": [{"category": "酒店", "total_gmv": 1.0}], "answer": "GMV 最高的是酒店"}
    assert check_case(case, ok, expected) == []

    wrong_rows = {"rows": [{"category": "餐饮"}], "answer": "最高的是酒店"}
    assert any("结果集比对" in f for f in check_case(case, wrong_rows, expected))

    wrong_answer = {"rows": [{"category": "酒店"}], "answer": "最高的是餐饮"}
    assert any("answer 缺少" in f for f in check_case(case, wrong_answer, expected))
```


### `tests/test_sql_agent.py`

- 行数：36 ｜ 大小：1109 bytes ｜ 语言：python

```python
from __future__ import annotations

from backend.agents.sql_agent import SqlAgent
from backend.database.connection import init_db


def setup_module(module) -> None:
    init_db()


def test_top_category_for_tianjin() -> None:
    agent = SqlAgent()
    result = agent.answer("最近天津哪个品类的 GMV 最高？")

    assert result["intent"] == "top_category_by_gmv"
    assert "WHERE city = ?" in result["sql"]
    assert result["params"] == ["天津"]
    assert result["rows"], "应至少返回一行"
    assert result["rows"][0]["category"] == "酒店"
    assert "天津" in result["answer"]
    assert "酒店" in result["answer"]


def test_city_extraction_from_question() -> None:
    agent = SqlAgent()
    result = agent.answer("最近北京哪个品类 GMV 最高？")
    assert result["params"] == ["北京"]
    assert result["rows"][0]["category"]  # 任意品类


def test_unsupported_question() -> None:
    agent = SqlAgent()
    result = agent.answer("明天天气怎么样？")
    assert result["intent"] is None
    assert result["sql"] is None
    assert result["rows"] == []
```


### `tests/test_upload.py`

- 行数：77 ｜ 大小：2528 bytes ｜ 语言：python

```python
from __future__ import annotations

from backend.database.connection import init_db
from backend.database.upload import (
    drop_table,
    ingest_csv,
    list_tables,
)
from backend.tools.sql_executor import execute_query
from rag.knowledge import build_dynamic_schema_context


def setup_module(module) -> None:
    init_db()


def _csv(name: str) -> bytes:
    return (
        b"name,age,score,joined\n"
        b"\xe5\xbc\xa0\xe4\xb8\x89,28,89.5,2026-09-01\n"
        b"\xe6\x9d\x8e\xe5\x9b\x9b,35,76,2026-08-15\n"
        b"\xe7\x8e\x8b\xe4\xba\x94,42,90.0,2026-07-20\n"
    )


def test_infer_and_query_uploaded_table() -> None:
    info = ingest_csv("members.csv", _csv("members"))
    assert info["row_count"] == 3
    col_types = {c["name"]: c["type"] for c in info["columns"]}
    assert col_types["age"] == "INTEGER"
    assert col_types["score"] == "REAL"
    assert col_types["name"] == "TEXT"
    # joined 是日期列
    joined = next(c for c in info["columns"] if c["name"] == "joined")
    assert joined["date_format"] is not None

    tables = list_tables()
    names = [t["table_name"] for t in tables]
    assert "daily_metrics" in names  # 内置仍在
    assert info["table_name"] in names

    rows = execute_query(f'SELECT name FROM "{info["table_name"]}" ORDER BY age')
    assert [r["name"] for r in rows] == ["张三", "李四", "王五"]


def test_reupload_same_name_overwrites() -> None:
    ingest_csv("members.csv", _csv("members"))
    info2 = ingest_csv("members.csv", _csv("members"))
    # 不会出现两个同名上传表
    uploads = [t for t in list_tables() if t["table_name"] == info2["table_name"]]
    assert len(uploads) == 1


def test_drop_table() -> None:
    info = ingest_csv("temp_drop.csv", _csv("temp_drop"))
    assert drop_table("temp_drop") is True
    assert drop_table("temp_drop") is False  # 已删
    names = [t["table_name"] for t in list_tables()]
    assert info["table_name"] not in names


def test_dynamic_schema_context_contains_uploaded_table() -> None:
    info = ingest_csv("ctx_demo.csv", _csv("ctx_demo"))
    ctx = build_dynamic_schema_context()
    assert info["table_name"] in ctx
    assert "joined" in ctx


def test_execute_query_blocks_writes_to_uploaded_table() -> None:
    from backend.tools.sql_executor import UnsafeQueryError

    info = ingest_csv("safe_demo.csv", _csv("safe_demo"))
    try:
        execute_query(f'DELETE FROM "{info["table_name"]}"')
        assert False, "应被拒绝"
    except UnsafeQueryError:
        pass
```


### `tests/test_agent_reliability.py`

- 行数：365 ｜ 大小：12682 bytes ｜ 语言：python

```python
from __future__ import annotations

from typing import Any

import pytest
from fastapi.testclient import TestClient

from backend.agents.llm_sql_agent import LlmSqlAgent
from backend.agents.pipeline import PipelineTrace
from backend.analysis import reports
from backend.api.main import app
from backend.database.connection import init_db
from backend.validators.evidence_validator import EvidenceStore, EvidenceValidator
from backend.validators.result_validator import validate_analysis_result, validate_rows
from backend.validators.sql_validator import mask_sql, validate_sql


def setup_module(module) -> None:
    init_db()


# ---- 第一层：SQL 语法 / 结构 ----

@pytest.mark.parametrize(
    "sql",
    [
        "DELETE FROM daily_metrics",
        "UPDATE daily_metrics SET gmv = 0",
        "DROP TABLE daily_metrics",
        "INSERT INTO daily_metrics VALUES ('x','x','x',0,0,0,0)",
        "SELECT 1; DROP TABLE daily_metrics",
        "PRAGMA table_info(daily_metrics)",
    ],
)
def test_sql_validator_blocks_writes_and_ddl(sql: str) -> None:
    report = validate_sql(sql)
    assert report.passed is False
    assert any(i.layer == "syntax" for i in report.errors)


def test_sql_validator_blocks_unauthorized_table() -> None:
    report = validate_sql("SELECT * FROM table_that_does_not_exist")
    assert report.passed is False
    assert any(i.code == "unauthorized_table" for i in report.errors)


def test_sql_validator_masks_string_literals_and_comments() -> None:
    masked = mask_sql("SELECT 'drop table x' AS note -- delete from y\nFROM daily_metrics")
    assert "drop table x" not in masked
    assert "delete from y" not in masked
    report = validate_sql("SELECT 'DELETE FROM t' AS note FROM daily_metrics")
    assert report.passed is True


def test_sql_validator_allows_recursive_cte() -> None:
    sql = (
        "WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x+1 FROM c WHERE x < 5) "
        "SELECT COUNT(*) FROM c"
    )
    report = validate_sql(sql)
    assert report.passed is True


# ---- 第二层：查询范围（预警不阻断） ----

def test_sql_validator_warns_on_scope_risks() -> None:
    report = validate_sql("SELECT * FROM daily_metrics")
    assert report.passed is True
    codes = {i.code for i in report.warnings}
    assert "select_star" in codes
    assert "missing_time_filter" in codes


# ---- 第三层：业务语义 / 指标口径 ----

def test_sql_validator_detects_metric_mismatch() -> None:
    """问 GMV，却用电商 revenue 字段取数：必须在执行前拦下。"""
    report = validate_sql(
        "SELECT SUM(revenue) FROM ec_orders",
        question="本月 GMV 是多少？",
    )
    assert report.passed is False
    assert any(i.code == "metric_mismatch" for i in report.errors)


def test_sql_validator_accepts_correct_gmv_sql() -> None:
    report = validate_sql(
        "SELECT SUM(gmv) AS total FROM daily_metrics "
        "WHERE date >= '2026-01-01' AND date <= '2026-01-07'",
        question="最近 7 天 GMV 是多少？",
    )
    assert report.passed is True
    assert report.metric == "gmv"


# ---- 结果质量校验 ----

def test_result_validator_flags_empty_and_negative() -> None:
    empty = validate_rows([])
    assert empty["passed"] is False
    assert any(c["name"] == "non_empty" and not c["passed"] for c in empty["checks"])

    negative = validate_rows([{"gmv": -100}], metric_key="gmv")
    assert negative["passed"] is False
    assert any(c["name"] == "non_negative" and not c["passed"] for c in negative["checks"])


def test_result_validator_flags_ratio_out_of_range() -> None:
    r = validate_rows([{"ctr": 1.5}], metric_key="ctr")
    assert r["passed"] is False


def test_result_validator_detects_broken_funnel() -> None:
    # 下一层人数多于上一层：数据口径或 SQL 有问题
    r = validate_analysis_result("funnel", {"stages": [{"value": 10}, {"value": 12}]})
    assert r["passed"] is False
    assert any(c["name"] == "funnel_monotonic" and not c["passed"] for c in r["checks"])


def test_result_validator_detects_contribution_not_conserved() -> None:
    r = validate_analysis_result(
        "anomaly",
        {
            "change": {"absolute": 10},
            "city_contributions": [{"change": 4}, {"change": 5}],
        },
    )
    assert r["passed"] is False
    assert any("contribution" in c["name"] and not c["passed"] for c in r["checks"])


def test_result_validator_accepts_real_analysis_results() -> None:
    from backend.agents.business_ops import BusinessOpsAgent

    agent = BusinessOpsAgent()
    cases = {
        "funnel": agent.funnel(),
        "retention": agent.retention(),
        "anomaly": agent.diagnose_anomaly(),
        "dimension": agent.dimension_analysis(),
        "segmentation": agent.segment_users(),
        "ab_experiment": agent.analyze_experiment(),
    }
    for kind, result in cases.items():
        r = validate_analysis_result(kind, result)
        assert r["passed"] is True, (kind, [c for c in r["checks"] if not c["passed"]])


# ---- 证据校验 ----

def test_evidence_claim_without_evidence_is_unverified() -> None:
    v = EvidenceValidator(EvidenceStore())
    claim = v.new_claim("GMV 下降 12%", observed_value=880, baseline_value=1000)
    v.verify_claim(claim)
    assert claim.verified is False
    assert any("未绑定" in r for r in claim.reasons)


def test_evidence_claim_cannot_reference_missing_evidence() -> None:
    v = EvidenceValidator(EvidenceStore())
    claim = v.new_claim("GMV 下降 12%", evidence_ids=["EV-999"])
    v.verify_claim(claim)
    assert claim.verified is False
    assert any("不存在" in r for r in claim.reasons)


def test_evidence_claim_verified_when_numbers_reproduce() -> None:
    store = EvidenceStore()
    store.add(
        query="SELECT SUM(gmv) FROM daily_metrics",
        rows=[{"gmv": 880}],
        observed_value=880,
        baseline_value=1000,
    )
    v = EvidenceValidator(store)
    claim = v.new_claim(
        "本月 GMV 下降 12.0%",
        evidence_ids=["EV-001"],
        observed_value=880,
        baseline_value=1000,
        calculation="(880 - 1000) / 1000",
    )
    v.verify_claim(claim)
    assert claim.verified is True, claim.reasons


def test_evidence_claim_rejected_when_percent_does_not_match() -> None:
    store = EvidenceStore()
    store.add(query="q", rows=[{"gmv": 880}], observed_value=880, baseline_value=1000)
    v = EvidenceValidator(store)
    claim = v.new_claim(
        "本月 GMV 下降 40%",
        evidence_ids=["EV-001"],
        observed_value=880,
        baseline_value=1000,
    )
    v.verify_claim(claim)
    assert claim.verified is False
    assert any("按证据计算" in r for r in claim.reasons)


def test_report_evidence_all_claims_verified() -> None:
    report = reports.generate_report("weekly", "gmv", save=False)
    validation = report["evidence_validation"]
    assert validation["total"] >= 5
    assert validation["unverified"] == 0, [
        c for c in validation["claims"] if not c["verified"]
    ]
    assert report["meta"]["evidence_validation"]["verified"] == validation["total"]
    assert "证据校验" in report["markdown"]


# ---- 执行状态机 ----

def test_pipeline_records_success_and_failure_nodes() -> None:
    trace = PipelineTrace("最近 7 天 GMV 是多少？")
    with trace.stage("sql_validation", input_summary="SELECT 1") as stage:
        stage.output("通过")
    with pytest.raises(ValueError):
        with trace.stage("sql_execution", input_summary="SELECT bad"):
            raise ValueError("boom")

    data = trace.finish("failed").to_dict()
    assert data["status"] == "failed"
    assert data["node_count"] == 2
    assert data["failed_node_count"] == 1
    assert data["stages"][0]["status"] == "success"
    assert data["stages"][1]["status"] == "failed"
    assert "boom" in data["stages"][1]["error_message"]
    assert data["stages"][1]["duration_ms"] >= 0
    assert data["trace_id"].startswith("trace_")


def test_pipeline_summary_does_not_dump_full_results() -> None:
    trace = PipelineTrace("q")
    with trace.stage("sql_execution") as stage:
        stage.output("x" * 1000)
    record = trace.stages[0]
    assert len(record.output_summary) <= 180


# ---- LLM Agent：校验拦截 + 证据链（不调用真实模型） ----

class _Usage:
    input_tokens = 10
    output_tokens = 5
    cache_read_input_tokens = 0


class _Block:
    def __init__(self, **kwargs: Any) -> None:
        self.__dict__.update(kwargs)


class _Response:
    def __init__(self, content: list[_Block], stop_reason: str) -> None:
        self.content = content
        self.stop_reason = stop_reason
        self.usage = _Usage()


class _Messages:
    def __init__(self, responses: list[_Response]) -> None:
        self._responses = responses

    def create(self, **kwargs: Any) -> _Response:
        return self._responses.pop(0)


class _FakeClient:
    def __init__(self, responses: list[_Response]) -> None:
        self.messages = _Messages(responses)


def test_llm_agent_blocks_invalid_sql_and_keeps_evidence(monkeypatch) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.setenv("LLM_MODEL", "test-model")
    agent = LlmSqlAgent()

    real = __import__("backend.tools.sql_executor", fromlist=["run_query"]).run_query(
        "SELECT city, SUM(gmv) AS gmv FROM daily_metrics GROUP BY city ORDER BY gmv DESC"
    ).rows
    top = real[0]
    final_text = f"{top['city']} 的 GMV 最高，为 {top['gmv']}。"

    agent.client = _FakeClient(
        [
            _Response(
                [
                    _Block(
                        type="tool_use",
                        id="t1",
                        name="run_sql",
                        input={"sql": "DELETE FROM daily_metrics"},
                    )
                ],
                "tool_use",
            ),
            _Response(
                [
                    _Block(
                        type="tool_use",
                        id="t2",
                        name="run_sql",
                        input={
                            "sql": "SELECT city, SUM(gmv) AS gmv FROM daily_metrics "
                            "GROUP BY city ORDER BY gmv DESC"
                        },
                    )
                ],
                "tool_use",
            ),
            _Response([_Block(type="text", text=final_text)], "end_turn"),
        ]
    )

    result = agent.answer("哪个城市 GMV 最高？")
    assert result["status"] == "ok"
    assert result["reliability"]["blocked_sql"] == 1
    assert result["reliability"]["overall"] == "needs_review"  # 发生过一次被拦截的 SQL

    trace = result["trace"]
    node_names = [s["node_name"] for s in trace["stages"]]
    assert "sql_validation" in node_names
    assert any(
        s["node_name"] == "sql_validation" and s["status"] == "failed"
        for s in trace["stages"]
    )
    assert any(s["node_name"] == "evidence_validation" for s in trace["stages"])

    assert result["claims"]
    assert all(c["verified"] for c in result["claims"]), result["claims"]
    assert result["reliability"]["evidence_items"]["count"] == 1


# ---- API 契约：分析结果必须带 reliability ----

def test_business_api_returns_reliability() -> None:
    with TestClient(app) as client:
        anomaly = client.get("/api/business/anomaly?metric=gmv").json()
        assert anomaly["reliability"]["result_validation"]["passed"] is True
        assert anomaly["reliability"]["overall"] == "trusted"

        funnel = client.get("/api/business/funnel").json()
        assert funnel["reliability"]["result_validation"]["passed"] is True


def test_sql_agent_api_returns_trace_and_reliability() -> None:
    with TestClient(app) as client:
        result = client.get("/api/sql-agent/query?question=哪个城市的 GMV 最高？").json()
        assert result["status"] == "ok"
        assert result["trace"]["trace_id"].startswith("trace_")
        assert result["reliability"]["overall"] in {"trusted", "needs_review"}
        assert result["claims"]


def test_report_api_returns_evidence_validation() -> None:
    with TestClient(app) as client:
        report = client.post("/api/reports/generate?type=weekly&metric=gmv").json()
        validation = report["evidence_validation"]
        assert validation["total"] >= 5
        assert validation["unverified"] == 0
        detail = client.get(f"/api/reports/{report['id']}").json()
        assert detail["meta"]["evidence_validation"]["verified"] == validation["total"]
        client.delete(f"/api/reports/{report['id']}")
```


### `tests/test_tracing.py`

- 行数：196 ｜ 大小：7848 bytes ｜ 语言：python

```python
from __future__ import annotations

from fastapi.testclient import TestClient

from backend.agents.pipeline import PipelineTrace
from backend.analysis import reports, tasks
from backend.api.main import app
from backend.database.connection import init_db
from backend.tracing import trace_repository


def setup_module(module) -> None:
    init_db()
    trace_repository.clear_traces()


# ---- 持久化 ----

def test_save_and_get_trace_with_steps_and_evidence() -> None:
    trace = PipelineTrace("最近 7 天 GMV 是多少？")
    with trace.stage("sql_validation", input_summary="SELECT ...") as stage:
        stage.output("通过")
    with trace.stage("sql_execution", input_summary="SELECT SUM(gmv) FROM daily_metrics") as stage:
        stage.output("1 行")
    trace.finish("success")

    trace_id = trace_repository.save_trace(
        trace.to_dict(),
        task_id="AN-TEST-001",
        evidence={
            "count": 1,
            "items": [
                {
                    "evidence_id": "EV-001",
                    "query": "SELECT SUM(gmv) FROM daily_metrics",
                    "result_summary": "1 行",
                }
            ],
        },
        claims=[
            {"claim_id": "CL-001", "evidence_ids": ["EV-001"], "verified": True}
        ],
        final_report="GMV 为 100。",
    )
    assert trace_id == trace.trace_id

    got = trace_repository.get_trace(trace_id)
    assert got is not None
    assert got["task_id"] == "AN-TEST-001"
    assert got["status"] == "success"
    assert [s["step_name"] for s in got["steps"]] == ["sql_validation", "sql_execution"]
    assert got["steps"][1]["status"] == "success"
    assert got["evidence"][0]["verification_status"] == "verified"
    # 证据关联到 sql_execution 节点
    assert got["evidence"][0]["step_id"] == got["steps"][1]["step_id"]

    listed = trace_repository.list_traces()
    assert any(t["trace_id"] == trace_id for t in listed)
    assert trace_repository.delete_trace(trace_id) is True
    assert trace_repository.get_trace(trace_id) is None


def test_failed_trace_keeps_error_and_failed_node() -> None:
    trace = PipelineTrace("失败任务")
    try:
        with trace.stage("sql_execution", input_summary="SELECT broken"):
            raise RuntimeError("database is locked")
    except RuntimeError:
        pass
    trace.finish("failed")
    trace_id = trace_repository.save_trace(trace.to_dict(), error="database is locked")

    got = trace_repository.get_trace(trace_id)
    assert got["status"] == "failed"
    assert got["error_message"] == "database is locked"
    assert got["steps"][0]["status"] == "failed"
    assert "database is locked" in got["steps"][0]["error_message"]
    trace_repository.delete_trace(trace_id)


# ---- 与统一任务号关联 ----

def test_business_task_has_trace_and_task_id() -> None:
    with TestClient(app) as client:
        anomaly = client.get("/api/business/anomaly?metric=gmv").json()
        trace_id = anomaly["trace_id"]
        assert trace_id.startswith("trace_")

        task = client.get(f"/api/tasks/{anomaly['task_id']}").json()
        assert task["trace_id"] == trace_id
        assert task["trace"]["trace_id"] == trace_id
        assert task["trace"]["steps"]

        trace = client.get(f"/api/traces/{trace_id}").json()
        assert trace["task_id"] == anomaly["task_id"]
        assert trace["task"]["task_id"] == anomaly["task_id"]
        assert [s["step_name"] for s in trace["steps"]] == [
            "analysis_execution",
            "result_validation",
        ]
        assert trace["status"] == "success"


def test_v1_query_trace_contains_sql_nodes() -> None:
    with TestClient(app) as client:
        result = client.get("/api/sql-agent/query?question=哪个城市的 GMV 最高？").json()
        trace = client.get(f"/api/traces/{result['trace_id']}").json()
        names = [s["step_name"] for s in trace["steps"]]
        for expected in ("intent", "sql_validation", "sql_execution", "conclusion"):
            assert expected in names
        assert trace["task_id"] == result["task_id"]


def test_failed_business_request_is_traced() -> None:
    with TestClient(app) as client:
        resp = client.get("/api/business/funnel?dimension=not-a-dimension")
        assert resp.status_code == 400

        traces = client.get("/api/traces?status=failed").json()["traces"]
        assert traces
        latest = client.get(f"/api/traces/{traces[0]['trace_id']}").json()
        assert latest["status"] == "failed"
        assert latest["steps"][0]["status"] == "failed"
        assert latest["error_message"]


# ---- 报告 Trace + 证据校验 ----

def test_report_trace_links_evidence_and_claims() -> None:
    report = reports.generate_report("weekly", "gmv", save=False)
    trace = trace_repository.get_trace(report["trace_id"])
    assert trace is not None
    assert trace["task_id"] == report["task_id"]
    names = [s["step_name"] for s in trace["steps"]]
    assert "analysis_execution" in names
    assert "evidence_validation" in names
    assert trace["evidence_total"] == len(trace["evidence"])
    # evidence_verified 统计的是「证据条目」，不是 claim 数
    assert trace["evidence_verified"] == trace["evidence_total"]
    assert all(e["verification_status"] == "verified" for e in trace["evidence"])
    assert len(report["evidence_validation"]["claims"]) >= trace["evidence_total"]


def test_task_detail_includes_trace_for_report() -> None:
    with TestClient(app) as client:
        report = client.post("/api/reports/generate?type=weekly&metric=gmv").json()
        task = client.get(f"/api/tasks/{report['task_id']}").json()
        assert task["trace_id"] == report["trace_id"]
        assert task["trace"]["steps"]
        client.delete(f"/api/reports/{report['id']}")


def test_trace_summary_and_404() -> None:
    with TestClient(app) as client:
        body = client.get("/api/traces").json()
        assert "summary" in body
        assert body["summary"]["total"] >= 1
        assert isinstance(body["summary"]["failed_nodes"], list)
        assert client.get("/api/traces/not-exist").status_code == 404
        assert client.delete("/api/traces/not-exist").status_code == 404


def test_task_attach_trace() -> None:
    task_id = tasks.start_task("funnel", "analysis", mode="business")
    trace_id = "trace_unit_test_attach"
    tasks.attach_trace(task_id, trace_id)
    assert tasks.get_task(task_id)["trace_id"] == trace_id


def test_twenty_analyses_are_fully_traceable() -> None:
    """验收口径：抽 20 次分析任务，都能按 trace_id 还原步骤、耗时与证据。"""
    endpoints = [
        "/api/business/anomaly?metric=gmv",
        "/api/business/funnel?days=7&dimension=city",
        "/api/business/retention?days=7",
        "/api/business/dimension?metric=gmv&dimension=category",
        "/api/sql-agent/query?question=哪个城市的 GMV 最高？",
    ]
    with TestClient(app) as client:
        task_ids: list[str] = []
        for i in range(20):
            body = client.get(endpoints[i % len(endpoints)]).json()
            task_ids.append(body["task_id"])

        for task_id in task_ids:
            task = client.get(f"/api/tasks/{task_id}").json()
            assert task["trace_id"], task_id
            assert task["trace"]["trace_id"] == task["trace_id"]
            steps = task["trace"]["steps"]
            assert steps, task_id
            assert all(s.get("step_name") or s.get("node_name") for s in steps)
            assert all(s["duration_ms"] is not None for s in steps)
            trace = client.get(f"/api/traces/{task['trace_id']}").json()
            assert trace["task_id"] == task_id
            assert trace["status"] in {"success", "failed", "needs_review"} or trace["status"]
            assert trace["steps"]
```


### `tests/test_optimization.py`

- 行数：241 ｜ 大小：8747 bytes ｜ 语言：python

```python
from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.api.main import app
from backend.database.connection import get_connection, init_db
from backend.optimization import cache_manager, context_manager, cost_tracker, router
from backend.optimization.model_pricing import PricingConfig, estimate_cost
from backend.optimization.prompt_compressor import (
    build_optimized_context,
    compress_context,
    estimate_tokens,
)


def setup_module(module) -> None:
    init_db()


# ---- 价格配置 ----

def test_pricing_estimates_from_config_and_marks_demo() -> None:
    result = estimate_cost("claude-opus-5", 1_000_000, 1_000_000)
    assert result["cost"] == pytest.approx(6.0)  # 1.0 input + 5.0 output
    assert result["demo"] is True
    assert result["price_source"]
    assert result["currency"] == "USD"


def test_pricing_unknown_model_uses_default_or_reports_missing(tmp_path: Path) -> None:
    config = PricingConfig.load(tmp_path / "missing.json")
    assert config.estimate("x", 10, 10)["cost"] is None
    assert config.estimate("x", 10, 10)["price_source"] == "missing"

    path = tmp_path / "pricing.json"
    path.write_text(
        json.dumps(
            {
                "currency": "CNY",
                "unit": "per_1m_tokens",
                "effective_date": "2026-01-01",
                "models": {},
                "default": {"input": 2, "output": 4, "source": "contract", "demo": False},
            }
        ),
        encoding="utf-8",
    )
    config = PricingConfig.load(path)
    result = config.estimate("unknown-model", 1_000_000, 1_000_000)
    assert result["cost"] == 6.0
    assert result["currency"] == "CNY"
    assert result["demo"] is False


# ---- 成本记录 ----

def test_cost_tracker_records_and_aggregates() -> None:
    cost_tracker.clear_calls()
    first = cost_tracker.record_call(
        trace_id="trace_cost_test",
        model="claude-opus-5",
        usage={"input_tokens": 1000, "output_tokens": 200, "cache_read_input_tokens": 300},
    )
    assert first["cost"] is not None
    cost_tracker.record_call(
        trace_id="trace_cost_test",
        model="unknown-model-with-default",
        usage={"input_tokens": 500, "output_tokens": 100},
    )
    report = cost_tracker.cost_report(days=30)
    assert report["calls"] == 2
    assert report["traces"] == 1
    assert report["input_tokens"] == 1500
    assert report["cache_read_tokens"] == 300
    assert report["avg_tokens_per_trace"] == 1800.0
    assert report["by_model"]
    assert report["pricing_note"]


def test_cost_tracker_counts_unknown_prices(tmp_path: Path) -> None:
    config = PricingConfig.load(tmp_path / "missing.json")
    cost_tracker.clear_calls()
    result = cost_tracker.record_call(
        trace_id="trace_unknown",
        model="no-price-model",
        usage={"input_tokens": 10, "output_tokens": 5},
        pricing=config,
    )
    assert result["cost"] is None
    report = cost_tracker.cost_report(days=30)
    assert report["unknown_price_calls"] == 1
    assert report["by_model"][0]["unknown_price_calls"] == 1


# ---- Prompt 压缩 ----

def test_prompt_compression_keeps_relevant_table_and_reports_savings() -> None:
    full = __import__("rag.knowledge", fromlist=["build_prompt_context"]).build_prompt_context(
        "最近 7 天 GMV 是多少？"
    )
    compressed = compress_context("最近 7 天 GMV 是多少？", full)
    assert compressed.compressed_chars < compressed.original_chars
    assert "daily_metrics" in compressed.kept_tables
    assert compressed.estimated_tokens_before >= compressed.estimated_tokens_after
    assert 0 < compressed.ratio <= 1
    assert "daily_metrics" in compressed.text
    # 非相关表只保留表名，不展开完整字段
    assert "ec_ads" in compressed.text or "ec_orders" in compressed.text


def test_prompt_context_uses_schema_cache_on_second_call() -> None:
    cache_manager.invalidate_all()
    first = build_optimized_context("最近 7 天 GMV 是多少？")
    second = build_optimized_context("最近 7 天 GMV 是多少？")
    assert first.schema_cache_hit is False
    assert second.schema_cache_hit is True
    assert second.text == first.text


def test_estimate_tokens_is_explicitly_heuristic() -> None:
    assert estimate_tokens("abcd") >= 1
    result = compress_context("GMV", "【数据库结构】\n表名：t\n字段：a")
    assert "估算" in result.to_dict()["note"]


# ---- 上下文裁剪 ----

def test_compact_rows_limits_rows_and_chars() -> None:
    rows = [{"id": i, "value": "x" * 50} for i in range(100)]
    sent, meta = context_manager.compact_rows(rows, max_rows=10, max_chars=1000)
    assert meta["original_rows"] == 100
    assert meta["sent_rows"] <= 10
    assert meta["omitted_rows"] >= 90
    assert meta["truncated"] is True

    text, meta2 = context_manager.tool_result_text(rows, max_rows=5)
    assert "只回传前" in text
    assert meta2["omitted_rows"] == 95


def test_trim_messages_keeps_first_question_and_recent_exchanges() -> None:
    messages = [{"role": "user", "content": "原始问题"}]
    for i in range(5):
        messages.append({"role": "assistant", "content": f"a{i}"})
        messages.append({"role": "user", "content": f"u{i}"})
    trimmed, meta = context_manager.trim_messages(messages, keep_exchanges=2)
    assert trimmed[0]["content"] == "原始问题"
    assert len(trimmed) == 5
    assert meta["dropped_messages"] == 6
    assert trimmed[-2]["content"] == "a4"


# ---- 查询缓存与失效 ----

def test_query_cache_hit_and_data_version_invalidation() -> None:
    cache_manager.invalidate_all()
    conn = get_connection()
    try:
        conn.execute("DROP TABLE IF EXISTS cache_probe")
        conn.execute("CREATE TABLE cache_probe (id INTEGER PRIMARY KEY, v TEXT)")
        conn.execute("INSERT INTO cache_probe (v) VALUES ('a')")
        conn.commit()
    finally:
        conn.close()

    sql = "SELECT * FROM cache_probe"
    assert cache_manager.get_query(sql, ()) is None
    cache_manager.put_query(sql, (), rows=[{"id": 1, "v": "a"}])
    hit = cache_manager.get_query(sql, ())
    assert hit is not None and hit["cached"] is True

    conn = get_connection()
    try:
        conn.execute("INSERT INTO cache_probe (v) VALUES ('b')")
        conn.commit()
    finally:
        conn.close()
    assert cache_manager.get_query(sql, ()) is None, "数据变化后缓存必须失效"

    conn = get_connection()
    try:
        conn.execute("DROP TABLE cache_probe")
        conn.commit()
    finally:
        conn.close()
    cache_manager.invalidate_all()


def test_cache_stats_separate_hits_and_misses() -> None:
    report = cache_manager.cache_report(days=1)
    assert "by_kind" in report
    assert "in_memory" in report
    assert "命中结果不计入模型 token 节省" in report["note"]


# ---- 模型调用策略 ----

def test_router_prefers_rules_for_known_questions() -> None:
    rule = router.route_question("哪个城市的 GMV 最高？")
    assert rule["strategy"] == "rule"
    assert rule["requires_llm"] is False

    llm = router.route_question("帮我看看昨天为什么退款率上升")
    assert llm["strategy"] == "llm"
    assert llm["requires_llm"] is True


# ---- API ----

def test_optimization_api_endpoints(monkeypatch) -> None:
    with TestClient(app) as client:
        auto = client.get("/api/sql-agent/auto?question=哪个城市的 GMV 最高？").json()
        assert auto["status"] == "ok"
        assert auto["optimization"]["routing"]["strategy"] == "rule"
        assert auto["trace_id"]

        # 规则未覆盖 + 无 key：明确返回 unsupported，而不是偷偷失败
        monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
        unsupported = client.get("/api/sql-agent/auto?question=分析一下退款率的季度趋势").json()
        assert unsupported["status"] == "unsupported"
        assert unsupported["optimization"]["routing"]["strategy"] == "llm"

        pricing = client.get("/api/cost/pricing").json()
        assert pricing["unit"] == "per_1m_tokens"
        assert pricing["models"]

        cost = client.get("/api/cost/report?days=30").json()
        assert "avg_tokens_per_trace" in cost
        assert "unknown_price_calls" in cost

        stats = client.get("/api/cache/stats").json()
        assert "by_kind" in stats
        assert client.post("/api/cache/clear").status_code == 200

        prompt = client.get("/api/optimization/prompt?question=最近 7 天 GMV 是多少？").json()
        assert prompt["optimized"]["compressed_chars"] <= prompt["baseline"]["chars"]
        assert prompt["estimated_token_saved"] >= 0
```


### `tests/test_benchmark_and_experiments.py`

- 行数：121 ｜ 大小：5043 bytes ｜ 语言：python

```python
from __future__ import annotations

from collections import Counter

from fastapi.testclient import TestClient

from backend.api.main import app
from backend.database.connection import init_db
from backend.tools.sql_executor import run_query
from evaluation.benchmark import load_benchmark, run_oracle_suite, run_v1_suite
from evaluation.experiment_runner import run_guardrail_ab, run_optimization_experiment


def setup_module(module) -> None:
    init_db()


# ---- Benchmark 结构 ----

def test_benchmark_has_60_cases_in_six_categories() -> None:
    data = load_benchmark()
    assert len(data["cases"]) == 60
    counts = Counter(c["category"] for c in data["cases"])
    assert len(counts) == 6
    assert all(v == 10 for v in counts.values())
    assert len({c["id"] for c in data["cases"]}) == 60
    for case in data["cases"]:
        assert case["question"]
        assert case["expected_sql"].strip().lower().startswith(("select", "with"))
        assert case["category"] in counts


def test_every_expected_sql_executes_and_returns_rows() -> None:
    for case in load_benchmark()["cases"]:
        rows = run_query(case["expected_sql"]).rows
        assert rows, f"{case['id']} 期望 SQL 返回空结果"


# ---- 三类评测 ----

def test_oracle_suite_accepts_all_valid_analyses() -> None:
    suite = run_oracle_suite()
    assert suite["num_cases"] == 60
    assert suite["passed"] == 60, [c for c in suite["cases"] if not c["passed"]]
    assert suite["dimensions"]["sql_correctness"] == 1.0
    assert suite["dimensions"]["factual_accuracy"] == 1.0
    assert suite["dimensions"]["traceability"] == 1.0
    # 离线无法判断需求理解，必须标为未知而不是伪装通过
    assert any(c["checks"]["requirement_understanding"] is None for c in suite["cases"])


def test_v1_suite_reports_capability_boundary_honestly() -> None:
    suite = run_v1_suite()
    assert suite["num_cases"] == 60
    assert 0 <= suite["passed"] <= 5, "规则模式只覆盖少数固定问法，不应虚报高分"
    assert "note" in suite
    statuses = Counter(c["status"] for c in suite["cases"])
    assert statuses["unsupported"] + statuses["needs_clarification"] > 40


def test_optimization_experiment_separates_cache_from_tokens() -> None:
    result = run_optimization_experiment(save=False)
    assert result["num_cases"] == 60
    assert result["baseline_tokens_est"] > 0
    assert result["saved_pct"] > 0.2, "只压缩相关表，应显著降低 prompt 长度"
    assert result["schema_cache"]["hit_rate"] == 1.0
    assert result["query_cache"]["hit_rate"] == 1.0
    # benchmark 里有少量重复 SQL（例如同一归因查询的不同问法），
    # 第一轮就会出现少量命中；未命中数必须单独记录，不能混进第二轮。
    assert result["query_cache"]["first_pass_misses"] > 50
    assert (
        result["query_cache"]["first_pass_hits"]
        + result["query_cache"]["first_pass_misses"]
        == 60
    )
    assert any("估算" in note for note in result["notes"])
    # 缓存命中不能被算成 token 节省：压缩节省只来自 prompt 字符数
    assert result["saved_tokens_est"] == (
        result["baseline_tokens_est"] - result["compressed_tokens_est"]
    )
    # 分阶段消融：V1 必须低于基线；聚合结果较小，V2 未触发裁剪；明细探针验证机制
    assert result["stages"]["v1_prompt_compression"] < result["stages"]["baseline"]
    assert result["stages"]["v2_context_trim"] <= result["stages"]["v1_prompt_compression"]
    assert result["context"]["probe"]["rows"] == 200
    assert result["context"]["probe"]["rows_sent"] <= 20
    assert result["context"]["probe"]["saved_pct"] > 0.5
    assert result["routing"]["rule_routed"] >= 1


def test_guardrail_ab_detects_faults_without_false_positives() -> None:
    result = run_guardrail_ab(save=False)
    assert result["enhanced"]["all_faults_detected"] is True
    for kind in ("semantic", "result", "claim", "security"):
        assert result["enhanced"][kind]["rate"] == 1.0, kind
    assert result["baseline"]["semantic"]["rate"] == 0.0
    assert result["baseline"]["claim"]["rate"] == 0.0
    assert result["false_positive"]["valid_cases"] == 60
    assert result["false_positive"]["rejected"] == 0


# ---- API ----

def test_benchmark_api_metadata_and_oracle_run() -> None:
    with TestClient(app) as client:
        meta = client.get("/api/benchmark").json()
        assert meta["num_cases"] == 60
        assert len(meta["categories"]) == 6
        assert len(meta["cases"]) == 60

        run = client.post("/api/benchmark/run?mode=oracle").json()
        assert run["passed"] == 60
        assert run["run_id"] > 0
        assert run["dimensions"]["sql_correctness"] == 1.0

        bad = client.post("/api/benchmark/run?mode=not-exist")
        assert bad.status_code == 400


def test_experiment_result_endpoint_rejects_unknown_name() -> None:
    with TestClient(app) as client:
        assert client.get("/api/experiments/results/not-exist").status_code == 404
```


---
# 第二批：补充代码


## 1. SQL 执行器


### `backend/tools/sql_executor.py`

> 已在第一批提供完整内容，此处不重复。


## 2. RAG / Schema 检索


### `rag/knowledge.py`

- 行数：144 ｜ 大小：5853 bytes ｜ 语言：python

```python
from __future__ import annotations

from typing import Any

"""RAG 知识层（演示用）。

在 LLM 生成 SQL 前，根据用户问题检索「表结构 + 业务术语」并注入 system prompt，
提升生成准确率。单表场景下检索看似简单，但它完整演示了 RAG 的核心：
知识库 → 按问题检索相关片段 → 拼进提示词。第二版接更复杂的 schema 时，
把这里换成向量检索/SQL 示例库即可，agent 侧代码不变。
"""

# 表结构知识（事实层）
SCHEMA_DOC = """表名：daily_metrics
字段：
- date TEXT        日期，格式 YYYY-MM-DD
- city TEXT         城市，取值：天津、北京、上海、广州
- category TEXT     品类，取值：餐饮、酒店、美业、娱乐
- impressions INT   曝光（内容被展示的次数）
- clicks INT        点击
- orders INT        订单数
- gmv REAL          GMV（成交总额，单位元）
主键：(date, city, category)，即每天每城市每品类一行。"""

# 业务术语知识库：每个条目含术语、定义、关键词、关联字段
GLOSSARY: list[dict[str, Any]] = [
    {
        "term": "GMV",
        "definition": "Gross Merchandise Volume，成交总额。对应字段 gmv，单位元。",
        "keywords": ("GMV", "gmv", "成交", "交易额", "销售额"),
        "related": ("gmv",),
    },
    {
        "term": "曝光",
        "definition": "内容被展示给用户的次数，对应字段 impressions。曝光高但点击低说明内容不够吸引。",
        "keywords": ("曝光", "展现", "impressions"),
        "related": ("impressions",),
    },
    {
        "term": "点击",
        "definition": "用户点击内容的次数，对应字段 clicks。点击率 = clicks / impressions。",
        "keywords": ("点击", "click", "clicks"),
        "related": ("clicks",),
    },
    {
        "term": "订单",
        "definition": "成交订单数，对应字段 orders。转化率可近似为 orders / clicks。",
        "keywords": ("订单", "下单", "orders"),
        "related": ("orders",),
    },
    {
        "term": "品类",
        "definition": "本地生活服务的分类：餐饮、酒店、美业、娱乐。对应字段 category。",
        "keywords": ("品类", "类别", "分类", "行业", "category"),
        "related": ("category",),
    },
    {
        "term": "城市",
        "definition": "城市维度，取值天津、北京、上海、广州。对应字段 city。",
        "keywords": ("城市", "地区", "城市", "city", "天津", "北京", "上海", "广州"),
        "related": ("city",),
    },
    {
        "term": "最高",
        "definition": "求最大值，SQL 用 SUM 聚合后 ORDER BY DESC 取第一条。",
        "keywords": ("最高", "最大", "最多", "排行", "排名", "靠前"),
        "related": ("gmv", "impressions", "orders"),
    },
]


def retrieve_context(question: str) -> dict[str, Any]:
    """按关键词检索相关业务术语，返回要注入 prompt 的上下文。

    返回：
      - schema：表结构文档（动态，覆盖内置表 + 所有上传表）
      - glossary：命中的术语条目（仅对内置本地生活平台术语有意义）
    """
    matched = []
    q = question or ""
    for entry in GLOSSARY:
        if any(kw in q for kw in entry["keywords"]):
            matched.append(entry)
    return {"schema": build_dynamic_schema_context(), "glossary": matched}


def build_dynamic_schema_context() -> str:
    """遍历所有可查表（内置 + 上传），拼成多表 schema 文档。

    这是通用化的关键：上传任意 CSV 后，LLM 经这段上下文就能知道有哪些表、
    每张表的列和类型，从而生成正确的 SQL。agent 循环与 execute_query 都不动。
    """
    try:
        from backend.database.upload import list_tables

        tables = list_tables()
    except Exception:
        return SCHEMA_DOC  # 数据层不可用时退回写死的内置表文档

    lines: list[str] = []
    for t in tables:
        cols = t.get("columns", [])
        col_descs = []
        for c in cols:
            name = c.get("name", "")
            ctype = c.get("type", "TEXT")
            # 上传表推断出的 date_format / 内置表无此字段
            if c.get("date_format"):
                col_descs.append(f"{name} {ctype}（日期，格式 {c['date_format']}）")
            else:
                col_descs.append(f"{name} {ctype}")
        src = t.get("source") == "builtin" and "（内置）" or ""
        lines.append(f"表名：{t['table_name']}{src}　显示名：{t.get('display_name', '')}")
        lines.append(f"字段：{', '.join(col_descs)}")
        if t.get("row_count") is not None:
            lines.append(f"行数：{t['row_count']}")
        lines.append("")
    return "\n".join(lines).strip() or SCHEMA_DOC


def build_prompt_context(question: str) -> str:
    """把检索结果拼成一段提示词上下文文本。

    除表结构与业务术语外，还会检索「指标口径知识库」——同名指标在不同团队
    可能有不同定义（如 GMV 是否扣退款），把认证口径显式注入 prompt，
    是减少 LLM「查对了数、答错了口径」的关键一步。
    """
    ctx = retrieve_context(question)
    lines = ["【数据库结构】", ctx["schema"]]
    if ctx["glossary"]:
        lines.append("")
        lines.append("【业务术语】")
        for entry in ctx["glossary"]:
            lines.append(f"- {entry['term']}：{entry['definition']}")
    try:
        from backend.analysis.metrics_catalog import build_metric_context

        metric_ctx = build_metric_context(question)
    except Exception:
        metric_ctx = ""
    if metric_ctx:
        lines.append("")
        lines.append(metric_ctx)
    return "\n".join(lines)
```


### `backend/database/upload.py`

- 行数：292 ｜ 大小：10110 bytes ｜ 语言：python

```python
from __future__ import annotations

import csv
import io
import json
import re
import sqlite3
from datetime import datetime
from typing import Any

from backend.database.connection import get_connection

"""通用 CSV 上传：自动建表 + 列类型推断 + 灌数 + 元信息登记。

设计目标：用户上传任意 CSV，系统自动建表并灌入 SQLite，LLM agent 经动态 schema
即可分析——execute_query / agent 循环 / 只读安全基线都不动，通用化只发生在
"让 LLM 看到这些表的结构"这一层。

表名：u_<safe_name> 前缀避免与内置表（daily_metrics）冲突，safe_name 保留中文。
SQL 引用上传表时一律用双引号包表名，避免非 ASCII / 关键字问题。
"""

_META_TABLE = "_meta_tables"  # 记录上传表的元信息，与数据表同库

# 内置业务表：表名 → 显示名。业务/电商表由 seed_business / seed_ecommerce 生成。
# 电商表统一带 ec_ 前缀：products / orders 已留给本地生活平台的标准业务底座，
# 同名不同义是指标口径混乱最常见的来源（见 migrate.py）。
BUILTIN_TABLES = (
    ("daily_metrics", "本地生活每日指标"),
    ("users", "用户"),
    ("shops", "商家"),
    ("orders", "订单（标准）"),
    ("payments", "支付流水"),
    ("user_orders", "订单明细（兼容视图）"),
    ("ec_products", "电商商品"),
    ("ec_orders", "电商订单"),
    ("ec_traffic", "电商流量"),
    ("ec_ads", "电商广告"),
    ("ec_reviews", "电商评价"),
)


# ---- 列类型推断 ----
_DATE_FORMATS = ("%Y-%m-%d", "%Y/%m/%d", "%Y-%m-%d %H:%M:%S", "%Y/%m/%d %H:%M:%S")


def _is_int(s: str) -> bool:
    try:
        int(s)
        return True
    except ValueError:
        return False


def _is_float(s: str) -> bool:
    try:
        float(s)
        return True
    except ValueError:
        return False


def _is_date(s: str) -> str | None:
    for fmt in _DATE_FORMATS:
        try:
            datetime.strptime(s, fmt)
            return fmt
        except ValueError:
            continue
    return None


def infer_column_types(rows: list[dict[str, str]]) -> list[dict[str, Any]]:
    """对每列采样所有非空值推断 SQLite 列类型。

    返回 [{name, type, date_format}]，type 为 INTEGER/REAL/TEXT，
    date_format 非空表示该列是日期（存为 TEXT 但标注格式供 LLM 知道）。
    """
    if not rows:
        return []
    columns: list[dict[str, Any]] = []
    for key in rows[0].keys():
        values = [r[key] for r in rows if r[key] not in ("", None)]
        sql_type = "TEXT"
        date_fmt: str | None = None
        if values and all(_is_int(v) for v in values):
            sql_type = "INTEGER"
        elif values and all(_is_float(v) for v in values):
            # 纯整数也算 float 通过，但上面 INTEGER 优先；这里只剩浮点
            sql_type = "REAL"
        else:
            # 试试是不是日期列
            fmts = [_is_date(v) for v in values]
            if values and all(f and f == fmts[0] for f in fmts):
                date_fmt = fmts[0]
        columns.append({"name": key, "type": sql_type, "date_format": date_fmt})
    return columns


# ---- 表名 sanitize ----
def _sanitize_table_name(filename: str) -> str:
    """文件名 → u_<safe> 表名。保留中文/字母数字，其余转下划线。"""
    stem = filename.rsplit(".", 1)[0] if "." in filename else filename
    safe = re.sub(r"[^\w一-鿿]", "_", stem, flags=re.UNICODE)
    safe = re.sub(r"_+", "_", safe).strip("_")
    if not safe:
        safe = "data"
    return f"u_{safe}"


# ---- 元信息表 ----
def _ensure_meta(conn: sqlite3.Connection) -> None:
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS "{_META_TABLE}" (
            display_name TEXT PRIMARY KEY,
            table_name   TEXT NOT NULL,
            columns_json TEXT NOT NULL,
            row_count    INTEGER NOT NULL,
            created_at   TEXT NOT NULL
        )
        """
    )


def _value_for_type(value: str, sql_type: str) -> Any:
    """按推断类型把字符串转成 Python 值，空串转 None。"""
    if value == "" or value is None:
        return None
    if sql_type == "INTEGER":
        try:
            return int(value)
        except ValueError:
            return value
    if sql_type == "REAL":
        try:
            return float(value)
        except ValueError:
            return value
    return value


# ---- 对外 API ----
def ingest_csv(filename: str, content: bytes) -> dict[str, Any]:
    """解析 CSV 内容 → 建表 → 灌数 → 登记元信息。同名覆盖。

    返回 {display_name, table_name, columns, row_count}。
    """
    text = content.decode("utf-8-sig") if content.startswith(b"\xef\xbb\xbf") else content.decode("utf-8", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    rows = list(reader)
    if not rows:
        raise ValueError("CSV 为空或无数据行")

    table_name = _sanitize_table_name(filename)
    display_name = filename.rsplit(".", 1)[0] if "." in filename else filename
    columns = infer_column_types(rows)

    conn = get_connection()
    try:
        _ensure_meta(conn)
        conn.execute(f'DROP TABLE IF EXISTS "{table_name}"')
        col_defs = ", ".join(f'"{c["name"]}" {c["type"]}' for c in columns)
        conn.execute(f'CREATE TABLE "{table_name}" ({col_defs})')

        col_names = [c["name"] for c in columns]
        placeholders = ", ".join("?" * len(col_names))
        insert_sql = f'INSERT INTO "{table_name}" ({", ".join(f"""\"{n}\"""" for n in col_names)}) VALUES ({placeholders})'
        typed_rows = [
            tuple(_value_for_type(r.get(c, ""), t) for c, t in [(col["name"], col["type"]) for col in columns])
            for r in rows
        ]
        conn.executemany(insert_sql, typed_rows)

        conn.execute(f'DELETE FROM "{_META_TABLE}" WHERE table_name = ?', (table_name,))
        conn.execute(
            f'INSERT OR REPLACE INTO "{_META_TABLE}" (display_name, table_name, columns_json, row_count, created_at) VALUES (?, ?, ?, ?, ?)',
            (display_name, table_name, json.dumps(columns, ensure_ascii=False), len(rows), datetime.now().isoformat()),
        )
        conn.commit()
        _invalidate_caches()
        return {
            "display_name": display_name,
            "table_name": table_name,
            "columns": columns,
            "row_count": len(rows),
        }
    finally:
        conn.close()


def _invalidate_caches() -> None:
    """数据表结构 / 内容变化后主动清缓存（数据版本指纹之外的双保险）。"""
    try:
        from backend.optimization.cache_manager import invalidate_all

        invalidate_all()
    except Exception:  # noqa: BLE001 - 缓存失效失败不应阻断数据导入
        pass


def _table_columns(conn: sqlite3.Connection, table_name: str) -> list[dict[str, Any]]:
    rows = conn.execute(f'PRAGMA table_info("{table_name}")').fetchall()
    return [{"name": r["name"], "type": r["type"]} for r in rows]


def _table_row_count(conn: sqlite3.Connection, table_name: str) -> int:
    try:
        return int(conn.execute(f'SELECT COUNT(*) FROM "{table_name}"').fetchone()[0])
    except sqlite3.OperationalError:
        return 0


def list_tables() -> list[dict[str, Any]]:
    """返回所有可查表：内置业务表 + 上传表。

    只列出数据库中真实存在的表 / 视图：BUILTIN_TABLES 是期望清单，
    旧库迁移或简易测试库可能缺表，列出来反而会让「可查表」失真。
    """
    conn = get_connection()
    try:
        existing = {
            r["name"]
            for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type IN ('table', 'view')"
            ).fetchall()
        }
        result: list[dict[str, Any]] = [
            {
                "display_name": f"{label}（内置）",
                "table_name": name,
                "source": "builtin",
                "columns": _table_columns(conn, name),
                "row_count": _table_row_count(conn, name),
            }
            for name, label in BUILTIN_TABLES
            if name in existing
        ]
        try:
            rows = conn.execute(
                f'SELECT display_name, table_name, columns_json, row_count FROM "{_META_TABLE}" ORDER BY created_at DESC'
            ).fetchall()
        except sqlite3.OperationalError:
            rows = []
        for r in rows:
            cols = json.loads(r["columns_json"]) if r["columns_json"] else _table_columns(conn, r["table_name"])
            result.append(
                {
                    "display_name": r["display_name"],
                    "table_name": r["table_name"],
                    "source": "upload",
                    "columns": cols,
                    "row_count": r["row_count"],
                }
            )
        return result
    finally:
        conn.close()


def get_table_schema(table_name: str) -> list[dict[str, Any]] | None:
    """单表列结构。表不存在返回 None。"""
    conn = get_connection()
    try:
        exists = conn.execute(
            'SELECT name FROM sqlite_master WHERE type="table" AND name=?', (table_name,)
        ).fetchone()
        if not exists:
            return None
        return _table_columns(conn, table_name)
    finally:
        conn.close()


def drop_table(display_name: str) -> bool:
    """按显示名删除上传表 + 元信息。返回是否删除成功。"""
    conn = get_connection()
    try:
        _ensure_meta(conn)
        row = conn.execute(
            f'SELECT table_name FROM "{_META_TABLE}" WHERE display_name = ?', (display_name,)
        ).fetchone()
        if not row:
            return False
        table_name = row["table_name"]
        conn.execute(f'DROP TABLE IF EXISTS "{table_name}"')
        conn.execute(f'DELETE FROM "{_META_TABLE}" WHERE display_name = ?', (display_name,))
        conn.commit()
        _invalidate_caches()
        return True
    finally:
        conn.close()
```


### `backend/analysis/metrics_catalog.py`

> 已在第一批提供完整内容，此处不重复。


## 3. Prompt 模板


### `docs/technical/prompt_templates.md`

- 行数：62 ｜ 大小：2761 bytes ｜ 语言：markdown

````markdown
# Prompt 模板与工具定义

> 代码位置：`backend/agents/llm_sql_agent.py`
> 本文单独抽出提示词与工具 schema，方便评审时快速查看，不需要在 Agent 代码里翻找。

## 1. LLM SQL Agent · System Prompt

```text
你是一个数据查询 SQL Agent。

数据库里可能有内置表（本地生活平台 daily_metrics）和用户上传的任意数据表。你的任务：
把用户的自然语言问题翻译成 SQL，用 run_sql 工具在 SQLite 上执行，然后基于返回结果用中文回答用户。

规则：
1. 只能用 run_sql 工具，且只能执行只读 SELECT。
2. 一次调用一个查询；拿到结果后直接基于真实数据回答，不要编造数字。
3. 回答要简洁、给出具体数值，例如「GMV 最高的是酒店，合计 ¥332,800」。
4. 如果一次查询不够，可以多轮调用工具，也可以跨表 JOIN。
5. 上下文里给出了所有可用表的表名和列结构，SQL 里用上下文给出的表名。
6. 回答中的每一个数字都必须来自 run_sql 的真实返回结果；不要估算、补全或使用记忆中的数字。
7. 如果查询结果不足以支撑结论，明确说明「数据不足」，不要用推测代替数据。

{context}
```

`{context}` 由三层知识拼成：

```text
【数据库结构】相关表的结构（Prompt 压缩后只保留相关表，其余只给表名）
【业务术语】命中的业务术语
【指标口径】命中的指标定义、公式、来源、口径注意事项
```

## 2. run_sql 工具 Schema

```json
{
  "name": "run_sql",
  "description": "在 SQLite 数据库上执行只读 SELECT 查询，返回结果行（JSON）。可能有多张表（内置 daily_metrics 与用户上传的表，表名见 system 上下文），可跨表 JOIN。只允许 SELECT，禁止任何写操作。",
  "input_schema": {
    "type": "object",
    "properties": {
      "sql": {
        "type": "string",
        "description": "SQLite 查询语句，仅 SELECT。用 ? 作参数占位不可用，直接把值写进 SQL。"
      }
    },
    "required": ["sql"],
    "additionalProperties": false
  }
}
```

## 3. 提示词之外的三道约束

Prompt 只负责「让模型知道该怎么答」，不能保证答对。真正兜底的是代码层：

1. **执行前**：`backend/validators/sql_validator.py` 校验只读、单语句、表授权、指标口径；
2. **执行后**：`backend/validators/result_validator.py` 校验空结果、负值、比率越界、业务约束；
3. **回答后**：`backend/validators/evidence_validator.py` 校验结论里的数字能否在查询结果中找到。

模型生成的回答即使不遵守规则 6，第 3 步也会把它标记为「待复核」，而不是默认可信。
````


### `backend/agents/llm_sql_agent.py`

> 已在第一批提供完整内容，此处不重复。


## 4. Telemetry


### `backend/analysis/telemetry.py`

> 已在第一批提供完整内容，此处不重复。


## 5. 数据库建表与迁移


### `backend/database/schema.sql`

- 行数：15 ｜ 大小：728 bytes ｜ 语言：sql

```sql
-- 本地生活平台每日指标表
-- 数据源：data/raw/life_platform_daily.csv
CREATE TABLE IF NOT EXISTS daily_metrics (
    date         TEXT NOT NULL,   -- 日期 YYYY-MM-DD
    city         TEXT NOT NULL,    -- 城市，如 天津/北京/上海/广州
    category     TEXT NOT NULL,   -- 品类，如 餐饮/酒店/美业/娱乐
    impressions  INTEGER NOT NULL, -- 曝光
    clicks       INTEGER NOT NULL, -- 点击
    orders       INTEGER NOT NULL, -- 订单数
    gmv          REAL NOT NULL,    -- GMV（元）
    PRIMARY KEY (date, city, category)
);

CREATE INDEX IF NOT EXISTS idx_daily_metrics_city ON daily_metrics(city);
CREATE INDEX IF NOT EXISTS idx_daily_metrics_category ON daily_metrics(category);
```


### `backend/database/schema_core.sql`

- 行数：195 ｜ 大小：8395 bytes ｜ 语言：sql

```sql
-- ============================================================================
-- DataInsight Studio · 统一业务数据底座（V2 核心库）
--
-- 分层原则：三层事实互不替代
--   1) events   —— 客户端行为事实：用户「做了什么」。
--                  用户点了支付按钮（payment_click）只说明点了，不代表支付成功。
--   2) orders   —— 服务端订单事实：订单「是否存在」。
--   3) payments —— 资金流水事实：钱「是否到账」。
--                  「支付是否成功」的唯一判据是 payments.pay_status = 'success'，
--                  任何报表都不允许用 events 推导支付成功。
--
-- 维度表：users / shops / products / experiments
-- 桥接表：sessions / order_items / experiment_assignments / experiment_metrics
--
-- 约定：
--   * 全局主键 user_id 贯穿所有事实表，用户主数据只有 users 一处
--   * 业务时间字段（*_time / *_date）= 业务发生时间；
--     系统时间字段（created_at / received_at）= 落库时间
--   * 所有外键列声明 REFERENCES；连接层开启 PRAGMA foreign_keys=ON 后强制生效
-- ============================================================================

-- ---------- 维度：商家 ----------
CREATE TABLE IF NOT EXISTS shops (
    shop_id   TEXT PRIMARY KEY,
    shop_name TEXT NOT NULL,
    city      TEXT NOT NULL,
    category  TEXT NOT NULL
);

-- ---------- 维度：用户 ----------
-- experiment_group 为历史冗余字段（便于旧版分析直接取分组）；
-- 实验分组的唯一事实来源是 experiment_assignments。
CREATE TABLE IF NOT EXISTS users (
    user_id          TEXT PRIMARY KEY,
    city             TEXT NOT NULL,
    experiment_group TEXT NOT NULL DEFAULT 'control',
    register_time    TEXT NOT NULL DEFAULT '2026-08-16T00:00:00',
    channel          TEXT NOT NULL DEFAULT 'organic',
    user_level       TEXT NOT NULL DEFAULT 'normal',
    status           TEXT NOT NULL DEFAULT 'active',
    created_at       TEXT NOT NULL DEFAULT '2026-08-16T00:00:00'
);

-- ---------- 桥接：访问会话 ----------
CREATE TABLE IF NOT EXISTS sessions (
    session_id TEXT PRIMARY KEY,
    user_id    TEXT NOT NULL REFERENCES users(user_id),
    started_at TEXT NOT NULL,
    ended_at   TEXT,
    device     TEXT NOT NULL DEFAULT 'app',
    channel    TEXT NOT NULL DEFAULT 'organic',
    city       TEXT,
    created_at TEXT NOT NULL
);

-- ---------- 事实：行为事件（客户端上报，可能丢失 / 重复 / 越界）----------
CREATE TABLE IF NOT EXISTS events (
    event_id       TEXT PRIMARY KEY,
    user_id        TEXT NOT NULL REFERENCES users(user_id),
    session_id     TEXT NOT NULL REFERENCES sessions(session_id),
    event_name     TEXT NOT NULL,
    schema_version INTEGER NOT NULL DEFAULT 1,
    event_time     TEXT NOT NULL,
    received_at    TEXT NOT NULL,
    properties_json TEXT NOT NULL DEFAULT '{}',
    source         TEXT NOT NULL DEFAULT 'client',
    created_at     TEXT NOT NULL
);

-- ---------- 事实：错误事件（校验不通过时留痕，不进主表）----------
CREATE TABLE IF NOT EXISTS event_errors (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id      TEXT,
    user_id       TEXT,
    session_id    TEXT,
    event_name    TEXT,
    event_time    TEXT,
    error_code    TEXT NOT NULL,
    error_message TEXT NOT NULL,
    payload_json  TEXT NOT NULL,
    created_at    TEXT NOT NULL
);

-- ---------- 维度：商品（本地生活团购 / 到店服务 SKU）----------
CREATE TABLE IF NOT EXISTS products (
    product_id   TEXT PRIMARY KEY,
    shop_id      TEXT NOT NULL REFERENCES shops(shop_id),
    product_name TEXT NOT NULL,
    category     TEXT NOT NULL,
    city         TEXT NOT NULL,
    list_price   REAL NOT NULL,
    status       TEXT NOT NULL DEFAULT 'active',
    created_at   TEXT NOT NULL
);

-- ---------- 事实：订单（服务端）----------
-- city / category 是下单时刻的冗余快照，避免分析时每次 JOIN shops。
CREATE TABLE IF NOT EXISTS orders (
    order_id      TEXT PRIMARY KEY,
    user_id       TEXT NOT NULL REFERENCES users(user_id),
    shop_id       TEXT NOT NULL REFERENCES shops(shop_id),
    order_date    TEXT NOT NULL,
    order_time    TEXT NOT NULL,
    order_status  TEXT NOT NULL,
    pay_status    TEXT NOT NULL,
    total_amount  REAL NOT NULL,
    refund_amount REAL NOT NULL DEFAULT 0,
    city          TEXT NOT NULL,
    category      TEXT NOT NULL,
    channel       TEXT NOT NULL DEFAULT 'organic',
    created_at    TEXT NOT NULL
);

-- ---------- 事实：订单明细（一单多商品）----------
CREATE TABLE IF NOT EXISTS order_items (
    order_item_id TEXT PRIMARY KEY,
    order_id      TEXT NOT NULL REFERENCES orders(order_id),
    product_id    TEXT NOT NULL REFERENCES products(product_id),
    quantity      INTEGER NOT NULL,
    unit_price    REAL NOT NULL,
    amount        REAL NOT NULL,
    created_at    TEXT NOT NULL
);

-- ---------- 事实：支付流水（资金事实）----------
CREATE TABLE IF NOT EXISTS payments (
    payment_id     TEXT PRIMARY KEY,
    order_id       TEXT NOT NULL REFERENCES orders(order_id),
    user_id        TEXT NOT NULL REFERENCES users(user_id),
    pay_method     TEXT NOT NULL,
    pay_status     TEXT NOT NULL,
    pay_amount     REAL NOT NULL,
    paid_at        TEXT,
    failure_reason TEXT,
    created_at     TEXT NOT NULL
);

-- ---------- 维度：实验配置 ----------
CREATE TABLE IF NOT EXISTS experiments (
    experiment_id     TEXT PRIMARY KEY,
    name              TEXT NOT NULL,
    hypothesis        TEXT NOT NULL,
    status            TEXT NOT NULL,
    start_date        TEXT NOT NULL,
    end_date          TEXT,
    traffic_ratio     REAL NOT NULL DEFAULT 1.0,
    primary_metric    TEXT NOT NULL,
    guardrail_metrics TEXT NOT NULL DEFAULT '[]',
    alpha             REAL NOT NULL DEFAULT 0.05,
    power             REAL NOT NULL DEFAULT 0.8,
    mde               REAL,
    variants_json     TEXT NOT NULL,
    owner             TEXT NOT NULL DEFAULT '增长实验组',
    created_at        TEXT NOT NULL
);

-- ---------- 事实：实验分组（随机分流落地）----------
CREATE TABLE IF NOT EXISTS experiment_assignments (
    experiment_id TEXT NOT NULL REFERENCES experiments(experiment_id),
    user_id       TEXT NOT NULL REFERENCES users(user_id),
    variant       TEXT NOT NULL,
    assigned_at   TEXT NOT NULL,
    PRIMARY KEY (experiment_id, user_id)
);

-- ---------- 事实：实验指标结果（每个变体每个指标的落库结果）----------
CREATE TABLE IF NOT EXISTS experiment_metrics (
    metric_id     TEXT PRIMARY KEY,
    experiment_id TEXT NOT NULL REFERENCES experiments(experiment_id),
    variant       TEXT NOT NULL,
    metric_name   TEXT NOT NULL,
    metric_value  REAL NOT NULL,
    sample_size   INTEGER NOT NULL,
    computed_at   TEXT NOT NULL,
    UNIQUE (experiment_id, variant, metric_name)
);

-- ============================================================================
-- 索引
-- ============================================================================
CREATE INDEX IF NOT EXISTS idx_events_user_time   ON events(user_id, event_time);
CREATE INDEX IF NOT EXISTS idx_events_session     ON events(session_id);
CREATE INDEX IF NOT EXISTS idx_events_name_time   ON events(event_name, event_time);
CREATE INDEX IF NOT EXISTS idx_events_time        ON events(event_time);
CREATE INDEX IF NOT EXISTS idx_sessions_user      ON sessions(user_id, started_at);
CREATE INDEX IF NOT EXISTS idx_sessions_started   ON sessions(started_at);
CREATE INDEX IF NOT EXISTS idx_orders_user        ON orders(user_id, order_date);
CREATE INDEX IF NOT EXISTS idx_orders_date        ON orders(order_date);
CREATE INDEX IF NOT EXISTS idx_orders_pay_status  ON orders(pay_status, order_date);
CREATE INDEX IF NOT EXISTS idx_order_items_order  ON order_items(order_id);
CREATE INDEX IF NOT EXISTS idx_order_items_product ON order_items(product_id);
CREATE INDEX IF NOT EXISTS idx_payments_order     ON payments(order_id);
CREATE INDEX IF NOT EXISTS idx_payments_status    ON payments(pay_status, paid_at);
CREATE INDEX IF NOT EXISTS idx_assignments_user   ON experiment_assignments(user_id);
CREATE INDEX IF NOT EXISTS idx_event_errors_code  ON event_errors(error_code, created_at);
```


### `backend/database/migrate.py`

- 行数：163 ｜ 大小：6332 bytes ｜ 语言：python

```python
from __future__ import annotations

import sqlite3
from pathlib import Path

"""业务数据底座的原地迁移（V1 → V2）。

原则：**不换数据库**。life_platform.db 原地演进，只做加表、改名、补列——
已有的 daily_metrics、电商 CSV 数据、商家与用户数据都保留。

这次迁移做四件事：

1. **电商演示表改名**：原 `products` / `orders` / `traffic` / `ads` / `reviews`
   是另一条业务线（数码商品电商）的 CSV 演示数据，和本地生活平台的商品/订单
   同名不同义。改名成 `ec_*` 前缀，把 `products` / `orders` 这两个名字还给
   统一业务模型。改名保留数据，SQL Agent 与上传表功能都不受影响。
   —— 同名不同义是埋点/指标口径混乱最常见的来源，这里从表名上就掐断。

2. **核心表建表**：users / sessions / events / products / orders / order_items /
   payments / experiments / experiment_assignments / experiment_metrics，
   全部带主键、外键与索引（见 schema_core.sql）。

3. **user_orders 兼容化**：老库里的扁平订单表归档为 legacy_user_orders
   （数据保留、可追溯），同名位置放一个**视图**，指向新标准订单表的
   「支付成功」口径。这样经营分析、指标口径、评测用例里的既有 SQL
   继续可用，而底层已经是规范的三段式模型（订单头 / 明细 / 支付流水）。

4. **users 表补列**：补齐 register_time / channel / user_level / status /
   created_at，老库用 ALTER TABLE ADD COLUMN 补，不丢数据。
"""

CORE_SCHEMA_PATH = Path(__file__).resolve().parent / "schema_core.sql"

# 电商演示表改名映射：旧名 → 新名
ECOMMERCE_RENAMES: dict[str, str] = {
    "products": "ec_products",
    "orders": "ec_orders",
    "traffic": "ec_traffic",
    "ads": "ec_ads",
    "reviews": "ec_reviews",
}

# 老库的用户订单明细归档名
LEGACY_ORDERS_ARCHIVE = "legacy_user_orders"

# users 表增量补列：列名 → 列定义（老库 ALTER 补齐，新库由 schema_core 建全）
_USER_COLUMN_DDL: dict[str, str] = {
    "register_time": "TEXT NOT NULL DEFAULT '2026-07-17T00:00:00'",
    "channel": "TEXT NOT NULL DEFAULT 'organic'",
    "user_level": "TEXT NOT NULL DEFAULT 'normal'",
    "status": "TEXT NOT NULL DEFAULT 'active'",
    "created_at": "TEXT NOT NULL DEFAULT '2026-07-17T00:00:00'",
}

# user_orders 兼容视图：只暴露「已支付成功」的订单，与经营分析的历史口径一致。
USER_ORDERS_VIEW_SQL = """
CREATE VIEW IF NOT EXISTS user_orders AS
SELECT
    o.order_id       AS order_id,
    o.user_id        AS user_id,
    o.shop_id        AS shop_id,
    o.city           AS city,
    o.category       AS category,
    o.order_date     AS order_date,
    o.total_amount   AS gmv
FROM orders o
WHERE o.pay_status = 'success'
"""


def _table_exists(conn: sqlite3.Connection, name: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (name,)
    ).fetchone()
    return row is not None


def _view_exists(conn: sqlite3.Connection, name: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='view' AND name=?", (name,)
    ).fetchone()
    return row is not None


def _object_exists(conn: sqlite3.Connection, name: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE name=?", (name,)
    ).fetchone()
    return row is not None


def _columns(conn: sqlite3.Connection, table: str) -> set[str]:
    return {r["name"] for r in conn.execute(f"PRAGMA table_info({table})")}


def rename_ecommerce_tables(conn: sqlite3.Connection) -> list[str]:
    """把电商演示表改名成 ec_*，保留数据。返回实际改名的表。

    幂等：只在「ec_ 表还不存在」时执行。一旦 ec_products 落地，说明改名已完成，
    后续不再触碰 products / orders——因为迁移后这两个名字属于核心业务表，
    被 order_items / payments 的外键引用，再 rename/drop 会破坏引用完整性。
    """
    if _object_exists(conn, "ec_products"):
        return []
    renamed: list[str] = []
    for old, new in ECOMMERCE_RENAMES.items():
        if not _table_exists(conn, old):
            continue
        conn.execute(f"ALTER TABLE {old} RENAME TO {new}")
        renamed.append(old)
    return renamed


def create_core_tables(conn: sqlite3.Connection) -> None:
    """按 schema_core.sql 建核心表（全部 IF NOT EXISTS，可重复执行）。"""
    conn.executescript(CORE_SCHEMA_PATH.read_text(encoding="utf-8"))


def upgrade_users_table(conn: sqlite3.Connection) -> list[str]:
    """给老 users 表补齐新列。返回实际补齐的列名。"""
    if not _table_exists(conn, "users"):
        return []
    existing = _columns(conn, "users")
    added: list[str] = []
    for name, ddl in _USER_COLUMN_DDL.items():
        if name in existing:
            continue
        conn.execute(f"ALTER TABLE users ADD COLUMN {name} {ddl}")
        added.append(name)
    return added


def archive_legacy_user_orders(conn: sqlite3.Connection) -> bool:
    """把老的扁平订单表归档为 legacy_user_orders（保留数据，不删）。"""
    if not _table_exists(conn, "user_orders"):
        return False
    if _object_exists(conn, LEGACY_ORDERS_ARCHIVE):
        conn.execute("DROP TABLE user_orders")
        return True
    conn.execute(f"ALTER TABLE user_orders RENAME TO {LEGACY_ORDERS_ARCHIVE}")
    return True


def create_user_orders_view(conn: sqlite3.Connection) -> None:
    """建立 user_orders 兼容视图（成功支付口径）。"""
    if _table_exists(conn, "user_orders"):
        conn.execute("DROP TABLE user_orders")
    conn.executescript(USER_ORDERS_VIEW_SQL)


def migrate(conn: sqlite3.Connection) -> dict[str, object]:
    """执行完整迁移，返回各步骤结果摘要（幂等，可重复调用）。"""
    renamed = rename_ecommerce_tables(conn)
    create_core_tables(conn)
    added_columns = upgrade_users_table(conn)
    archived = archive_legacy_user_orders(conn)
    create_user_orders_view(conn)
    conn.commit()
    return {
        "renamed_ecommerce_tables": renamed,
        "added_user_columns": added_columns,
        "archived_legacy_orders": archived,
    }
```


### `backend/database/seed.py`

- 行数：38 ｜ 大小：1078 bytes ｜ 语言：python

```python
from __future__ import annotations

import csv
import sqlite3
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
CSV_PATH = ROOT_DIR / "data" / "raw" / "life_platform_daily.csv"


def seed_daily_metrics(conn: sqlite3.Connection) -> int:
    """从 life_platform_daily.csv 灌入 daily_metrics 表。返回插入行数。"""
    if not CSV_PATH.exists():
        raise FileNotFoundError(f"缺少原始数据：{CSV_PATH}")

    with CSV_PATH.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    conn.executemany(
        """
        INSERT OR REPLACE INTO daily_metrics
            (date, city, category, impressions, clicks, orders, gmv)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                r["date"],
                r["city"],
                r["category"],
                int(r["impressions"]),
                int(r["clicks"]),
                int(r["orders"]),
                float(r["gmv"]),
            )
            for r in rows
        ],
    )
    return len(rows)
```


### `backend/database/seed_core.py`

- 行数：749 ｜ 大小：28716 bytes ｜ 语言：python

```python
from __future__ import annotations

import json
import random
import sqlite3
from datetime import date, datetime, timedelta

from backend.database.connection import get_connection
from backend.experiments.randomization import assign_variant

"""统一业务底座的确定性演示数据（90 天行为 + 交易事实）。

设计要点——三层事实必须**真的**是三层，否则「点击支付 ≠ 支付成功」只是口号：

- `events`   客户端行为事实。用户在 App 里的每一次动作，包括 add_cart、
              order_submit、pay_click、pay_success。
- `orders`   服务端订单事实。只有真正落库的订单才有行。
- `payments` 资金流水事实。支付成功与否只由 payments.pay_status 说了算。

数据里刻意埋了三种「不一致」，用来验证上层分析有没有偷懒：

1. **支付失败**：12 位买家各有一笔支付失败的订单（订单存在、pay_click 事件存在、
   但没有成功支付流水）。→ 漏斗的「支付成功」环节必须读 payments，
   读 events 会多算；GMV 口径只算成功支付，读 orders 的全部金额会多算。
2. **客户端误报**：其中 2 笔失败支付还上报了 pay_success 事件。→ 事件不是真相，
   数据质量检查必须能把它揪出来。
3. **未成单**：480 位只逛不买的用户会走到 add_cart 但不 order_submit，
   → 漏斗在 add_cart → order_submit 处有真实损耗。

窗口：2026-07-17 ~ 2026-09-14（90 天），末日与 daily_metrics 的最后一天对齐，
保证「最近 7 天」在两层数据里指的是同一段时间。

所有随机数都走固定种子，任何人重跑得到同一份数据。
"""

SEED = 20260901
WINDOW_DAYS = 90
END_DATE = date(2026, 9, 14)
START_DATE = END_DATE - timedelta(days=WINDOW_DAYS - 1)

CITIES = ("天津", "北京", "上海", "广州")
CATEGORIES = ("餐饮", "酒店", "美业", "娱乐")
BASE_PRICE = {"餐饮": 80.0, "酒店": 250.0, "美业": 150.0, "娱乐": 120.0}
CHANNELS = ("organic", "ads", "search", "social", "referral")
DEVICES = ("iOS", "Android", "H5", "mini_program")
USER_LEVELS = ("normal", "silver", "gold")

# 买家（老库口径：120 位，各 10 笔成交）+ 浏览型用户（只逛不买）
BUYER_COUNT = 120
BROWSER_COUNT = 480
TOTAL_USERS = BUYER_COUNT + BROWSER_COUNT

# 买家除老库的 10 笔之外，再补 4 笔更早的历史订单，让 cohort 有回看空间
HISTORY_ORDERS_PER_BUYER = 4

# 支付失败订单：每组 6 位买家各 1 笔，保证两组「成功订单数」完全一致
FAILED_PAYMENT_USERS_PER_GROUP = 6
# 其中 2 笔额外上报 pay_success 事件（客户端误报），用于数据质量检查
MISREPORT_PAYMENT_COUNT = 2

BUSINESS_EXPERIMENT_ID = "exp_checkout_uplift_2026_09"
EXPERIMENT_SALT = "di-biz-v1"
VARIANTS = (("control", 0.5), ("treatment", 0.5))
TREATMENT_LIFT = 1.08  # treatment 组客单价高约 8%，用于演示显著差异


# --------------------------------------------------------------------------
# 时间与工具
# --------------------------------------------------------------------------

def date_of(index: int) -> date:
    return START_DATE + timedelta(days=index)


def iso(day: date, hour: int, minute: int, second: int = 0) -> str:
    return f"{day.isoformat()}T{hour:02d}:{minute:02d}:{second:02d}"


def _daily(date_str: str) -> str:
    return f"{date_str}T00:00:00"


# --------------------------------------------------------------------------
# 维度数据
# --------------------------------------------------------------------------

def _shops() -> list[tuple]:
    """24 家商家：每城市 6 家，品类轮转。沿用老库 id 与命名。"""
    shops = []
    idx = 0
    for city in CITIES:
        for i in range(6):
            idx += 1
            category = CATEGORIES[i % len(CATEGORIES)]
            shops.append((f"s{idx:03d}", f"{city}{category}{i + 1}店", city, category))
    return shops


def _products(shops: list[tuple]) -> list[tuple]:
    """每个商家 3 个团购/到店 SKU，标价围绕品类基准价浮动。"""
    rng = random.Random(SEED + 1)
    products = []
    for shop_id, shop_name, city, category in shops:
        for k in range(3):
            product_id = f"P{shop_id[1:]}{k + 1:02d}"
            list_price = round(BASE_PRICE[category] * rng.uniform(0.8, 1.2), 2)
            products.append(
                (
                    product_id,
                    shop_id,
                    f"{shop_name}·套餐{k + 1}",
                    category,
                    city,
                    list_price,
                    "active",
                    _daily(START_DATE.isoformat()),
                )
            )
    return products


def _users() -> list[dict]:
    """600 位用户：120 位买家（含老库 1200 笔成交口径）+ 480 位只逛不买。"""
    rng = random.Random(SEED + 2)
    users: list[dict] = []
    for i in range(TOTAL_USERS):
        user_id = f"u{i + 1:04d}"
        city = CITIES[i % len(CITIES)]
        # 买家集中在窗口早期注册（与老库 7 天成交窗口衔接），
        # 浏览型用户注册更晚 —— cohort 才有层次，活跃/留存曲线才有形状
        register_idx = rng.randint(0, 12) if i < BUYER_COUNT else rng.randint(0, 60)
        kind = "buyer" if i < BUYER_COUNT else "browser"
        group = assign_variant(
            user_id, BUSINESS_EXPERIMENT_ID, dict(VARIANTS), salt=EXPERIMENT_SALT
        )
        users.append(
            {
                "user_id": user_id,
                "city": city,
                "experiment_group": group,
                "register_time": iso(
                    date_of(register_idx), rng.randint(8, 22), rng.randint(0, 59)
                ),
                "channel": CHANNELS[rng.randrange(len(CHANNELS))],
                "user_level": USER_LEVELS[rng.randrange(len(USER_LEVELS))],
                "status": "active",
                "kind": kind,
                "register_idx": register_idx,
            }
        )
    return users


# --------------------------------------------------------------------------
# 交易事实：订单 → 明细 → 支付
# --------------------------------------------------------------------------

def _make_order(
    order_id: str,
    user: dict,
    shop_id: str,
    category: str,
    order_date: date,
    hour: int,
    minute: int,
    amount: float,
    pay_status: str,
    source: str,
) -> dict:
    return {
        "order_id": order_id,
        "user_id": user["user_id"],
        "shop_id": shop_id,
        "order_date": order_date.isoformat(),
        "order_time": iso(order_date, hour, minute),
        "order_status": "completed" if pay_status == "success" else "cancelled",
        "pay_status": pay_status,
        "total_amount": amount,
        "refund_amount": 0.0,
        "city": user["city"],
        "category": category,
        "channel": user["channel"],
        "source": source,
        "variant": user["experiment_group"],
    }


class _OrderIdSeq:
    """共享订单号计数器：三类订单（老库 / 历史 / 失败）共用一个序列，
    避免各自从 1 起号导致 ID 冲突、INSERT OR REPLACE 互相覆盖。"""

    def __init__(self) -> None:
        self.n = 0

    def next(self) -> str:
        self.n += 1
        return f"ORD{self.n:06d}"


def _legacy_orders(
    users: list[dict], shops: list[tuple], seq: _OrderIdSeq
) -> list[dict]:
    """老库口径的成交：120 位买家 × 10 笔，集中在最近 7 天。

    数值口径与老 seed_business 一致（品类基准价 × 0.7~1.3，treatment ×1.08），
    保证经营分析与 A/B 实验的结论保持稳定。
    """
    rng = random.Random(SEED + 3)
    city_shops: dict[str, list[tuple[str, str]]] = {}
    for sid, _, scity, scat in shops:
        city_shops.setdefault(scity, []).append((sid, scat))

    dates = [f"2026-09-{d:02d}" for d in range(8, 15)]
    orders: list[dict] = []
    for user in users:
        if user["kind"] != "buyer":
            continue
        for _ in range(10):
            shop_id, category = rng.choice(city_shops[user["city"]])
            amount = round(
                BASE_PRICE[category]
                * rng.uniform(0.7, 1.3)
                * (TREATMENT_LIFT if user["experiment_group"] == "treatment" else 1.0),
                2,
            )
            order_date = date.fromisoformat(rng.choice(dates))
            orders.append(
                _make_order(
                    seq.next(),
                    user,
                    shop_id,
                    category,
                    order_date,
                    rng.randint(8, 23),
                    rng.randint(0, 59),
                    amount,
                    "success",
                    "legacy",
                )
            )
    return orders


def _history_orders(
    users: list[dict], shops: list[tuple], seq: _OrderIdSeq
) -> list[dict]:
    """买家更早的历史订单：让 90 天窗口内的订单与 cohort 都能回看。"""
    rng = random.Random(SEED + 4)
    city_shops: dict[str, list[tuple[str, str]]] = {}
    for sid, _, scity, scat in shops:
        city_shops.setdefault(scity, []).append((sid, scat))

    orders: list[dict] = []
    for user in users:
        if user["kind"] != "buyer":
            continue
        used_days: set[int] = set()
        for _ in range(HISTORY_ORDERS_PER_BUYER):
            idx = rng.randint(user["register_idx"], WINDOW_DAYS - 8)
            while idx in used_days:
                idx = rng.randint(user["register_idx"], WINDOW_DAYS - 8)
            used_days.add(idx)
            shop_id, category = rng.choice(city_shops[user["city"]])
            amount = round(
                BASE_PRICE[category]
                * rng.uniform(0.7, 1.3)
                * (TREATMENT_LIFT if user["experiment_group"] == "treatment" else 1.0),
                2,
            )
            orders.append(
                _make_order(
                    seq.next(),
                    user,
                    shop_id,
                    category,
                    date_of(idx),
                    rng.randint(8, 23),
                    rng.randint(0, 59),
                    amount,
                    "success",
                    "app",
                )
            )
    return orders


def _failed_payment_orders(
    users: list[dict], shops: list[tuple], seq: _OrderIdSeq
) -> list[dict]:
    """每组 6 位买家各加一笔「支付失败」订单。

    两组人数相同 → 两组的成功订单数完全一致，A/B 的人均订单数护栏不会被污染。
    其中 2 笔额外标记为「客户端误报成功」，供数据质量检查演示。
    """
    rng = random.Random(SEED + 6)
    by_group: dict[str, list[dict]] = {}
    for user in users:
        if user["kind"] == "buyer":
            by_group.setdefault(user["experiment_group"], []).append(user)

    city_shops: dict[str, list[tuple[str, str]]] = {}
    for sid, _, scity, scat in shops:
        city_shops.setdefault(scity, []).append((sid, scat))

    failed: list[dict] = []
    for group, members in sorted(by_group.items()):
        for user in rng.sample(members, FAILED_PAYMENT_USERS_PER_GROUP):
            shop_id, category = rng.choice(city_shops[user["city"]])
            amount = round(BASE_PRICE[category] * rng.uniform(0.7, 1.3), 2)
            order = _make_order(
                seq.next(),
                user,
                shop_id,
                category,
                date_of(rng.randint(WINDOW_DAYS - 7, WINDOW_DAYS - 1)),
                rng.randint(8, 23),
                rng.randint(0, 59),
                amount,
                "failed",
                "app",
            )
            failed.append(order)

    # 挑 2 笔失败订单，模拟「客户端误报支付成功」
    rng.shuffle(failed)
    for order in failed[:MISREPORT_PAYMENT_COUNT]:
        order["misreport_pay_success"] = True
    return failed


def _order_items(orders: list[dict], products: list[tuple]) -> list[tuple]:
    """订单明细：明细金额之和恒等于订单金额（可校验的硬约束）。"""
    rng = random.Random(SEED + 5)
    by_shop: dict[str, list[tuple]] = {}
    for p in products:
        by_shop.setdefault(p[1], []).append(p)

    items: list[tuple] = []
    for order in orders:
        candidates = by_shop.get(order["shop_id"], [])
        if not candidates:
            continue
        if order["source"] == "legacy":
            # 老库只有「一单一个品类」的扁平数据：明细金额取订单实际成交额
            items.append(
                (
                    f"ITM{order['order_id'][3:]}-1",
                    order["order_id"],
                    candidates[0][0],
                    1,
                    order["total_amount"],
                    order["total_amount"],
                    order["order_time"],
                )
            )
            continue
        n = rng.randint(1, 3)
        chosen = rng.sample(candidates, min(n, len(candidates)))
        remaining = order["total_amount"]
        for i, p in enumerate(chosen):
            if i == len(chosen) - 1:
                amount = round(remaining, 2)
            else:
                amount = round(order["total_amount"] * rng.uniform(0.3, 0.6), 2)
                remaining = round(remaining - amount, 2)
            items.append(
                (
                    f"ITM{order['order_id'][3:]}-{i + 1}",
                    order["order_id"],
                    p[0],
                    1,
                    amount,
                    amount,
                    order["order_time"],
                )
            )
    return items


def _payments(orders: list[dict]) -> list[tuple]:
    """支付流水：订单成功 → success；失败订单 → failed 且没有 paid_at。"""
    rows = []
    for order in orders:
        success = order["pay_status"] == "success"
        rows.append(
            (
                f"PAY{order['order_id'][3:]}",
                order["order_id"],
                order["user_id"],
                "wechat" if success else "alipay",
                "success" if success else "failed",
                order["total_amount"],
                order["order_time"] if success else None,
                None if success else "用户支付超时",
                order["order_time"],
            )
        )
    return rows


# --------------------------------------------------------------------------
# 行为事实：会话 + 事件
# --------------------------------------------------------------------------

def _sessions_and_events(
    users: list[dict], orders: list[dict], rng: random.Random
) -> tuple[list[tuple], list[tuple]]:
    """生成 90 天的会话与事件。

    事件流必须与订单事实对得上：
    - 有订单的当天，对应会话里出现 order_submit / pay_click / pay_success
    - 只逛不买的用户，最多走到 add_cart
    - 支付失败订单也有 pay_click 事件（点了但没付成功）
    - 少数失败订单还上报 pay_success（客户端误报）
    """
    orders_by_user_day: dict[tuple[str, str], list[dict]] = {}
    for order in orders:
        orders_by_user_day.setdefault((order["user_id"], order["order_date"]), []).append(order)

    sessions: list[tuple] = []
    events: list[tuple] = []
    session_seq = 0
    event_seq = 0

    for user in users:
        # 活跃画像：重度/中度/轻度，叠加随窗口推进的轻微衰减
        profile = rng.random()
        if profile < 0.3:
            base_active, sessions_per_day = 0.78, 2
        elif profile < 0.75:
            base_active, sessions_per_day = 0.46, 1
        else:
            base_active, sessions_per_day = 0.18, 1
        if user["kind"] == "buyer":
            base_active = min(0.95, base_active + 0.12)

        for idx in range(user["register_idx"], WINDOW_DAYS):
            day = date_of(idx)
            decay = 1.0 - 0.25 * (idx / WINDOW_DAYS)
            if rng.random() > base_active * decay:
                continue

            day_orders = orders_by_user_day.get((user["user_id"], day.isoformat()), [])
            n_sessions = max(sessions_per_day if rng.random() < 0.35 else 1, len(day_orders))
            for s in range(n_sessions):
                session_seq += 1
                session_id = f"ses{session_seq:07d}"
                started = iso(day, rng.randint(7, 22), rng.randint(0, 59))
                ended_dt = datetime.fromisoformat(started) + timedelta(
                    seconds=rng.randint(30, 900)
                )
                sessions.append(
                    (
                        session_id,
                        user["user_id"],
                        started,
                        ended_dt.isoformat(timespec="seconds"),
                        DEVICES[rng.randrange(len(DEVICES))],
                        user["channel"],
                        user["city"],
                        started,
                    )
                )

                order = day_orders[s] if s < len(day_orders) else None
                cursor = datetime.fromisoformat(started)

                def emit(name: str, props: dict, offset: int) -> None:
                    nonlocal event_seq
                    event_seq += 1
                    t = cursor + timedelta(seconds=offset)
                    events.append(
                        (
                            f"evt_{event_seq:08d}",
                            user["user_id"],
                            session_id,
                            name,
                            1,
                            t.isoformat(timespec="seconds"),
                            t.isoformat(timespec="seconds"),
                            json.dumps(props, ensure_ascii=False),
                            "client",
                            t.isoformat(timespec="seconds"),
                        )
                    )

                emit("app_launch", {"source": user["channel"], "device": "app"}, 0)
                offset = rng.randint(3, 25)
                if rng.random() < 0.86:
                    emit(
                        "page_view",
                        {"page": rng.choice(("home", "feed", "search")), "module": "main"},
                        offset,
                    )
                    offset += rng.randint(3, 20)
                if rng.random() < 0.62:
                    emit("category_view", {"category": rng.choice(CATEGORIES)}, offset)
                    offset += rng.randint(3, 20)

                if order is not None:
                    # 有订单：走到下单 → 点支付 → （成功才报 pay_success）
                    product_id = f"P{order['shop_id'][1:]}01"
                    emit(
                        "product_view",
                        {
                            "product_id": product_id,
                            "category": order["category"],
                            "position": rng.randint(1, 20),
                            "source": "category",
                        },
                        offset,
                    )
                    offset += rng.randint(4, 30)
                    emit("add_cart", {"product_id": product_id, "quantity": 1}, offset)
                    offset += rng.randint(4, 30)
                    emit(
                        "order_submit",
                        {
                            "order_id": order["order_id"],
                            "amount": order["total_amount"],
                            "item_count": 1,
                        },
                        offset,
                    )
                    offset += rng.randint(3, 25)
                    emit(
                        "pay_click",
                        {
                            "order_id": order["order_id"],
                            "amount": order["total_amount"],
                            "pay_method": "wechat",
                        },
                        offset,
                    )
                    offset += rng.randint(3, 20)
                    if order["pay_status"] == "success" or order.get("misreport_pay_success"):
                        emit(
                            "pay_success",
                            {"order_id": order["order_id"], "amount": order["total_amount"]},
                            offset,
                        )
                    continue

                # 无订单：最多走到加购，之后流失
                if rng.random() < 0.58:
                    product_id = f"P{rng.randint(1, 24):03d}{rng.randint(1, 3):02d}"
                    emit(
                        "product_view",
                        {
                            "product_id": product_id,
                            "category": rng.choice(CATEGORIES),
                            "position": rng.randint(1, 20),
                            "source": rng.choice(("category", "search", "feed")),
                        },
                        offset,
                    )
                    offset += rng.randint(4, 30)
                    if rng.random() < 0.34:
                        emit(
                            "add_cart",
                            {"product_id": product_id, "quantity": rng.randint(1, 2)},
                            offset,
                        )

    return sessions, events


# --------------------------------------------------------------------------
# 实验层
# --------------------------------------------------------------------------

def _experiments() -> list[tuple]:
    return [
        (
            BUSINESS_EXPERIMENT_ID,
            "结算页改版实验",
            "简化结算路径可降低下单摩擦，从而提升人均 GMV。",
            "completed",
            (START_DATE + timedelta(days=30)).isoformat(),
            END_DATE.isoformat(),
            1.0,
            "人均 GMV",
            json.dumps(["人均订单数", "客单价", "支付成功率"], ensure_ascii=False),
            0.05,
            0.8,
            0.08,
            json.dumps([{"name": n, "weight": w} for n, w in VARIANTS], ensure_ascii=False),
            "增长实验组",
            _daily(START_DATE.isoformat()),
        )
    ]


def _assignments(users: list[dict]) -> list[tuple]:
    return [
        (
            BUSINESS_EXPERIMENT_ID,
            user["user_id"],
            user["experiment_group"],
            _daily(user["register_time"][:10]),
        )
        for user in users
    ]


def _experiment_metrics(orders: list[dict]) -> list[tuple]:
    """每个变体的主指标与护栏指标落库结果（实验结束后 T+1 写入）。"""
    from backend.experiments.metric_analysis import variant_metric_summary

    summary = variant_metric_summary(orders)
    rows = []
    for group, metrics in summary.items():
        for metric_name, (value, sample) in metrics.items():
            rows.append(
                (
                    f"METRIC-{BUSINESS_EXPERIMENT_ID}-{group}-{metric_name}",
                    BUSINESS_EXPERIMENT_ID,
                    group,
                    metric_name,
                    round(float(value), 4),
                    int(sample),
                    _daily(END_DATE.isoformat()),
                )
            )
    return rows


# --------------------------------------------------------------------------
# 落库
# --------------------------------------------------------------------------

def _has_data(conn: sqlite3.Connection, table: str) -> bool:
    try:
        return conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] > 0
    except sqlite3.OperationalError:
        return False


def ensure_core_data() -> dict[str, int]:
    """幂等生成统一业务底座的演示数据。返回各表行数。"""
    conn = get_connection()
    try:
        if _has_data(conn, "orders") and _has_data(conn, "events"):
            return _counts(conn)

        rng = random.Random(SEED)
        shops = _shops()
        products = _products(shops)
        users = _users()

        seq = _OrderIdSeq()
        legacy = _legacy_orders(users, shops, seq)
        history = _history_orders(users, shops, seq)
        failed = _failed_payment_orders(users, shops, seq)
        orders = legacy + history + failed
        items = _order_items(orders, products)
        payments = _payments(orders)
        sessions, events = _sessions_and_events(users, orders, rng)

        conn.executemany(
            "INSERT OR REPLACE INTO shops (shop_id, shop_name, city, category) VALUES (?, ?, ?, ?)",
            shops,
        )
        conn.executemany(
            "INSERT OR REPLACE INTO products (product_id, shop_id, product_name, category, city, "
            "list_price, status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            products,
        )
        conn.executemany(
            "INSERT OR REPLACE INTO users (user_id, city, experiment_group, register_time, channel, "
            "user_level, status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            [
                (
                    u["user_id"], u["city"], u["experiment_group"], u["register_time"],
                    u["channel"], u["user_level"], u["status"], u["register_time"],
                )
                for u in users
            ],
        )
        conn.executemany(
            "INSERT OR REPLACE INTO orders (order_id, user_id, shop_id, order_date, order_time, "
            "order_status, pay_status, total_amount, refund_amount, city, category, channel, "
            "created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [
                (
                    o["order_id"], o["user_id"], o["shop_id"], o["order_date"], o["order_time"],
                    o["order_status"], o["pay_status"], o["total_amount"], o["refund_amount"],
                    o["city"], o["category"], o["channel"], o["order_time"],
                )
                for o in orders
            ],
        )
        conn.executemany(
            "INSERT OR REPLACE INTO order_items (order_item_id, order_id, product_id, quantity, "
            "unit_price, amount, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            items,
        )
        conn.executemany(
            "INSERT OR REPLACE INTO payments (payment_id, order_id, user_id, pay_method, pay_status, "
            "pay_amount, paid_at, failure_reason, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            payments,
        )
        conn.executemany(
            "INSERT OR REPLACE INTO sessions (session_id, user_id, started_at, ended_at, device, "
            "channel, city, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            sessions,
        )
        conn.executemany(
            "INSERT OR REPLACE INTO events (event_id, user_id, session_id, event_name, schema_version, "
            "event_time, received_at, properties_json, source, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            events,
        )
        conn.executemany(
            "INSERT OR REPLACE INTO experiments (experiment_id, name, hypothesis, status, start_date, "
            "end_date, traffic_ratio, primary_metric, guardrail_metrics, alpha, power, mde, "
            "variants_json, owner, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            _experiments(),
        )
        conn.executemany(
            "INSERT OR REPLACE INTO experiment_assignments (experiment_id, user_id, variant, "
            "assigned_at) VALUES (?, ?, ?, ?)",
            _assignments(users),
        )
        conn.executemany(
            "INSERT OR REPLACE INTO experiment_metrics (metric_id, experiment_id, variant, metric_name, "
            "metric_value, sample_size, computed_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            _experiment_metrics(orders),
        )
        conn.commit()
        return _counts(conn)
    finally:
        conn.close()


def _counts(conn: sqlite3.Connection) -> dict[str, int]:
    out: dict[str, int] = {}
    for table in (
        "shops", "products", "users", "sessions", "events",
        "orders", "order_items", "payments",
        "experiments", "experiment_assignments", "experiment_metrics",
    ):
        out[table] = int(conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])
    return out


def data_window() -> dict[str, str]:
    """演示数据覆盖的时间窗口（供 API 与文档引用）。"""
    return {"start": START_DATE.isoformat(), "end": END_DATE.isoformat()}
```


### `backend/database/seed_business.py`

- 行数：132 ｜ 大小：4942 bytes ｜ 语言：python

```python
from __future__ import annotations

import random
import sqlite3

from backend.database.connection import get_connection

"""造一份带用户/商家/实验分组的明细数据（合成演示数据，确定性生成）。

daily_metrics 是聚合表（日期×城市×品类），没有用户/商家粒度。为了演示
「用户分层」「商家分层」「A/B 实验分析」，这里生成一份订单明细：

- users        用户（城市 + 实验分组）
- shops        商家（城市 + 品类）
- user_orders  订单明细（用户 → 商家 → GMV）

实验设计：users 随机 50/50 分到 control / treatment，treatment 组客单价高约 8%，
用于演示「A/B 实验分析」能检测到显著差异。用固定随机种子保证可复现。
"""

CITIES = ("天津", "北京", "上海", "广州")
CATEGORIES = ("餐饮", "酒店", "美业", "娱乐")
# 品类基准客单价（元）
_BASE_PRICE = {"餐饮": 80.0, "酒店": 250.0, "美业": 150.0, "娱乐": 120.0}
_TREATMENT_LIFT = 1.08  # treatment 组客单价提升 8%
_SEED = 42


def _ensure_tables(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS users (
            user_id          TEXT PRIMARY KEY,
            city             TEXT NOT NULL,
            experiment_group TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS shops (
            shop_id   TEXT PRIMARY KEY,
            shop_name TEXT NOT NULL,
            city      TEXT NOT NULL,
            category  TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS user_orders (
            order_id   INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id    TEXT NOT NULL,
            shop_id    TEXT NOT NULL,
            city       TEXT NOT NULL,
            category   TEXT NOT NULL,
            order_date TEXT NOT NULL,
            gmv        REAL NOT NULL
        );
        """
    )


def _has_data(conn: sqlite3.Connection) -> bool:
    try:
        n = conn.execute("SELECT COUNT(*) FROM user_orders").fetchone()[0]
    except sqlite3.OperationalError:
        return False
    return n > 0


def ensure_business_data() -> dict[str, int]:
    """幂等生成业务明细数据。返回 {users, shops, orders} 行数。"""
    conn = get_connection()
    try:
        _ensure_tables(conn)
        if _has_data(conn):
            return {
                "users": conn.execute("SELECT COUNT(*) FROM users").fetchone()[0],
                "shops": conn.execute("SELECT COUNT(*) FROM shops").fetchone()[0],
                "orders": conn.execute("SELECT COUNT(*) FROM user_orders").fetchone()[0],
            }

        rng = random.Random(_SEED)

        # 商家：每城市 6 家，品类轮转
        shops = []
        shop_idx = 0
        for city in CITIES:
            for i in range(6):
                shop_idx += 1
                category = CATEGORIES[i % len(CATEGORIES)]
                shops.append(
                    (f"s{shop_idx:03d}", f"{city}{category}{i + 1}店", city, category)
                )

        # 用户：每城市 30 个，50/50 分实验组
        users = []
        user_idx = 0
        for city in CITIES:
            for i in range(30):
                user_idx += 1
                group = "treatment" if i % 2 == 0 else "control"
                users.append((f"u{user_idx:04d}", city, group))

        # 订单：每用户固定 10 单，treatment 客单价 ×1.08。
        # 固定订单数是为了让实验效应清晰——否则订单数随机波动会稀释 8% 的
        # 客单价提升，演示 A/B 时人均 GMV 差异会被噪声淹没（这本身就是实验设计要避免的坑）。
        city_shops: dict[str, list[tuple[str, str]]] = {}
        for sid, _, scity, scat in shops:
            city_shops.setdefault(scity, []).append((sid, scat))

        dates = ["2026-09-%02d" % d for d in range(8, 15)]
        orders = []
        for uid, ucity, group in users:
            for _ in range(10):
                sid, category = rng.choice(city_shops[ucity])
                base = _BASE_PRICE[category] * rng.uniform(0.7, 1.3)
                gmv = base * (_TREATMENT_LIFT if group == "treatment" else 1.0)
                orders.append(
                    (uid, sid, ucity, category, rng.choice(dates), round(gmv, 2))
                )

        conn.executemany(
            "INSERT INTO shops (shop_id, shop_name, city, category) VALUES (?, ?, ?, ?)",
            shops,
        )
        conn.executemany(
            "INSERT INTO users (user_id, city, experiment_group) VALUES (?, ?, ?)",
            users,
        )
        conn.executemany(
            "INSERT INTO user_orders (user_id, shop_id, city, category, order_date, gmv) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            orders,
        )
        conn.commit()
        return {"users": len(users), "shops": len(shops), "orders": len(orders)}
    finally:
        conn.close()
```


### `backend/database/seed_ecommerce.py`

- 行数：95 ｜ 大小：3603 bytes ｜ 语言：python

```python
from __future__ import annotations

import csv
import sqlite3
from pathlib import Path

from backend.database.connection import get_connection
from backend.database.upload import infer_column_types

"""把电商 5 张 CSV（products/orders/traffic/ads/reviews）建表灌入 SQLite。

原电商经营诊断 Agent（ecommerce_ops.py）直接读 CSV 在内存里做规则计算，是一条
独立数据通路。这里把同样的数据也灌进 SQLite，让 SQL Agent（v2 LLM）能跨表查
电商数据——「电商诊断复用 SQL 查询能力」即体现在数据源统一，两个 Agent 各取所需：
EcommerceOpsAgent 继续内存规则计算（可解释），SQL Agent 用 SQL 查同一批数据。

**表名带 ec_ 前缀**：这套数据是数码商品电商，和本地生活平台的商品/订单是两条
业务线。同名不同义的表是指标口径混乱最常见的来源——LLM 看到 `orders` 时无法判断
该查哪张表，人写 SQL 时同样会踩。因此电商演示表统一改名 ec_products /
ec_orders / ec_traffic / ec_ads / ec_reviews，把干净的 products / orders
留给本地生活平台的统一业务底座。改名由 migrate.py 完成，数据不丢。
"""

ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT_DIR / "data" / "raw"

# CSV 文件名 → 库内表名
ECOMMERCE_TABLES: dict[str, str] = {
    "products": "ec_products",
    "orders": "ec_orders",
    "traffic": "ec_traffic",
    "ads": "ec_ads",
    "reviews": "ec_reviews",
}


def _coerce(value: str, sql_type: str):
    if value == "" or value is None:
        return None
    if sql_type == "INTEGER":
        try:
            return int(value)
        except ValueError:
            return value
    if sql_type == "REAL":
        try:
            return float(value)
        except ValueError:
            return value
    return value


def ensure_ecommerce_data() -> dict[str, int]:
    """幂等灌入电商表。返回 {表名: 行数}。"""
    conn = get_connection()
    try:
        counts: dict[str, int] = {}
        for csv_name, table_name in ECOMMERCE_TABLES.items():
            path = DATA_DIR / f"{csv_name}.csv"
            if not path.exists():
                continue
            with path.open("r", encoding="utf-8-sig", newline="") as f:
                rows = list(csv.DictReader(f))
            if not rows:
                continue

            # 幂等：表已有数据则跳过（与 daily_metrics 一致）
            try:
                existing = conn.execute(f'SELECT COUNT(*) FROM "{table_name}"').fetchone()[0]
            except sqlite3.OperationalError:
                existing = 0
            if existing > 0:
                counts[table_name] = existing
                continue

            columns = infer_column_types(rows)
            col_defs = ", ".join(f'"{c["name"]}" {c["type"]}' for c in columns)
            conn.execute(f'CREATE TABLE IF NOT EXISTS "{table_name}" ({col_defs})')

            col_names = [c["name"] for c in columns]
            placeholders = ", ".join("?" * len(col_names))
            insert_sql = (
                f'INSERT OR REPLACE INTO "{table_name}" ({", ".join(f"""\"{n}\"""" for n in col_names)}) '
                f"VALUES ({placeholders})"
            )
            typed = [
                tuple(_coerce(r.get(c, ""), t) for c, t in [(c["name"], c["type"]) for c in columns])
                for r in rows
            ]
            conn.executemany(insert_sql, typed)
            counts[table_name] = len(rows)
        conn.commit()
        return counts
    finally:
        conn.close()
```


## 6. 依赖与入口


### `requirements.txt`

- 行数：5 ｜ 大小：82 bytes ｜ 语言：text

```text
fastapi>=0.110
uvicorn[standard]>=0.27
anthropic>=1.5
mcp>=2.0
python-dotenv>=1.0
```


### `main.py`

- 行数：13 ｜ 大小：249 bytes ｜ 语言：python

```python
"""DataInsight Studio 入口。

等价于：uvicorn backend.api.main:app --port 8020
"""
import uvicorn


def main() -> None:
    uvicorn.run("backend.api.main:app", host="127.0.0.1", port=8020, reload=True)


if __name__ == "__main__":
    main()
```


### `.env.example`

- 行数：12 ｜ 大小：628 bytes ｜ 语言：text

```text
# 第二版 LLM SQL Agent 需要的配置
# 必填：Anthropic API key（不填则 /api/sql-agent/llm 不可用，v1 手写 SQL 仍可运行）
# 官方 key 形如 sk-ant-api03-...；若用第三方兼容中转，填中转给你的 key，并设 ANTHROPIC_BASE_URL
ANTHROPIC_API_KEY=

# 可选：第三方 Anthropic 兼容中转地址（直连官方则留空）
# 例：ANTHROPIC_BASE_URL=https://aicoding.wenge.com
ANTHROPIC_BASE_URL=

# 可选：覆盖默认模型（默认 claude-opus-5；评测想省钱可设 claude-haiku-4-5）
# 注意：中转可能不支持所有模型名，按中转文档填
# LLM_MODEL=claude-opus-5
```


### `config/model_pricing.json`

- 行数：29 ｜ 大小：737 bytes ｜ 语言：json

```json
{
  "currency": "USD",
  "unit": "per_1m_tokens",
  "effective_date": "2026-12-01",
  "note": "演示价格配置：仅用于验证成本计算与展示链路，不代表任何供应商的实际报价。生产使用前请替换为采购合同价格，并保留 source 与 effective_date。",
  "models": {
    "claude-opus-5": {
      "input": 1.0,
      "output": 5.0,
      "cache_read": 0.1,
      "source": "demo-config",
      "demo": true
    },
    "deepreasoning-gl-5.2": {
      "input": 1.0,
      "output": 5.0,
      "cache_read": 0.1,
      "source": "demo-config",
      "demo": true
    }
  },
  "default": {
    "input": 1.0,
    "output": 5.0,
    "cache_read": 0.1,
    "source": "demo-default",
    "demo": true
  }
}
```


## 7. 可选：V2 设计与评测文档


### `docs/technical/agent_reliability.md`

- 行数：133 ｜ 大小：5421 bytes ｜ 语言：markdown

````markdown
# Agent 可靠性与可信度

> 代码：`backend/validators/`、`backend/agents/pipeline.py`、`backend/agents/llm_sql_agent.py`
> 测试：`tests/test_agent_reliability.py`

## 1. 要解决的问题

用户问「为什么本月 GMV 下降」，Agent 可能：

1. 理解错 GMV 口径（用电商 `revenue` 字段冒充 GMV）；
2. 生成错误 SQL；
3. 查询成功，但结果本身异常（负 GMV、比率 > 100%、漏斗倒挂）；
4. 结论没有数据证据，数字是模型编的；
5. 结论与证据方向相反（数据是 +3%，回答写「下降」）。

只读执行器只能解决第 2 类问题中的一部分。V2 把可靠性拆成三层，
每层都产出**结构化 issue**，既能阻断，也能回喂模型修正、写入 Trace。

## 2. 三层校验

### 第一层：语法与结构（`sql_validator.py`）

| 检查 | 行为 |
|---|---|
| 只允许 `SELECT` / `WITH` | error，拒绝执行 |
| 写操作 / DDL（INSERT/UPDATE/DELETE/DROP/ALTER/CREATE/PRAGMA…） | error |
| 多语句（`SELECT 1; DROP …`） | error |
| 未授权表 | error，表清单来自 `sqlite_master`，上传表自动授权 |
| 内部表 `_meta_tables` | error |
| 字符串字面量 / 注释 | 先掩码再分析，避免把 `'DELETE'` 误判成写操作 |

### 第二层：查询范围

| 检查 | 行为 |
|---|---|
| `SELECT *` | warning |
| 大表缺少时间过滤或 LIMIT | warning |
| 明细查询无聚合且无 LIMIT | warning |
| 行数上限 / 超时 | 仍由 `run_query` 强制（200 行 / 5s） |

warning 不阻断，但会进入 `reliability` 与 `Trace`。

### 第三层：业务语义

`backend/validators/metric_bindings.py` 把指标中心的定义映射成 SQL 字段规则：

```text
GMV   → 必须出现 gmv 或 total_amount
CTR   → 必须同时出现 clicks 与 impressions
订单量 → 必须出现 orders 或 order_id
```

用户问 GMV 而 SQL 只查 `revenue` 时，执行前就会被拦下，失败原因原样回喂
给模型要求修正。规则允许多种等价写法，也允许派生指标（如 GMV 用
`orders.total_amount`）。

## 3. 结果质量校验（`result_validator.py`）

SQL 执行成功不代表结论成立。校验项：

- 空结果 / NULL 占比过高；
- 非负指标出现负值（GMV、订单、曝光、点击、用户数）；
- 比率越界（< 0 或 > 1；百分数字段允许 0–100）；
- 漏斗下一层人数不能多于上一层；
- 贡献度守恒：各维度贡献之和 = 总变化；
- 分群占比加总 = 1；
- 实验 p 值在 [0,1]；
- 结果被行数上限截断时提示需改用聚合。

API 层把校验结果附加到每个分析的 `reliability.result_validation`，
不通过时 `overall` 变为 `needs_review`。

## 4. 结论证据校验（`evidence_validator.py`）

```text
Evidence（一次真实查询：SQL、结果摘要、观测值、基线值）
    ▲ evidence_ids
Claim（一条结论：文本、指标、观测/基线、计算式）
```

校验规则：

1. claim 必须绑定至少一个证据；
2. 引用的证据必须真实存在；
3. 结论声称的变化百分比必须能用 `(observed - baseline) / baseline` 复现；
4. 方向必须一致：「下降」不能配正增长；
5. 证据里的观测值必须与 claim 引用值一致；
6. 没有数值的 claim，至少要求存在证据；有数值时数字必须能在证据结果中找到。

**没有通过的 claim 不会被删除或改写**，而是 `verified=false` 并给出原因。
报告 Markdown 会追加「证据校验」章节，逐条列出 ✅ / ⚠️ 与证据编号。

当前内置报告 10/10 条结论通过证据校验，测试锁定 `unverified == 0`。

## 5. 执行状态机（`pipeline.py`）

节点：

```text
intent → schema_retrieval → plan → llm_call → sql_generation
      → sql_validation → sql_execution → error_repair
      → result_validation → conclusion → evidence_validation
```

每个节点记录：状态、输入/输出摘要（≤180 字）、耗时、失败原因、重试次数。
摘要而不是原始数据，避免 Trace 变成第二个数据仓库。

## 6. 接入点

| 入口 | 行为 |
|---|---|
| `run_query` | 第一层校验作为执行器底座，任何调用方都无法绕过 |
| v1 规则 Agent | SQL 模板校验 + 结果 + 回答证据校验 + Trace |
| v2 LLM Agent | 每次 tool call 先校验；不通过不执行，把原因回喂模型；结果/证据校验同 v1 |
| 经营分析 API | `_run_tracked` 对 funnel / anomaly / experiment 等做业务约束校验 |
| 智能报告 | 每条结论绑定证据并复核，结果写入 `meta.evidence_validation` |

## 7. 验收与边界

已覆盖测试：

- 写操作、DDL、多语句、未授权表、PRAGMA 全部拒绝；
- 字符串 / 注释不误杀，递归 CTE 可用；
- 「问 GMV 查 revenue」被识别为口径错误；
- 空结果、负 GMV、比率越界、漏斗倒挂、贡献不守恒被识别；
- 无证据 / 引用不存在证据 / 百分比不符的结论均为未验证；
- 60 条合法期望 SQL 在可靠性层全部通过，误报 0。

边界：

- 业务语义校验是**规则绑定**，不是 SQL AST 级语义分析；同义但未登记的写法可能被误判为不匹配。
- 证据校验检查「结论与查询结果一致」，不证明结论在业务上正确。
- LLM 自由文本结论采用启发式抽取，未按结构化格式提交的结论可能漏检。
````


### `docs/technical/agent_trace.md`

- 行数：108 ｜ 大小：4108 bytes ｜ 语言：markdown

````markdown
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
`verification_status`（verified / unverified / unreferenced）、关联 step。

> 证据 ID 如 `EV-001` 只在单次任务内唯一，跨任务用
> `trace_id + evidence_id` 定位。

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
- 证据表保存结果摘要与数值，不复制原始行；
- Trace 写入失败不影响分析结果（观测能力不能反向阻断业务）。

## 8. 验收

测试覆盖：

- 成功 trace 的 steps / evidence 落库与读取；
- 失败节点保留 error_message；
- 任务详情能通过 `trace_id` 找到整条链路；
- v1 查询包含 intent / sql_validation / sql_execution / conclusion；
- 业务参数错误会产生 failed trace；
- 报告 trace 包含 `evidence_validation` 节点，证据状态与 claim 一致。

边界：

- 随机抽取 20 次任务还原链路是人工验收口径，仓库内以自动化测试覆盖同类断言；
- 跨进程 / 分布式链路未实现（单机 SQLite 场景）。
````


### `docs/technical/cost_optimization.md`

- 行数：138 ｜ 大小：5248 bytes ｜ 语言：markdown

````markdown
# Token 成本优化

> 代码：`backend/optimization/`、`config/model_pricing.json`
> 实验：`python -m evaluation.experiment_runner --suite optimization`
> 结果：`evals/results/optimization.json`
> 测试：`tests/test_optimization.py`

## 1. 成本可追溯

每次模型调用写入 `model_calls`：

```text
trace_id / task_id / model / input_tokens / output_tokens
cache_read_tokens / latency_ms / estimated_cost
currency / price_source / is_demo_price / created_at
```

价格来自 `config/model_pricing.json`，而不是代码常量：

```json
{
  "currency": "USD",
  "unit": "per_1m_tokens",
  "effective_date": "2026-12-01",
  "note": "演示价格配置，不代表供应商实际报价",
  "models": { "claude-opus-5": { "input": 1.0, "output": 5.0, ... } },
  "default": { ... }
}
```

原则：

- 每条价格带 `source`、`effective_date`、`demo` 标记；
- 找不到价格时 `estimated_cost = null`，报告单列 `unknown_price_calls`，
  不用 0 或默认价掩盖未知成本；
- 成本在调用时计算并冻结，改价不追溯历史；
- 汇总口径：按 `trace_id` 去重计算「平均每次分析」，缓存命中 token 单独展示。

## 2. 四项优化

### 优化一：Prompt 压缩（`prompt_compressor.py`）

- 用指标中心匹配问题涉及的指标，得到数据源表；
- 对 schema 按「表名 / 字段 / 显示名是否出现在问题中」打分，只保留相关表；
- 未选中的表保留一行表名清单，不让模型误以为不存在；
- 术语与指标口径本来就只注入命中条目；
- 超预算时先丢低分表，再截断并说明。

返回可解释元信息：保留/丢弃了哪些表、压缩前后字符数、估算 token。

### 优化二：上下文裁剪（`context_manager.py`）

- 工具结果最多回喂 20 行 / 4000 字符，超出明确说明「原始 N 行，只回传前 M 行」；
- 多轮工具调用只保留最近 3 轮，首轮用户问题始终保留；
- 裁剪只影响喂给模型的内容，落库结果与 Trace 完整保留。

### 优化三：两级缓存（`cache_manager.py`）

- **Schema Cache**：问题 → RAG 上下文，TTL 600s + 数据版本校验；
- **Query Cache**：SQL + 参数 + 数据版本 → 结果，TTL 300s；
- 数据版本 = 表结构 SQL + 行数 + 时间列最大值 的指纹；
  append / delete / 结构变化 / 时间列更新都会失效；
- 原地 UPDATE 且无时间列的场景无法由指纹发现，需要 `invalidate_all()`；
- 命中 / 未命中 / 失效分别写入 `cache_events`，**不把缓存节省混进模型 token 节省**。

### 优化四：模型调用策略（`router.py`）

```text
规则模板可覆盖 → v1，零 token
规则覆盖不了 → LLM Agent
```

`/api/sql-agent/auto` 返回路由原因；响应中 `optimization.routing` 可审计。

## 3. 对照实验（真实运行结果）

同一组 60 条 Benchmark，离线测量上下文长度与缓存命中（不调用模型）。
分阶段结果：

| 阶段 | 估算 tokens / 60 条 | 相对基线 |
|---|---:|---:|
| Baseline（完整 system + 完整工具结果） | 59,686 | — |
| V1 Prompt 压缩 | 26,465 | −55.66% |
| V2 V1 + 上下文裁剪 | 26,465 | 与 V1 相同 |
| 仅 system prompt（参考） | 57,345 → 24,124 | −57.93% |

说明：60 条 benchmark 以聚合查询为主，工具结果都 ≤20 行，**上下文裁剪在这些
用例上没有触发**（节省 0）。为验证机制本身，额外跑一条 200 行明细查询：

| 明细查询 | 结果 |
|---|---:|
| 原始 200 行 JSON | 19,653 tokens（估算） |
| 裁剪为 20 行 | 1,994 tokens（估算） |
| 节省 | 89.85% |

缓存与路由：

| 指标 | 结果 |
|---|---:|
| Schema Cache 第二轮命中 | 60 / 60（100%） |
| Query Cache 第二轮命中 | 60 / 60（100%） |
| Query Cache 第一轮未命中 | 57 / 60（3 条重复 SQL 首轮即命中） |
| 规则路由（无需模型） | 6 / 60 |
| 路由避免的上下文（估算） | 2,961 tokens |

重要口径：

- token 是「字符数 / 2」的**估算值**，不是 tokenizer 实测；
- 实验不调用模型，所以节省的是上下文长度，不是供应商账单；
- 缓存命中、压缩节省、路由避免的调用分开统计，不能相加成「模型 token 下降」；
- 规则路由统计的是 skill 命中数，不等于回答一定正确；
- 压缩可能丢掉问题未提及但实际需要的表。压缩器会列出 `dropped_tables`，
  `/api/optimization/prompt` 可人工检查。

## 4. 复现

```bash
python -m evaluation.experiment_runner --suite optimization
python -m evaluation.experiment_runner --suite all
```

API：

```text
GET  /api/cost/report?days=30
GET  /api/cost/pricing
GET  /api/cache/stats?days=7
POST /api/cache/clear
GET  /api/optimization/prompt?question=...
GET  /api/sql-agent/auto?question=...
```

## 5. 局限

- 没有真实供应商账单，无法证明「同样的分析质量下账单下降」；
  需要配置真实价格并跑 `--suite llm` 才能得到付费成本对照。
- 当前实验只测 60 条合成数据问题的 prompt 长度，不代表任意上传表的分布。
- 缓存对「内容相同但 SQL 文本不同」的查询不命中（按 SQL 文本 + 参数做键）。
````


### `docs/technical/evaluation_report_v2.md`

- 行数：138 ｜ 大小：5134 bytes ｜ 语言：markdown

````markdown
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
| Factual Accuracy | 结论 claims 是否全部通过证据校验 |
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
- 报告结论可以逐条绑定到查询证据并通过数值复核；
- Prompt 压缩在 60 条问题上把估算上下文从 59,686 降到 26,465 tokens（−55.66%）；
- 200 行明细查询的上下文裁剪估算节省 89.85%；60 条聚合查询本身未触发裁剪；
- 缓存第二轮命中可稳定复现，且与 token 节省分开统计。

不能证明：

- 不能证明真实业务提升或真实用户满意度；
- 不能证明任意问题上的 NL2SQL 正确率；
- 不能证明 LLM 在全部 60 条上的表现（未默认运行）；
- 证据校验只证明「结论与查询结果一致」，不证明业务因果。
````
