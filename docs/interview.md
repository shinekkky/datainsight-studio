# DataInsight Studio 面试讲解（技术 + 产品）

> 面试准备笔记：从 SQL Agent 出发，升级为面向业务团队的智能数据分析与决策工作台。
> 技术侧含 Tool Calling、RAG、MCP、评测、安全基线；产品侧含 PRD、原型、四个模块、效果评估。

---

## 一、一句话定位

**技术视角**：一个把 **"数据 → SQL → 执行 → 回答"** 链路真正跑通的 SQL Agent。用两种方式实现 "SQL 从哪来"：**v1 手写规则** 与 **v2 LLM Tool/Function Calling**，并延伸到经营分析（异动/漏斗/留存/分层/A/B）与评测工作台。

**产品视角**：DataInsight Studio 是**面向业务运营、业务分析和业务管理者三类角色的分析决策工作台**。它解决的不是"能不能生成 SQL"，而是"业务人员能不能不排队取数、看懂口径、完成分析、验证实验、生成报告"。

> 面试一句话（技术岗）：「我把'问题→SQL→执行→回答'打通，关键设计是把'SQL 从哪来'做成唯一可替换点——v1 手写规则，v2 换 LLM Tool Calling，执行层和安全基线完全不动。分析结论用规则计算、带可验证证据；评测看结果集而不是 SQL 写法。」
>
> 面试一句话（产品岗）：「我发现业务团队的真实痛点不是'不会写 SQL'，而是'取数排队 + 口径不统一 + 分析不成体系 + 报告靠手工'。所以我把 Text-to-SQL 扩展成四模块工作台：数据洞察、智能分析、业务分析工具、分析资产，并用任务完成率、正确率、一致性、耗时、CSAT 来验证，而不是只展示一个 Demo。需要说明：用户与场景是产品设计假设，我还没有完成正式用户访谈。」

---

## 一·五、产品视角：从 SQL Agent 到分析工作台

### 目标用户与痛点

> 用户与场景是产品设计假设，尚未完成正式访谈；详见 [docs/product/user_research_and_requirements.md](product/user_research_and_requirements.md)。

| 用户角色 | 痛点 | 传统方式 | 产品方案 |
|---|---|---|---|
| 业务运营人员 | 不会 SQL、取数排队、看到变化说不清原因 | 找分析师 | 自然语言问答 + 异动诊断 |
| 业务分析人员 | 分析流程分散、口径不统一、重复取数 | 文档/同事/手工透视 | 指标中心 + 漏斗/留存/实验 |
| 业务管理者 | 报表反复看、结论缺证据 | 多份报表拼结论 | 首页结论 + 智能报告 |

### 四个模块

1. **数据洞察工作台**：经营总览、KPI、趋势、异常提醒、快捷入口、最近分析。
2. **智能数据分析**：自然语言 → SQL → 结果 → 回答；指标口径；SQL/trace 透明；可反馈、可加入报告。
3. **业务分析工具**：异动诊断、漏斗、留存、分层、多维对比、A/B 实验。
4. **分析资产管理**：指标中心、分析历史、智能报告、评测与反馈。

> 关键体验：问答应区分正常 / 信息不足 / 数据不足 / 查询失败；分析结果按"五问"组织；报告带报告编号、统一分析任务号与数据更新时间，便于复查。

### 产品指标

- 任务完成率：`completed / (completed + failed)`，按 task_id 去重并取最新终态（防埋点漏报导致 >100%）
- NL2SQL 正确率：结果集比对（16 cases）
- 分析一致性：10 项可验证性质（贡献守恒、漏斗单调、实验统计自洽、报告完整…）
- 平均任务耗时、报告生成成功率、CSAT、有用率、功能使用分布

> 关键诚实点：数据是合成的，以上都是**项目评测结果**，不是真实企业业务提升；可用性测试方案已写，但**尚未招募真实用户执行**，所以不报告虚构结果。

### 产品设计的三个关键决策

