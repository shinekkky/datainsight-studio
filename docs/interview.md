# DataInsight-Agent 面试技术讲解

> 面试准备笔记：本地生活平台 SQL Agent，从手写 SQL 到 LLM Tool/Function Calling 自动生成 SQL，含 RAG 注入、MCP server、评测集、通用数据上传。

---

## 一、一句话定位

一个把 **"数据 → SQL → 执行 → 回答"** 这条链路真正跑通的 SQL Agent 项目。本地生活平台场景（日期/城市/品类/曝光/点击/订单/GMV），用两种方式实现 "SQL 从哪来"：**v1 手写规则** 与 **v2 LLM Tool/Function Calling**，并延伸到**经营分析**（异动诊断与贡献度、用户/商家分层、A/B 实验）与**评测工作台**（结果集比对、版本对比、成本）。附带 RAG 注入、只读安全基线、MCP 暴露、通用 CSV 上传。核心目的是**理解 Agent 怎么工作，并懂得如何度量它**。

> 面试一句话：「我做了一个 SQL Agent，把'问题→SQL→执行→回答'这条链路打通，关键设计是把'SQL 从哪来'做成唯一可替换点——v1 是手写规则匹配，v2 换成 LLM Tool Calling，执行层和组回答逻辑完全不动。并在此基础上加了经营分析（异动诊断、分层、A/B 实验）和结果集比对评测，分析结论带可验证证据、评测看结果不看写法。」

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

> **面试话术（主动承认局限）**：「只读校验的正则方案有局限——比如能被 SQL 注释、子查询绕过。生产里更稳妥的是：SQLite 只读连接模式（`file:...?mode=ro`）+ 权限用户，或换 `sqlglot` 做 AST 解析。这里用正则是因为项目规模小、且 LLM 在 system prompt 里被约束只能 SELECT，属于纵深防御的一层。超时和行数上限则是另一个维度：安全防'写坏'，资源上限防'查死'。」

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

> **面试话术（讲踩坑，加分）**：'第一版数据里 treatment 每单提 8%，但因为订单数随机波动，人均 GMV 差异被稀释到 1.86%、不显著。这本身就是实验设计的教训——效应被噪声淹没。改成固定订单数后效应清晰（提升 7%，p=0.015）。这个坑比"正确算出显著性"更能体现我对实验设计的感觉。'

### 评测工作台：度量 AI 产品

评测运行落库（`eval_runs` + 逐 case 明细），按版本对比正确率/延迟/token/成本。回答"换模型值不值"。

> **面试话术**：'AI 产品最难的命题是"怎么衡量它好不好"。我把正确率、延迟、token 成本三个维度摆在一起，还能版本对比——这是产品经理该有的度量意识，而不是只看"能不能跑通"。'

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
A: 三层：① system prompt 约束只能只读 SELECT；② `execute_query` 正则白名单兜底（唯一入口，上传表也继承）；③（生产）SQLite 只读连接模式或 AST 解析。前两层项目里已实现，第三层是已知改进项。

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
pytest -q              # 46 passed
python -m evaluation.run_eval        # v1 评测（免 key）
python -m evaluation.run_eval --llm  # 含 LLM 评测
```

前端：`/`（SQL Agent，可切 v1/v2 + 上传 CSV）、`/business`（经营分析 + 评测工作台）、`/ecommerce`（电商诊断）。
