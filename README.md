# DataInsight-Agent

> 本地生活平台 SQL Agent：从手写 SQL 到 LLM Tool/Function Calling 自动生成 SQL，并延伸到经营分析（异动诊断、分层、A/B 实验）与 AI 评测工作台。理解 SQL Agent 怎么工作，以及如何度量它。

![Python](https://img.shields.io/badge/python-3.10+-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688)
![SQLite](https://img.shields.io/badge/DB-SQLite-003B57)
![Tests](https://img.shields.io/badge/tests-46%20passed-brightgreen)
![LLM](https://img.shields.io/badge/LLM-Tool%20Calling-6b4fbb)

一个从「手写 SQL」到「LLM 自动生成 SQL」的 SQL Agent 项目。本地生活平台场景（日期/城市/品类/曝光/点击/订单/GMV），
把「数据 → SQLite → SQL → 取回结果 → 组成回答」这条链路真正跑通，并延伸到「把数据查出来」之外的
「把数据分析清楚」：异动诊断与贡献度拆解、用户/商家分层、A/B 实验分析，以及可度量它的 AI 评测工作台。

## 特性

- **两版对比** —— v1 手写 SQL（不接 AI）与 v2 LLM 自动生成 SQL，共享同一条执行链路，可切换对比
- **Tool / Function Calling** —— LLM 经 `run_sql` 工具调 SQLite，完整 agent 循环，trace 透明可见
- **RAG** —— 生成 SQL 前检索「表结构 + 业务术语」注入 prompt，提升准确率
- **MCP server** —— 把 SQL 能力暴露成标准 MCP 工具，任意 MCP 客户端可调用
- **评测集** —— 结果集比对（execution accuracy）：每条 case 配「期望 SQL」，运行时比对结果集，v1 免 key 可跑，`--llm` 跑 LLM 正确率
- **安全与资源基线** —— SQL 执行层只放行只读 SELECT，DDL/DML 一律拒绝；查询超时自动中断、结果行数上限截断并回喂 LLM（均有测试覆盖）
- **统一返回格式** —— v1/v2 共享同一套 `AgentResponse` 结构（question/sql/rows/truncated/steps/usage/error），API、前端、评测面向同一契约
- **通用数据上传** —— 上传任意 CSV 自动建表+列类型推断，LLM 经动态 schema 分析任意数据（多表共存、可跨表 JOIN）
- **经营异动诊断** —— 对比两个周期的指标变化，拆解到城市×品类维度的贡献额与贡献占比，输出可验证证据（贡献度之和恒等于总变化）
- **用户/商家分层 + A/B 实验** —— GMV 分档、帕累托集中度、实验组 vs 对照组显著性检验（z 检验）
- **AI 评测工作台** —— 评测运行落库，按版本对比正确率 / 延迟 / token / 成本
- **分析历史追踪** —— 每次查询/诊断落库，可回看、可复盘
- **全栈** —— FastAPI 后端 + 原生前端，浏览器里看完整链路

## 两个版本，共享同一条执行链路

```
用户问题
   ↓
「SQL 从哪来」← 唯一可替换点
   v1: SqlAgent 规则匹配 → skills 查询模板（手写 SQL）
   v2: LlmSqlAgent → LLM 生成 SQL，经 run_sql 工具调用
   ↓ SQL
tools.sql_executor  （在 SQLite 上执行只读 SELECT，唯一执行入口）
   ↓ rows
组回答（v1 规则格式化 / v2 LLM 基于结果生成）
```

`tools/sql_executor.py` 是 SQL Agent 真正执行 SQL 的唯一入口，只允许只读 SELECT——
第一版手写 SQL 用它，第二版 LLM 生成的 SQL 也走同一个函数。换上 LLM 即升级，执行与组回答逻辑不动。

## 场景与数据

本地生活平台每日指标：`日期 / 城市 / 品类 / 曝光 / 点击 / 订单 / GMV`。

原始数据：[data/raw/life_platform_daily.csv](data/raw/life_platform_daily.csv)（7 天 × 4 城市 × 4 品类 = 112 行）。
启动时自动建表并灌入 SQLite（`data/processed/life_platform.db`），表 `daily_metrics`。

除此之外，SQLite 里还有两类内置表，都进动态 schema、都能被 SQL Agent 查到：

- **业务明细**（[seed_business.py](backend/database/seed_business.py) 合成演示数据）：`users` / `shops` / `user_orders`，支撑用户/商家分层与 A/B 实验
- **电商数据**（[seed_ecommerce.py](backend/database/seed_ecommerce.py)）：`products` / `orders` / `traffic` / `ads` / `reviews`，与电商诊断 Agent 同源——电商诊断在内存做规则计算，SQL Agent 用 SQL 查同一批数据，两条通路共享同一数据源

示例问题「最近天津哪个品类的 GMV 最高？」的手写 SQL：

```sql
SELECT category, SUM(gmv) AS total_gmv
FROM daily_metrics
WHERE city = ?
GROUP BY category
ORDER BY total_gmv DESC;
```

## RAG（检索增强生成）

[rag/knowledge.py](rag/knowledge.py) 维护「表结构 + 业务术语」知识库。LLM 生成 SQL 前，
按用户问题关键词检索相关术语（GMV、品类、城市、最高…）连同表结构注入 system prompt，
提升生成准确率。单表场景下检索简单，但完整演示了 RAG 核心：知识库 → 检索相关片段 → 拼进提示词。
换复杂 schema 时把这里换成向量检索/SQL 示例库即可，agent 侧代码不变。

## 通用数据上传（分析任意 CSV）

[backend/database/upload.py](backend/database/upload.py) 支持上传任意 CSV：自动做**列类型推断**（int/float/日期）、
动态建表、灌数，并把元信息登记进 `_meta_tables`。上传的表与内置 `daily_metrics` 共存，LLM 经动态 schema
（[rag/knowledge.py](rag/knowledge.py) 的 `build_dynamic_schema_context`）即可跨表 JOIN 分析。

上传数据只走 v2 LLM（v1 手写规则是写死针对本地生活平台的）；`execute_query`、agent 循环、只读安全基线**零改动**——
通用化只发生在"让 LLM 看到动态多表 schema"这一层。前端顶部有数据管理区，选 CSV 上传即可。

```
POST   /api/data/upload              # 上传 CSV，自动建表
GET    /api/data/tables              # 列出内置 + 上传表
GET    /api/data/schema?table=...    # 单表结构
DELETE /api/data/tables/{name}       # 删除上传表
POST   /api/data/scrape              # 爬取采集（待开发占位）
```

## MCP server

[backend/mcp/server.py](backend/mcp/server.py) 把 SQL 查询能力暴露成标准 MCP 工具：
`run_sql`（执行只读 SELECT）、`get_schema`（返回表结构）。默认 stdio 传输。
任何 MCP 客户端可连接，让 LLM 经标准 MCP 协议调用这些工具，而非各自硬编码 tool schema。

```bash
python -m backend.mcp.server   # 启动 MCP server（stdio）
```

## 经营分析（把数据查出来 → 分析清楚）

[backend/agents/business_ops.py](backend/agents/business_ops.py) 在 SQL Agent「查数」之上，提供规则化、
可解释的分析能力，与 SqlAgent 共享底层 `run_query` 与只读安全基线：

- **异动诊断 + 贡献度** —— 对比「最近 N 天 vs 之前 N 天」的指标变化，把总变化拆解到城市、品类、
  城市×品类三个维度，输出贡献额与贡献占比。硬约束：**各维度贡献额之和恒等于总变化**（有测试锁定）。
- **用户/商家分层** —— 用户按 GMV 分三档（高/中/低价值），商家做帕累托集中度分析。
- **A/B 实验分析** —— 实验组 vs 对照组人均 GMV 差异 + 显著性检验（z 检验，零依赖手写）。

分析能力用**规则（Python）实现而非 LLM 黑盒**，因为「GMV 跌了 → 上海×美业贡献 40%」这类结论
必须有可验证的数字证据。分层/AB 依赖的明细数据由 [seed_business.py](backend/database/seed_business.py)
确定性生成（合成演示数据：120 用户、24 商家、含实验分组）。

## 评测工作台 + 分析历史

- **评测工作台**（[evaluation/report.py](backend/evaluation/report.py)）：评测运行落库（`eval_runs` + 逐 case 明细），
  按 mode/model 聚合对比正确率 / 延迟 / token / 估算成本。v1 免 key 可随时跑。
- **分析历史**（[backend/analysis/history.py](backend/analysis/history.py)）：每次 SQL 查询 / 诊断 / 分层落库，
  可回看、可复盘、可清空。

前端 `/business` 页把这些能力集中展示（异动诊断、分层、A/B、评测工作台、历史）。

## 评测

[evaluation/](evaluation/) 放「问题 → 期望 SQL」评测集（16 条），衡量两种模式正确率。
v1 不需 key；`--llm` 跑 LLM 模式（产生真实 API 费用）。

```bash
python -m evaluation.run_eval          # 只评 v1
python -m evaluation.run_eval --llm    # 含 LLM 评测
```

判分规则（[evaluation/scoring.py](evaluation/scoring.py)）：

- **结果集比对（主指标）**——每条 case 配一条人工校对的「期望 SQL」，运行时执行它得到期望结果集，
  要求 agent 实际查到的 rows 包含期望结果（列名/列序/行序无关、数值按两位小数归一）。
  这是 NL2SQL 评测的标准做法（execution accuracy，同 Spider），SQL 形态可变也能判对——
  「最近一天 ORDER BY」与「全周期 GROUP BY」只要结果对就都算对。
- **回答实体校验（辅指标）**——期望结果中的文本实体（品类名/城市名）必须出现在最终回答里，
  防止「查对了但答错了」。期望值不再硬编码，种子数据换了评测依然成立。

## 目录结构

```
data/
├── raw/                  # 原始 CSV（电商 5 张 + 本地生活 1 张）
└── processed/            # 运行时生成的 SQLite
backend/
├── api/main.py           # FastAPI 应用
├── agents/               # ecommerce_ops.py · sql_agent.py(v1) · llm_sql_agent.py(v2) · business_ops.py(经营分析) · base.py(统一返回格式)
├── tools/sql_executor.py # 在 SQLite 上执行只读 SQL 的唯一入口（含超时 + 行数上限）
├── skills/               # skill 注册表：具名查询能力自带触发模式，v1 据此派发
├── database/             # connection · schema.sql · seed · seed_business(明细数据) · upload(通用CSV上传)
├── analysis/history.py   # 分析任务历史落库
├── evaluation/report.py  # 评测工作台（运行落库 + 版本对比 + 成本）
├── mcp/server.py         # MCP server
└── services/data_loader.py
frontend/                 # sql_agent.html(v1/v2 切换) · business.html(经营分析) · ecommerce.html
rag/knowledge.py          # 表结构 + 业务术语检索
evaluation/               # cases.py · scoring.py(结果集比对) · run_eval.py
docs/                     # PRD.md(需求+复盘) · interview.md(面试讲解)
notebooks/
tests/
main.py                   # 入口（uvicorn backend.api.main:app）
requirements.txt
```

## 配置（第二版 LLM）

复制 [.env.example](.env.example) 为 `.env`，填：

```
ANTHROPIC_API_KEY=你的key
ANTHROPIC_BASE_URL=中转地址   # 直连官方可留空
LLM_MODEL=模型名              # 可选，默认 claude-opus-5
```

不配 key 时，v1 手写 SQL 与所有电商功能照常可用，`/api/sql-agent/llm` 会返回明确的缺 key 提示。

## 启动

```bash
pip install -r requirements.txt
python main.py
```

打开：

- http://127.0.0.1:8020 —— SQL Agent demo（可在页面上切换 v1 手写 / v2 LLM，透明展示 问题→SQL→执行→回答）
- http://127.0.0.1:8020/business —— 经营分析（异动诊断 · 分层 · A/B 实验 · 评测工作台 · 历史）
- http://127.0.0.1:8020/ecommerce —— 电商经营诊断 Agent（原有功能，迁入新结构）

## API

```
GET /api/health
GET /api/sql-agent/query?question=...   # v1 手写 SQL
GET /api/sql-agent/llm?question=...     # v2 LLM（需 key）
GET /api/sql-agent/schema
GET /api/dashboard                       # 电商运营诊断
GET /api/report                           # 电商周报文本
# 经营分析
GET /api/business/anomaly?metric=gmv     # 异动诊断 + 贡献度
GET /api/business/segments/users         # 用户分层
GET /api/business/segments/shops         # 商家分层（帕累托）
GET /api/business/experiment             # A/B 实验分析
# 评测工作台 + 历史
GET  /api/eval/runs                       # 评测运行对比
GET  /api/eval/runs/{id}                  # 单次 run 明细
POST /api/eval/run?mode=v1                # 触发评测落库（v1 免 key）
GET  /api/analysis/history                # 分析历史
DELETE /api/analysis/history              # 清空历史
# 数据管理
POST /api/data/upload                     # 上传 CSV，自动建表
GET  /api/data/tables                     # 内置 + 上传表列表
GET  /api/data/schema?table=...           # 单表结构
DELETE /api/data/tables/{name}            # 删除上传表
POST /api/data/scrape                     # 爬取采集（待开发）
```

## 测试

```bash
pytest -q
```