1. **分析用规则而不是 LLM 黑盒**：结论必须能追到具体计算，贡献度守恒有测试。
2. **指标口径做成单一事实源**：同时服务页面、RAG、报告、评测，减少"同名不同义"。
3. **报告不让 LLM 自由写**：结构化章节 + 每条建议绑定证据 + 边界声明。

### 原型与文档

- 可点击高保真原型：`frontend/product/`（8 页，连真实 API；也可 mock 独立打开）
- PRD：`docs/PRD.md`
- 原型说明 + Figma 交接：`docs/PROTOTYPE.md`
- 评估方案：`docs/PRODUCT_EVALUATION.md`
- 指标口径：`docs/METRICS.md`

## 二、整体架构与数据流

```
用户问题
   ↓
「SQL 从哪来」← 唯一可替换点
   v1: SqlAgent → skill 注册表派发（skill 自带触发模式，参数化 SQL）
   v2: LlmSqlAgent → LLM 生成 SQL，经 run_sql 工具调用
   ↓ SQL
tools/sql_executor.run_query()   ← 全局唯一执行入口：只读 SELECT + 超时 + 行数上限
   ↓ rows
组回答（v1 规则格式化 / v2 LLM 基于结果生成）
```

**目录结构对应：**
- `backend/agents/sql_agent.py` — v1，skill 注册表派发 → run_query → 格式化回答
- `backend/agents/llm_sql_agent.py` — v2，手写 agent 循环 + tool calling
- `backend/agents/base.py` — AgentResponse：v1/v2 统一返回格式
- `backend/tools/sql_executor.py` — 唯一执行入口，安全基线（只读 + 超时 + 行数上限）
- `backend/skills/local_life_skills.py` — skill 注册表：具名查询能力自带触发模式
- `backend/database/upload.py` — 通用 CSV 上传（自动建表 + 列类型推断）
- `rag/knowledge.py` — RAG 知识层（术语检索 + 动态多表 schema）
- `backend/mcp/server.py` — MCP server
- `evaluation/` — 评测集

## 三、核心设计决策（面试亮点）

### 1. "SQL 从哪来" 作为唯一可替换点 ★最重要

整个项目的设计灵魂。v1 和 v2 共享同一条执行链路（`execute_query`），只有"生成 SQL"这一步不同。

- v1 `SqlAgent.answer()` → `match_skill()` 遍历 SKILL_REGISTRY（每个 skill 自带触发模式）→ 返回 skill dict `{intent, sql, params}` → `run_query(sql, params)`
- v2 `LlmSqlAgent.answer()` → LLM 在循环里调 `run_sql` 工具 → 同样走 `run_query`

新增 v1 能力 = 在 skills 里 `@register_skill` 一个新函数，agent 侧零改动。

> **面试话术**：「这样设计的好处是：换上 LLM 就是'升级'，执行层和安全校验一行不动；反过来想退回手写兜底也只需换一个 agent。这其实是依赖倒置——执行层是稳定接口，'SQL 来源'是可替换策略。」

### 2. v2 用"手写 agent 循环"而非官方 Tool Runner

自己写 `for step in range(max_steps)` 循环，而不是用 SDK 的 tool runner。

**为什么（别答错）：** 不是为了炫技，而是为了**把每一步留成可观察的 trace**——每轮的 `assistant_text`、`tool_uses`、`tool_results` 都记录进 `trace`，前端透明展示 "思考→调工具→观察→回答"。Tool Runner 封装了循环，但 trace 不透明。

循环逻辑：
1. `messages.create(system, tools=[RUN_SQL_TOOL], messages)` 调 LLM
2. 检查 `response.stop_reason != "tool_use"` → 说明 LLM 准备好最终回答，`break`
3. 否则取出 `tool_use_blocks`，对每个 block 执行 `execute_query(sql)`，结果包成 `tool_result` block
4. **关键**：assistant 原始 content（含 tool_use 块）原样 append，tool_result 作为 user 回合 append——这是 Anthropic Messages API 多轮 tool use 的正确协议

