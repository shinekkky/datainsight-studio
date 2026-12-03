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
