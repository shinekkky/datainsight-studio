# DataInsight Studio

> **面向业务团队的智能数据分析与决策工作台。**
> 自然语言取数 · 指标口径知识库 · 异动/漏斗/留存/分层 · A/B 实验评估 · 智能报告 · 效果评测

![Python](https://img.shields.io/badge/python-3.10+-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688)
![SQLite](https://img.shields.io/badge/DB-SQLite-003B57)
![Tests](https://img.shields.io/badge/tests-59%20passed-brightgreen)
![Product](https://img.shields.io/badge/product-8%20pages%20%2F%204%20modules-0f8b8d)
![Eval](https://img.shields.io/badge/eval-NL2SQL%2016%2F16%20%C2%B7%20consistency%2010%2F10-6b4fbb)

---

## 这不是一个只会在终端里跑 SQL 的 Demo

DataInsight Studio 从一个 SQL Agent 项目出发，升级成一套**完整的产品方案**：
它回答"谁、在什么场景、为什么需要、怎么验证效果"，并把取数、分析、实验、报告串成一条闭环。

**一句话**：让不会写 SQL 的业务人员，用自然语言把数据查出来、分析清楚、验证结论，并生成可复核的报告。

> 数据为合成演示数据；所有评测结果均为项目评测，**不代表真实企业业务提升**。

---

## 1. 产品定位

### 目标用户

| 用户 | 典型场景 | 他们要的 |
|---|---|---|
| 业务运营 | 看城市/品类表现、找下滑原因、复盘活动 | 不排队、能自己查、结论能落地 |
| 产品经理 | 评估改版、做 A/B、写复盘 | 实验结论可信、能解释给团队 |
| 数据分析师 | 被重复取数打断、维护口径 | 把重复工作产品化 |
| 中小经营者 | 没有专职数据团队 | 一个入口完成看数—分析—报告 |

### 用户痛点与产品方案

| 用户痛点 | 传统解决方式 | 产品解决方案 | 对应模块 |
|---|---|---|---|
| 不会写 SQL | 找分析师取数，排队 1-3 天 | 自然语言查询，返回结果 + SQL | 智能数据问答 |
| 不理解指标口径 | 查文档、问同事 | 指标知识库：定义/公式/来源/负责人/坑位 | 指标中心 + RAG |
| 分析流程繁琐 | 导出 Excel 手工透视 | 异动、漏斗、留存、分层、多维标准化 | 业务分析工作台 |
| 不会做 A/B | 手工算均值，不敢下结论 | 显著性 + CI + SRM + 护栏 + 决策建议 | 实验评估 |
| 报告制作耗时 | 手动整理图表与结论 | 一键生成结构化报告，可导出 | 智能报告 |
| 不知道 AI 靠不靠谱 | 凭感觉试用 | 离线评测 + 埋点 + 反馈 + 质量看板 | 评测与质量 |

---

## 2. 四个核心模块

### 模块一：智能数据问答

- 自然语言 → SQL：v1 规则模板（免 key）+ v2 LLM Tool Calling（需 key）。
- 生成 SQL 前检索**表结构 + 指标口径 + 业务术语**，减少"查对数据、答错口径"。
- 回答基于真实查询结果，展示 SQL、执行过程、结果行，可反馈、可加入报告草稿。
- 安全基线：只读 SELECT；DDL/DML 拒绝；5s 超时；200 行截断。

### 模块二：业务分析工作台

- **经营总览**：GMV / 订单 / 转化率 / 客单价，环比 + 趋势。
- **异动诊断**：把总变化拆解到城市、品类、城市×品类，贡献额之和恒等于总变化。
- **转化漏斗**：曝光 → 点击 → 下单，定位最大损耗环节。
- **留存复购**：Cohort 留存热力图、复购率、活跃天数分布。
- **用户/商家分层**：GMV 三档、帕累托集中度。
- **多维对比**：指标 × 城市/品类。
- **指标中心**：统一口径的单一事实源。

### 模块三：实验评估

- 实验元信息：假设、主指标、护栏、分流设计、周期、负责人。
- 主指标：对照组 vs 实验组，绝对/相对提升。
- 统计：双侧 z 检验、p 值、95% 置信区间、MDE。
- 有效性：SRM 分流检查、样本量、护栏指标。
- 决策：**建议全量 / 灰度观察 / 继续观测 / 建议停止 / 结论不可用**。

### 模块四：智能报告

- 三类模板：经营周报、实验复盘、专题分析。
- 结构：结论、KPI、异动归因、漏斗、留存、分层、实验、行动建议、数据说明。
- 每条建议绑定已计算的证据；报告由规则化分析组装，不让 LLM 自由写小作文。
- 预览、复制 Markdown、导出 `.md`、打印 PDF、历史回溯。

---

## 3. 产品截图

| 工作台首页 | 智能问答 |
|---|---|
| ![工作台首页](docs/images/home.png) | ![智能问答](docs/images/ask.png) |

| 指标分析 · 异动诊断 | A/B 实验 |
|---|---|
| ![异动诊断](docs/images/analysis-anomaly.png) | ![A/B 实验](docs/images/experiment.png) |

| 智能报告 | 评测与质量 |
|---|---|
| ![智能报告](docs/images/report.png) | ![评测与质量](docs/images/quality.png) |

> 截图由可运行的 `/product/` 原型生成；支持深色模式。另附 5 张可直接导入 Figma 的 SVG 画板（`prototype/figma-frames/`）与设计令牌；更多页面见 [docs/PROTOTYPE.md](docs/PROTOTYPE.md)。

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

| 文档 | 内容 |
|---|---|
| [docs/PRD.md](docs/PRD.md) | 产品背景、用户、痛点、四模块、业务流程、异常流程、优先级、验收标准、复盘 |
| [docs/PROTOTYPE.md](docs/PROTOTYPE.md) | 原型说明、8 个页面规格、交互状态、设计系统、Figma 交接清单 |
| [docs/PRODUCT_EVALUATION.md](docs/PRODUCT_EVALUATION.md) | 评估框架、指标定义、离线评测、一致性评测、可用性测试脚本、防过度声明 |
| [docs/METRICS.md](docs/METRICS.md) | 指标口径知识库：定义、公式、来源、负责人、口径坑位 |
| [docs/interview.md](docs/interview.md) | 面试技术讲解：架构、关键决策、高频问答 |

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

---

## 7. 架构

```text
产品前端 /product/（8 个页面，零依赖 SVG/HTML 图表）
   │  fetch /api/*
   ▼
FastAPI（backend/api/main.py）
   ├── 智能问答
   │     ├── v1 SqlAgent（skill 注册表 → 参数化 SQL）
   │     └── v2 LlmSqlAgent（Tool Calling，手工 agent loop，trace 可观察）
   │           └── RAG：表结构 + 业务术语 + 指标口径
   ├── 经营分析 BusinessOpsAgent（规则计算，可解释）
   │     ├── overview / anomaly / funnel / retention / dimension
   │     ├── segments（用户/商家）
   │     └── experiment（z 检验 + CI + SRM + 护栏 + 决策）
   ├── 智能报告 reports.py（结构化章节 + Markdown + 落库）
   ├── 指标中心 metrics_catalog.py（单一事实源）
   ├── 产品埋点 telemetry.py（事件 + 反馈 + 指标聚合）
   ├── 评测工作台 eval_runs（NL2SQL / 分析一致性 / 版本对比）
   └── 数据管理 upload.py（CSV 自动建表 + 类型推断）
   ▼
SQLite（data/processed/life_platform.db）
   ├── daily_metrics（112 行，日期×城市×品类）
   ├── users / shops / user_orders（合成明细）
   └── 上传表（u_*）
```

### 关键设计决策

- **"SQL 从哪来"是唯一可替换点**：v1 规则与 v2 LLM 共享同一条执行链路。
- **SQL 执行唯一入口**：`backend/tools/sql_executor.py`，只读 + 超时 + 行数上限。
- **分析用规则而非 LLM 黑盒**：结论必须能追到具体计算。
- **贡献度守恒**：城市/品类/交叉维度贡献额之和 = 总变化，有测试锁定。
- **实验先验证有效性**：SRM → 显著性 → 护栏 → 决策，而不是只看提升。
- **报告不让 LLM 自由写**：结构化章节 + 每条建议有证据。
- **口径单一事实源**：指标中心同时服务页面、RAG、报告、评测。
- **测试与开发库隔离**：pytest 使用 `DI_DB_PATH` 临时库，不污染评测工作台。

---

## 8. API

```text
# 智能问答
GET  /api/sql-agent/query?question=...     # v1 手写 SQL
GET  /api/sql-agent/llm?question=...       # v2 LLM（需 key）
GET  /api/sql-agent/schema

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
│   ├── reports.py             # 智能报告
│   ├── telemetry.py           # 产品埋点与反馈
│   └── history.py             # 分析历史
├── tools/sql_executor.py      # 只读 SQL 唯一执行入口
├── skills/                    # v1 skill 注册表
├── database/                  # connection / schema / seed / upload
├── evaluation/report.py       # 评测工作台
└── mcp/server.py              # MCP server
frontend/
├── product/                   # ★ 产品工作台（8 页，可独立打开）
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
├── PRD.md
├── PROTOTYPE.md
├── PRODUCT_EVALUATION.md
├── METRICS.md
└── interview.md
tests/                         # 59 个测试
main.py                        # uvicorn 入口（端口 8020）
```

---

## 10. 测试

```bash
pytest -q
# 59 passed
```

覆盖：

- SQL Agent v1（意图、SQL、参数、回答）
- 执行器安全（只读、超时、行数上限）
- LLM Agent 缺 key / 错误处理
- RAG 检索与上下文
- 评测结果集比对
- 经营分析：贡献守恒、漏斗单调、分层、实验、报告
- 产品埋点、反馈、指标聚合
- 新增 API 契约
- 数据上传与动态 schema

测试使用 `DI_DB_PATH` 指向临时库，不会污染开发库与评测工作台。

---

## 11. 已知边界（主动说明）

- 数据为合成演示数据（7 天 × 4 城 × 4 品类 + 120 用户明细），不代表真实业务。
- 16 条 NL2SQL case 是项目内测试集，不是公开 benchmark。
- 分析一致性检查证明"结论自洽"，不等于"符合业务真值"。
- 可用性测试方案已完成，但**尚未招募真实用户执行**；文档中不报告虚构结果。
- 只读校验是正则白名单，生产应换 SQLite 只读连接或 AST 解析。
- 本期未做登录、权限、多租户、审计。
- 演示环境埋点样本小，指标仅用于验证链路。
- 爬取采集为 501 占位，体现需求分期。

---

## 12. 下一步

1. 执行可用性测试（5-8 名目标用户），用真实完成率/耗时/SUS 替换方案。
2. 接入真实脱敏数据，重跑口径与评测。
3. RAG 换向量检索 + SQL few-shot，扩充 100+ case。
4. 评测工作台接入 LLM 版本对比（需 key）。
5. 报告模板自定义与定时推送。
6. 权限、多租户、审计与 SQL AST 安全加固。
7. 统计方法扩展：CUPED、分层抽样、多重比较校正。
