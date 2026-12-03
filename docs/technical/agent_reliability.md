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
| 内部表 `_meta_tables` / `sqlite_master` | error |
| 字符串字面量 / 注释 | 先掩码再分析，避免把 `'DELETE'` 误判成写操作 |

**前置校验不是唯一防线。** 真正执行时 `sql_executor.run_query` 会给 SQLite
连接安装 authorizer，只放行 `SELECT / READ / RECURSIVE`（函数走白名单），拒绝
写入、DDL、ATTACH、PRAGMA 与内部系统表；表读取还必须在授权清单内。
正则可以被注释、方括号标识符、逗号连接等写法绕过，authorizer 看到的是
SQLite 实际编译出的访问路径。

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
GMV   → 实际读取 gmv / total_amount / pay_amount / amount
CTR   → 实际读取 clicks 与 impressions
订单量 → 实际读取 orders / order_id
```

关键在于匹配对象是 **SQLite 实际编译出的读取表 + 读取列**（通过临时
authorizer + `EXPLAIN` 收集），不是 SQL 文本，也不是 `SELECT ... AS gmv`。字段依赖通过后，还会做受控公式校验：比率指标必须包含除法，且分子在前、分母在后；预计算列缺少来源元数据时返回 `unknown`。
的别名。因此 `SELECT SUM(revenue) AS gmv FROM ec_orders` 会被判为口径不符；
`SELECT SUM(gmv) AS x FROM daily_metrics` 则通过。

无法解析引用或指标未登记规则时返回 `unknown`（warning，不强行通过）。
校验结果同时记录匹配到的表、列、规则与原因；失败原因原样回喂给模型修正。

## 3. 结果质量校验（`result_validator.py`）

SQL 执行成功不代表结论成立。校验项：

- 空结果 / NULL 占比过高 / NaN / Infinity；
- 目标指标出现负值（GMV、订单、曝光、点击、用户数）；`change / delta /
  relative_lift` 允许负数；
- 比率越界（CTR / CVR / share 在 0–1；`*_pct` 展示字段在 0–100）；
  `relative_lift` 不受 0–1 限制；
- p 值必须在 [0,1]；
- 漏斗下一层人数不能多于上一层；空漏斗返回 `insufficient_data`；
- 贡献度守恒：各维度贡献之和 = 总变化；
- 分群占比加总 = 1；缺少占比字段返回 `insufficient_data`；
- 实验缺少 p 值 / SRM / 置信区间时返回 `insufficient_data`；
- 结果被行数上限截断时写入 `truncated` 并进入 reliability。

API 层把校验结果附加到每个分析的 `reliability.result_validation`，
不通过时 `overall` 变为 `needs_review`。

## 4. 结论证据校验（`evidence_validator.py`）

```text
Evidence（SQL、结果摘要、观测值、基线值、指标、时间范围、维度、过滤条件）
    ▲ evidence_ids
Claim（文本、指标、观测/基线、计算式、时间范围、维度、过滤条件）
```

验证分四级，不能混为一谈：

| 级别 | 含义 |
|---|---|
| `evidence_matched` | 找到了候选证据（数值 / 指标 / 上下文） |
| `calculation_verified` | observed / baseline / calculation 可复现 |
| `claim_verified` | 指标、数值、时间、维度、计算关系全部一致 |
| `needs_review` | 证据不足、上下文不符，或只有启发式数字匹配 |

校验规则：

1. claim 必须绑定至少一个证据，引用的证据必须存在；
2. 指标 / 时间范围 / 维度 / 过滤条件必须一致（双方都有值时）；
3. observed 与 baseline 分别与证据比对；
4. 系统按 observed/baseline 复算变化，方向必须一致；不信任 LLM 提供的常量 calculation；
5. claim 声明指标/时间/维度/过滤时，evidence 必须有对应上下文，否则不通过；
6. observed 与 baseline 必须来自同一条证据，不允许跨证据拼接；
7. 计算式限制长度、AST 节点数、括号深度、数值大小与乘方指数，
   拒绝 NaN / Infinity / 除零；
8. 多个证据都含相同数字时标记「无法唯一绑定」，不随意绑定；
9. Evidence 保留字段名→数值映射，强验证按字段匹配而不是全局数字搜索。

**自然语言启发式抽取只作为兜底**：它命中数字后 `evidence_matched=true`，
但 `verified` 恒为 0、状态恒为 `needs_review`，不能当作结论准确率。

没有通过的 claim 不会被删除或改写，而是保留原因。报告 Markdown 会追加
「证据校验」章节，逐条列出 ✅ / ⚠️ / 📎（行动建议）与证据编号。
当前内置报告的 6 条事实结论全部通过，4 条行动建议单独标记为
`recommendation_supported`，不与事实结论混算。

## 5. 执行状态机（`pipeline.py`）

节点：

```text
request_received → intent → schema_retrieval → metric_retrieval → plan
      → llm_call → tool_call → sql_generation → sql_validation
      → sql_execution → error_repair → result_validation
      → evidence_binding → evidence_validation → claim_validation
      → conclusion → persistence
```

每个节点记录：状态、输入/输出摘要（≤180 字）、耗时、token 用量、
失败原因、重试次数。摘要而不是原始数据，避免 Trace 变成第二个数据仓库。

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

- 写操作、DDL、多语句、未授权表、PRAGMA、内部表全部拒绝；
- 字符串 / 注释不误杀；CTE / JOIN / 子查询 / 逗号连接 / 方括号标识符可执行；
- 「问 GMV 查 revenue」被识别为口径错误，别名伪装不通过；
- 空结果、负 GMV、比率越界、空漏斗、缺失占比、NaN / Infinity 被识别；
- 无证据 / 引用不存在证据 / 指标或时间不符 / 百分比或方向不符均不通过；
- 恶意或超复杂计算式被拒绝；证据序列化后可恢复并重新校验；
- 60 条合法期望 SQL 在可靠性层全部通过，误报 0。

边界：

- 业务语义校验依赖指标中心登记规则；未登记的指标返回 `unknown`，
  不是「已验证」。同义但未登记的字段写法可能被判为不匹配。
- 证据校验检查「结论与本次查询结果一致」，不证明结论在业务上正确。
- LLM 自由文本结论采用启发式抽取，命中数字也只能 `needs_review`。
- SQLite authorizer 是执行层只读约束，不等于生产级权限体系（无字段级 /
  行级权限、无查询成本治理）。