> **追问"为什么 LLM 出错能自我纠正"**：`except Exception` 把 SQL 执行错误字符串回喂给 LLM（作为 tool_result content），下一轮它会改写 SQL 重试。这是 agent 自我纠错的基础。

### 3. 安全与资源基线：只读 SELECT + 超时 + 行数上限

```python
_SELECT_ONLY = re.compile(r"^\s*(SELECT|WITH)\b", re.IGNORECASE)
_FORBIDDEN = re.compile(r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|ATTACH|DETACH|PRAGMA|REPLACE)\b", re.IGNORECASE)
```
两道正则：必须以 SELECT/WITH 开头，且不含任何写操作关键字。不通过就抛 `UnsafeQueryError`。有测试覆盖。

此外 `run_query` 还有两道**资源防线**（同样有测试覆盖）：
- **超时**：`set_progress_handler` 每 1 万条 VM 指令检查一次耗时，超过 5s 中断查询抛 `QueryTimeoutError`——防 LLM 生成的笛卡尔积/递归查询拖垮进程
- **行数上限**：`fetchmany(200+1)` 截断，`truncated` 标记连同提示回喂 LLM（"结果已截断，请改用聚合或 LIMIT"）——防全量结果撑爆 LLM 上下文

> **面试话术（主动承认局限）**：「正则只能做语句类型白名单：能挡住明显 DDL/DML 和非 SELECT 开头，但它不是表 / 字段级权限，也不覆盖所有 SQLite 语法（例如 schema 读取、某些函数调用）；多语句由 sqlite3 驱动本身拒绝，但不能因此把正则当成安全边界。生产里更稳妥的是：SQLite 只读连接模式（`file:...?mode=ro`）+ 权限用户，或换 `sqlglot` 做 AST 解析。这里用正则是因为项目规模小、且 LLM 在 system prompt 里被约束只能 SELECT，属于纵深防御的一层。超时和行数上限则是另一个维度：安全防'写坏'，资源上限防'查死'。」

**主动承认局限 + 给出生产方案**，比硬辩正则万能加分得多。

### 4. RAG：检索增强生成

`rag/knowledge.py`：LLM 生成 SQL 前，`build_prompt_context(question)` 按关键词命中 `GLOSSARY` 里的业务术语（GMV、品类、城市、最高…），连同表结构文档一起拼进 system prompt。

> **面试话术**：「单表场景下检索简单（关键词匹配），但完整演示了 RAG 的三件套：**知识库 → 按问题检索相关片段 → 拼进提示词**。换复杂 schema 时把这里换成向量检索 / SQL 示例库（few-shot），agent 侧代码不变。这是 RAG 在 Text-to-SQL 里的典型用法：不是检索文档给用户看，而是检索表结构和术语让 LLM 写对 SQL。」

**追问"为什么不用向量检索"**：单表 + 7 个术语，关键词匹配 100% 召回且零依赖，向量检索是 over-engineering。

### 5. MCP server

把 `run_sql`、`get_schema` 暴露成标准 MCP 工具，stdio 传输。任何 MCP 客户端可连接，让 LLM 经**标准协议**调用工具，而非各自硬编码 tool schema。

> **面试话术**：「MCP 解决的是'每个 LLM 应用都各自定义一套 tool schema'的碎片化问题。我把 SQL 能力暴露成 MCP server 后，任何支持 MCP 的客户端都能复用同一套工具定义。这是把'工具协议'标准化的一层。」

### 6. 评测集：结果集比对（execution accuracy）

每条 case 配一条人工校对的「期望 SQL」，运行时执行它得到期望结果集，与 agent 实际查到的 rows 比对（`evaluation/scoring.py`）：

- **结果集比对（主指标）**：列名/列序/行序无关、数值按两位小数归一，期望结果 ⊆ 实际结果即通过
- **回答实体校验（辅指标）**：期望结果里的文本实体（品类名/城市名）必须出现在回答里，防"查对了但答错了"
- 期望值不硬编码，种子数据换了评测依然成立

