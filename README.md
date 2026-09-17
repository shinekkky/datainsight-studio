# DataInsight-Agent

> 本地生活平台 SQL Agent：从手写 SQL 到 LLM Tool/Function Calling 自动生成 SQL，含 RAG 注入、MCP server、评测集。理解 SQL Agent 怎么工作。

![Python](https://img.shields.io/badge/python-3.10+-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688)
![SQLite](https://img.shields.io/badge/DB-SQLite-003B57)
![Tests](https://img.shields.io/badge/tests-12%20passed-brightgreen)
![LLM](https://img.shields.io/badge/LLM-Tool%20Calling-6b4fbb)

一个从「手写 SQL」到「LLM 自动生成 SQL」的 SQL Agent 项目。本地生活平台场景（日期/城市/品类/曝光/点击/订单/GMV），
把「数据 → SQLite → SQL → 取回结果 → 组成回答」这条链路真正跑通，并用两种方式实现「SQL 从哪来」：
手写规则、与 LLM Tool/Function Calling。

## 特性

- **两版对比** —— v1 手写 SQL（不接 AI）与 v2 LLM 自动生成 SQL，共享同一条执行链路，可切换对比
- **Tool / Function Calling** —— LLM 经 `run_sql` 工具调 SQLite，完整 agent 循环，trace 透明可见
- **RAG** —— 生成 SQL 前检索「表结构 + 业务术语」注入 prompt，提升准确率
- **MCP server** —— 把 SQL 能力暴露成标准 MCP 工具，任意 MCP 客户端可调用
- **评测集** —— 问题→期望结果，v1 免 key 可跑，`--llm` 跑 LLM 正确率
- **安全基线** —— SQL 执行层只放行只读 SELECT，DDL/DML 一律拒绝（有测试覆盖）
- **通用数据上传** —— 上传任意 CSV 自动建表+列类型推断，LLM 经动态 schema 分析任意数据（多表共存、可跨表 JOIN）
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

## 评测

[evaluation/](evaluation/) 放「问题 → 期望结果」评测集，衡量两种模式正确率。
v1 不需 key；`--llm` 跑 LLM 模式（产生真实 API 费用）。

```bash
python -m evaluation.run_eval          # 只评 v1
python -m evaluation.run_eval --llm    # 含 LLM 评测
```

判分规则：`answer_contains`（语义正确性）两种模式都校验；`sql_contains`（SQL 形态）只对 v1 校验，
因为 LLM 的 SQL 形态可变（"最近一天 ORDER BY" 与"全周期 GROUP BY"都算对）。

## 目录结构

```
data/
├── raw/                  # 原始 CSV（电商 5 张 + 本地生活 1 张）
└── processed/            # 运行时生成的 SQLite
backend/
├── api/main.py           # FastAPI 应用
├── agents/               # ecommerce_ops.py · sql_agent.py(v1) · llm_sql_agent.py(v2)
├── tools/sql_executor.py # 在 SQLite 上执行只读 SQL 的唯一入口
├── skills/               # 具名查询能力，如 top_category_by_gmv(city)
├── database/             # connection · schema.sql · seed · upload(通用CSV上传)
├── mcp/server.py         # MCP server
└── services/data_loader.py
frontend/                 # sql_agent.html(v1/v2 切换) · ecommerce.html
rag/knowledge.py          # 表结构 + 业务术语检索
evaluation/               # cases.py · run_eval.py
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
- http://127.0.0.1:8020/ecommerce —— 电商经营诊断 Agent（原有功能，迁入新结构）

## API

```
GET /api/health
GET /api/sql-agent/query?question=...   # v1 手写 SQL
GET /api/sql-agent/llm?question=...     # v2 LLM（需 key）
GET /api/sql-agent/schema
GET /api/dashboard                       # 电商运营诊断
GET /api/report                           # 电商周报文本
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