> **面试话术**：「LLM 的 SQL 等价但形态可变——'最近一天 ORDER BY'和'全周期 GROUP BY'都可能对，按 SQL 文本判分会误杀。所以我按 NL2SQL 评测的标准做法（execution accuracy，同 Spider 数据集）：执行两边 SQL 比结果集。这反映了 Text-to-SQL 评测的本质——正确性看结果，不看写法。」

---

## 四、通用数据上传功能（进阶亮点）

### 解决什么问题

之前数据是**写死的**（表结构在 schema.sql，数据从固定 CSV 灌入，schema 文档写死"本地生活平台"）。面试官会问："你只能查这一张表吗？换数据怎么办？"

通用上传就是答案：**上传任意 CSV → 自动建表 → LLM 基于动态 schema 分析任意数据**。

### 最核心的架构亮点 ★

> **「执行层和 agent 循环零改动，通用化只发生在 schema 注入层」**

这是之前"SQL 从哪来唯一可替换点"设计的**第二次回报**：

| 层 | 通用化改动 |
|---|---|
| `execute_query`（执行） | **零改动**——它本来就是"只读 SELECT + 返回 list[dict]"，对任意表通用 |
| agent 循环（v2） | **零改动**——循环逻辑不关心有几张表 |
| 只读安全基线 | **零改动**——正则白名单对上传表同样生效（有测试覆盖） |
| **schema 注入** | **唯一改动点**——从写死的 `SCHEMA_DOC` 换成动态遍历所有表 |

> **面试话术**：「我加'上传任意 CSV'这个能力时，最得意的是——**执行层、agent 循环、安全校验一行都没动**。因为第一版设计时就把'SQL 从哪来'和'执行'解耦了，所以通用化只发生在'让 LLM 看到动态 schema'这一层。如果当初没做这个抽象，加上传功能就得把整个 agent 重写一遍。」

这个回答强烈展示**架构前瞻性**——不是"我写了功能"，而是"我早先的设计让新功能几乎免费"。

### 三个具体技术决策

**① 列类型推断**：CSV 全是字符串，需推断 SQLite 类型：
- 全部能 `int()` → INTEGER；否则全部 `float()` → REAL；否则 TEXT；再试 `strptime` 成日期 → 标注 `date_format`
- 采样**全量**值而非前 N 行，避免"前面是数字、后面混进文本"的误判

**② 多表共存 + 跨表 JOIN**：上传不覆盖，所有表并存一个 SQLite 库。表名 `u_<safe_name>` 前缀 + 双引号引用，避免冲突、支持中文表名。LLM 看到所有表的 schema，自然能写 JOIN。

**③ 动态 schema 注入（RAG 的通用化）**：`build_dynamic_schema_context()` 遍历所有表 → `PRAGMA table_info` 取列 → 拼多表 schema 文档注入 prompt。这就是 RAG 思路的升级：知识源从"术语库"扩展到"实时表结构"。

### 安全：上传的表同样受保护

上传表走**同一个** `execute_query`，所以只读白名单自动生效。

> **面试话术**：「安全不是'内置表单独保护'，而是收口在唯一执行入口 `execute_query`。所以上传的表天然继承只读约束——这正是'唯一入口'设计的安全价值：加一条新数据通路，不需要重新想安全问题。」

### 爬取占位——需求分期意识

`POST /api/data/scrape` 返回 501 + 前端 disabled 按钮。故意做占位：

> **面试话术**：「爬取采集我特意先做占位接口 + disabled 按钮，而不是不做或硬做。① 接口契约先定下来，前后端并行开发不被阻塞；② 明确告诉用户'这是规划内功能'；③ 爬取涉及反爬、合规、清洗链路，值得单独一期认真做，而不是塞进上传功能糊掉。」——体现**工程上的 scope 意识**。

---

## 四·五、经营分析 + 评测工作台（第二个进阶亮点）

### 从"查数"到"分析"：为什么分析能力用规则而不是 LLM

SQL Agent 只解决"数据怎么查出来"；经营分析 Agent（`business_ops.py`）解决"数据说明了什么"：
异动诊断、贡献度拆解、用户/商家分层、A/B 实验分析。

**关键决策：分析能力用 Python 规则实现，而不是让 LLM 生成分析结论。**

> **面试话术**：「'GMV 跌了，是上海×美业拖累的，贡献 40%'这种结论，如果是 LLM 生成的，你没法验证它对不对。所以我用规则实现——贡献度就是两个周期的差值，各维度贡献额之和必须等于总变化，这个恒等式我还写成了测试。分析结论带证据，面试官才能追到每一行 SQL。」

### 异动诊断的贡献度拆解

- 查两个周期的明细 → Python 按 city / category / city×category 分组求和
- 每个维度的贡献额 = 当前期 − 基期，贡献占比 = 贡献额 / 总变化
- **硬约束**：Σ 各维度贡献额 == 总变化额（有测试 `test_anomaly_structure_and_contribution_consistency`）

> **追问"为什么不用 SQL 一步算出来"**：贡献度需要跨两个时间窗口 + 三维度拆解 + 排序，SQL 也能写但要靠一堆 CASE WHEN 和窗口函数，可读性差、难测试。规则实现能对每个维度做单元测试，还能顺带输出 evidence（文字证据链）。

### A/B 实验：手写 z 检验，零依赖

treatment vs control 人均 GMV，用 z 检验（Welch t-test 大样本近似）判显著性，`math.erf` 实现正态 CDF，不引入 scipy。

> **面试话术（讲踩坑，加分）**：'第一版实验直接用 `user_orders JOIN users`，等于只统计有成交的用户，480 位未下单用户被从分母里删掉了，这是典型的选择偏差。改成以 `experiment_assignments` 的全部随机分流用户为分母、LEFT JOIN 成功支付订单后，未下单用户 GMV 记 0；这个样本下实验组人均 GMV 高约 24%，但 p≈0.26、95% CI 跨 0，所以决策是「继续观测」而不是「建议全量」。我不会为了好看把不显著写成显著——统计诚实比漂亮结论重要。'

### 评测工作台：度量 AI 产品

评测运行落库（`eval_runs` + 逐 case 明细），按版本对比正确率/延迟/token/成本。回答"换模型值不值"。

> **面试话术**：'AI 产品最难的命题是"怎么衡量它好不好"。我把正确率、延迟、token 成本三个维度摆在一起，还能版本对比——这是产品经理该有的度量意识，而不是只看"能不能跑通"。'

---

## 四·六、产品化层：指标中心 / 报告 / 埋点 / 评测

### 指标中心 + RAG：解决"同名不同义"

`backend/analysis/metrics_catalog.py` 登记 18 个指标：定义、公式、数据源、粒度、负责人、更新频率、口径坑位、相关指标。

- 页面：`/product/#/metrics`
- API：`GET /api/metrics`
- RAG：`build_prompt_context()` 在生成 SQL 前注入命中的指标口径

> 面试话术：「Text-to-SQL 的一个隐蔽坑是'查对了数、答错了口径'。比如 GMV 扣不扣退款、转化率分母是点击还是曝光。我把口径做成单一事实源，同一套定义同时服务指标中心、LLM prompt、报告和评测，减少各团队各说各话。」

### 统一分析任务号：不是给报告编号换个名字

- `analysis_tasks` 是独立表，`task_id` 由服务端生成：`AN-YYYYMMDD-HHMMSS-XXXX`。
- 查询、异动、漏斗、留存、分层、实验、报告都走同一条 `_run_tracked` 链路：创建任务 → 执行 → 写 `analysis_history(task_id)` → 结束任务，并把 `history_id` / `report_id` 回填到任务。
- 报告在 `generate_report` 内创建任务，`reports.task_id` 与历史记录同值；`GET /api/tasks/{task_id}` 可反查关联历史与报告。
- 边界：任务只保存结论摘要，不保存完整结果行；尚未与权限、多租户、审计结合。

### 智能报告：规则化组装，不是 LLM 写小作文

`backend/analysis/reports.py` 把已算好的总览、异动、漏斗、留存、分层、实验按固定章节组装成结构化报告 + Markdown。每条行动建议都绑定一条证据。

> 面试话术：「报告最怕 LLM 编。我让报告只组装已计算的结果，每条建议必须回答'依据是什么'。这样报告结构稳定、可自动化验收，也能导出给周会用。」

### 产品埋点：任务完成率为什么按 task_id 去重并取最新终态

`backend/analysis/telemetry.py` 记录 `task_started / task_completed / task_failed / report_generated` 和反馈。

- 事件按 `task_id` 去重：同一任务的多次 `started` 只计一次，多次终态只取最新一条（按事件 id），避免重试或重复上报同时计入成功和失败。
- 完成率 = `completed / finished`，其中 `finished = completed + failed`（已进入终态的任务数）；无终态但有 `started` 时返回 `null`（未完成），不伪造 0% 或 100%。
- 为什么不用 `started` 作分母：埋点可能漏 `task_started`（旧页面、手工测试），用 `started` 作分母会让完成率 >100%，反而不可信；改用「已进入终态的任务数」作分母后，即便漏了 `started`，只要 `completed/failed` 落库就能算出可信的完成率。
- 无反馈时 CSAT 显示"— / 5"，不伪造 0 分或满分。

> 面试话术：「产品指标最怕'看起来漂亮但口径错'。我第一版跑出来完成率 150%，因为测试只写了 completed 没写 started，分母取了 started。后来改成按 task_id 去重、分母取已进入终态的任务数（completed+failed），并保留 null 表示'未完成'，同时把口径写进文档和页面说明。这比指标本身更能体现数据产品的严谨性。」

### 分析一致性评测：证明结论自洽

`evaluation/product_cases.py` 10 项检查：贡献守恒、漏斗单调、分层占比、实验显著性/CI/SRM/护栏、报告章节、建议证据、指标口径完整、产品指标契约。**10/10 通过**。

> 关键边界：这是"结论自洽"检查，不是"人工标注准确率"。面试时主动说清楚，避免过度声明。

### 测试与开发库隔离

`conftest.py` 设置 `DI_DB_PATH` 指向临时库，`connection.py` 读取该环境变量。这样 pytest 不会把测试用的 eval run、报告、埋点写进开发库，质量看板不会被测试数据污染。

> 面试话术：「这是我在做质量看板时踩的坑：跑完 pytest，评测工作台多了十几条 test-model 的假记录。后来用环境变量把测试库隔离掉，CI 和演示环境互不影响。」

### 原型：可点击，而不是只交一张图

`frontend/product/` 是零依赖单页应用：8 个页面、SVG 图表、深色模式、真实 API + mock 双模式。README 与 PRD 中的截图由它生成。

> 面试话术：「我没有只交 Figma 截图，而是交了一个能点、能连真实 API、也能 mock 独立打开的高保真原型。因为产品经理的原型要能验证状态和口径，而不只是好看。」

---

## 五、可能被深挖的代码细节

| 追问点 | 回答 |
|---|---|
| v1 的城市提取怎么做 | 遍历 4 个城市名做 `in` 匹配，默认天津。封闭取值集下可靠 |
| skill 为什么用参数化 SQL | `WHERE city = ?` + `params=(city,)`，防注入且可复用 |
| 数据库怎么初始化 | `init_db()` 幂等：建表 → 若空则从 CSV 灌数（`INSERT OR REPLACE`）。FastAPI lifespan 启动时调用 |
| token 用量怎么统计 | 累加 `input_tokens/output_tokens/cache_read_input_tokens`，返回给前端展示成本 |
| 无 key 时怎么办 | `get_llm_agent()` 懒加载，无 key 返回 None，`/api/sql-agent/llm` 返回明确缺 key 提示，v1 照常——graceful degradation |
| 前端怎么展示 trace | `/api/sql-agent/llm` 返回 `steps` 数组，前端渲染每步思考/工具调用/结果 |
| 上传表怎么被 LLM 知道 | 上传时推断列类型存 `_meta_tables`；LLM 每次调用前动态遍历所有表拼 schema 注入 prompt |

---

## 六、高频面试问答（直接背）

**Q: 这个项目最难/最有价值的地方是什么？**
A: 不是接 LLM（接 LLM 就几行 SDK 调用），而是把"SQL 从哪来"抽象成唯一可替换点。这让 v1→v2 是一次"升级"而非"重写"，执行层和安全基线零改动；也让"通用上传"这个新功能几乎免费——只改了 schema 注入一层。

**Q: 为什么不用 LangChain？**
A: 为了真正理解 Agent 怎么工作。LangChain 把 tool calling 循环封装在 `AgentExecutor` 黑盒里；我手写循环，每一步 trace 都透明可见，前端能展示"思考→调工具→观察→回答"。理解了原理，再用框架才不会盲。

**Q: LLM 生成的 SQL 怎么保证安全？**
A: 三层：① system prompt 约束只能只读 SELECT；② `execute_query` 正则白名单兜底（唯一入口，上传表也继承）；③（生产）SQLite 只读连接模式或 AST 解析。前两层项目里已实现，但它们只是演示环境的基础防护，不构成生产级 SQL 安全体系；第三层是已知改进项。

**Q: 怎么扩展到更复杂的 schema？**
A: 三个点不动：execute_query、agent 循环、API。要改的：① RAG 从关键词匹配换向量检索 + SQL 示例库 few-shot；② 多表已支持（上传功能），需更强的术语消歧；③ schema 文档从 `PRAGMA table_info` 自动生成（上传功能已做了动态化）。

**Q: 评测集为什么 LLM 不校验 SQL 形态？**
A: 因为等价 SQL 形态不唯一。同一句"天津 GMV 最高品类"，`GROUP BY ORDER BY` 和 `ORDER BY ... LIMIT 1` 都对。按 SQL 文本判分会误杀正确答案，所以升级成了结果集比对（execution accuracy）：执行期望 SQL 和 agent 的 SQL，比结果集而不是比写法。

**Q: 上传任意 CSV，LLM 怎么知道表长什么样？**
A: 上传时做列类型推断，把 `{列名, 类型, 日期格式}` 存进 `_meta_tables`；LLM 每次调用前动态遍历所有表拼 schema 文档注入 system prompt。所以 LLM 看到的永远是"当前库里所有表的真实结构"。

**Q: 为什么上传表只走 v2 LLM，不用 v1 手写规则？**
A: v1 的正则 + skill 模板是写死针对本地生活平台的，对任意表没有语义意义。手写规则的本质是"把已知问法硬编码"，无法泛化；LLM 的价值恰在于"看 schema 生成任意查询"。所以分层：内置表 v1+v2 都能查（可对比、免 key 演示），上传表只走 v2。

**Q: 列类型推断为什么不直接用 pandas？**
A: 项目刻意零重依赖——`requirements.txt` 只有 fastapi/uvicorn/anthropic/mcp/dotenv。CSV 用标准库 `csv` 读、类型用内置 `int()/float()` 推断，几个函数就够，不必为推断拉进 pandas。**依赖克制**：依赖越少，面试演示环境越好装。

**Q: 这个项目和普通 Text-to-SQL Demo 有什么区别？**
A: 普通 Demo 停在"问题→SQL→表格"。我往前走了两步：① 把取数、指标口径、分析、实验、报告串成业务闭环；② 用任务完成率、结果集正确率、分析一致性、耗时、CSAT 来度量，而不是只展示一次成功查询。技术上还是那个 SQL Agent，但产品上回答的是"谁、什么场景、为什么需要、怎么验证"。

**Q: 你怎么验证这个产品有效？**
A: 四层：① 离线 NL2SQL 结果集比对（16/16，项目内测试集）；② 分析一致性 10 项检查（10/10，证明结论自洽）；③ 产品埋点（完成率/耗时/报告成功率/CSAT）；④ 可用性测试方案（3-5 人，3 个任务，SEQ/CSAT）。前两层已跑，第三层在演示环境验证链路，第四层**尚未执行**——我不会把方案写成已完成的结果。

**Q: 为什么经营分析用规则而不是 LLM？**
A: "上海×美业贡献 40%"这种结论必须能验证。规则计算的贡献度满足"各维度贡献额之和 = 总变化"，我把它写成测试；LLM 生成的结论无法保证这个恒等式。LLM 适合生成 SQL 和解释，不适合替代可验证的指标计算。

**Q: 指标口径冲突怎么处理？**
A: 一个指标只保留一个认证口径（certified），新口径先以 watch 状态存在；口径变更写清原因、影响范围、生效日期；报告和分析引用指标 key，不写死数字含义；LLM 生成 SQL 前检索同一套口径。本期没做审批流，这是已知边界。

**Q: 产品指标跑出 150% 是怎么回事？**
A: 埋点漏了 `task_started`（测试只写了 completed），如果用 started 作分母，完成率会超过 100%。我改成按 task_id 去重、分母取已进入终态的任务数（completed+failed），并保留 null 表示"未完成"，同时在页面和文档写清口径。产品指标不是算出来就完了，口径错了比没有更危险。

**Q: 如果只有 3 个月，你怎么排优先级？**
A: P0 是"可信"：只读安全、统一返回、结果集评测、经营总览 + 异动诊断；P1 是"完整"：指标口径、漏斗/留存、A/B 护栏、报告、埋点；P2 是"加分"：多维对比、分层、上传、MCP。先让已有功能可信，再扩分析能力，最后做产品化和效果评估——顺序不能反。

**Q: 可用性测试做了吗？**
A: 方案做了（参与者、任务脚本、SEQ/CSAT、分析方式），但还没有招募真实用户执行。所以文档里只写方案，不写结果。下一步会找 3-5 名运营/分析/管理者跑一轮，用真实完成率和耗时替换假设。

---

## 七、可以主动提的改进方向（体现思考深度）

1. **安全**：SQLite 只读连接（`?mode=ro`）替代正则，或 `sqlglot` AST 解析
2. **RAG**：换向量检索 + SQL 示例库（few-shot），支持复杂多表语义
3. **可观测**：trace 落库，方便回放和回归
4. **并发**：当前 `get_connection()` 每次新建连接，高并发下可换连接池
5. **爬取采集**：占位已留，可接真实数据源（反爬、清洗、合规单独一期）

---

## 八、快速启动（面试现场演示）

```bash
pip install -r requirements.txt
cp .env.example .env   # 填 ANTHROPIC_API_KEY（v2 才需要）
python main.py         # http://127.0.0.1:8020
pytest -q              # 343 passed（测试使用独立临时 DB，不污染开发库）
python -m evaluation.run_eval              # v1 评测（免 key）
python -m evaluation.run_eval --product    # 分析一致性 10 项
python -m evaluation.run_eval --llm        # 含 LLM 评测（需 key，产生费用）
```

前端：

- **`/product/`** —— 产品工作台（8 页：首页/问答/分析/A-B/报告/指标中心/数据/质量），推荐演示
- `/business` —— 旧版经营分析技术页
- `/ecommerce` —— 电商经营诊断
- `/legacy/sql-agent` —— 旧版 SQL Agent 对比页

面试 5 分钟演示路径：

1. `/product/` 首页：目标用户、痛点、四个模块、KPI。
2. 智能问答：问"天津哪个品类 GMV 最高"，展开 SQL/trace，点有用。
3. 指标分析 → 异动诊断：看贡献守恒。
4. A/B 实验：看提升、p 值、CI、SRM、护栏、决策。
5. 智能报告：一键生成周报并导出。
6. 评测与质量：NL2SQL 16/16、一致性 10/10、埋点指标。
7. 主动说边界：合成数据、未做可用性测试、正则白名单局限。
