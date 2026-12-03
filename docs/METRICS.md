# 指标口径知识库

> 版本：v2.0 ｜ 更新：2026-11-24
> 单一事实源：`backend/analysis/metrics_catalog.py`
> API：`GET /api/metrics`、`GET /api/metrics/{key}`
> 页面：「指标中心」`/product/#/metrics`
> 产品字段设计、口径版本与变更历史规划见 [docs/product/PRD_v1.0.md](product/PRD_v1.0.md) 第 6.4.1 节。

---

## 1. 为什么需要指标口径知识库

同一个指标，不同团队可能有不同定义：

- GMV 是否扣退款？
- 下单转化率的分母是点击还是曝光？
- 人均 GMV 的分母是下单用户还是活跃用户？
- 复购率是按订单数还是按自然周？

如果不统一，会出现：

- 运营说"涨了"，分析师说"跌了"，其实是口径不同；
- LLM 生成的 SQL 查对了数，但答错了口径；
- 报告结论无法复核。

指标中心把定义、公式、来源、粒度、负责人、更新频率、口径注意事项集中登记，
并作为 LLM RAG 的知识源注入 prompt。

---

## 2. 指标总览

| Key | 指标 | 分类 | 状态 | 负责人 |
|---|---|---|---|---|
| gmv | GMV | 核心规模 | 认证 | 经营分析组 |
| orders | 订单量 | 核心规模 | 认证 | 经营分析组 |
| impressions | 曝光量 | 核心规模 | 认证 | 流量运营组 |
| clicks | 点击量 | 核心规模 | 认证 | 流量运营组 |
| ctr | 点击率（CTR） | 转化效率 | 认证 | 流量运营组 |
| order_cvr | 下单转化率 | 转化效率 | 认证 | 交易产品组 |
| aov | 客单价（AOV） | 用户价值 | 认证 | 经营分析组 |
| arpu | 人均 GMV | 用户价值 | 认证 | 增长实验组 |
| repurchase_rate | 复购率 | 用户价值 | 观察 | 用户运营组 |
| retention | 留存率 | 用户价值 | 观察 | 用户运营组 |
| revenue | 营收 | 核心规模 | 认证 | 财务数据组 |
| active_users | 活跃用户（下单口径） | 核心规模 | 认证 | 用户运营组 |
| shop_pareto | 商家集中度 | 用户价值 | 观察 | 商家运营组 |
| ab_lift | 实验提升幅度 | 实验评估 | 认证 | 增长实验组 |
| ab_p_value | 实验 p 值 | 实验评估 | 认证 | 增长实验组 |
| ab_srm | 样本比例失衡（SRM） | 实验评估 | 认证 | 增长实验组 |
| task_completion_rate | 任务完成率 | 质量与运营 | 观察 | 产品团队 |
| sql_execution_success_rate | SQL 执行成功率 | 质量与运营 | 观察 | 产品团队 |
| feedback_csat | 用户满意度（CSAT） | 质量与运营 | 观察 | 产品团队 |
| report_success_rate | 报告生成成功率 | 质量与运营 | 观察 | 产品团队 |

---

## 3. 核心指标定义

### 3.1 规模指标

**GMV**

- 定义：统计周期内所有成交订单的商品交易总额。
- 公式：`SUM(daily_metrics.gmv)`
- 来源：`daily_metrics`
- 粒度：日期 × 城市 × 品类
- 口径注意：不扣除退款与补贴；演示数据为合成数据。「营收」不是 GMV 的别名，营收按支付成功流水统计（见 `revenue`）。

**订单量**

- 定义：统计周期内成交的订单笔数。
- 公式：`SUM(daily_metrics.orders)`
- 口径注意：一个用户同一天在同一商家多笔支付按多笔计算。

**曝光量 / 点击量**

- 曝光：内容或商品被展示给用户的次数（PV）。
- 点击：曝光后点击的次数。
- 公式：`SUM(impressions)` / `SUM(clicks)`
- 口径注意：曝光 UV 另算；点击后未下单也计入。

**营收**

- 定义：统计周期内支付成功的资金流水金额。
- 公式：`SUM(payments.pay_amount WHERE pay_status='success')`
- 口径注意：与 GMV 不同；本口径未扣除退款，净营收需再减 `refund_amount`。

**活跃用户（下单口径）**

- 定义：统计周期内至少产生一笔成交订单的去重用户数。
- 公式：`COUNT(DISTINCT user_orders.user_id)`
- 口径注意：成交活跃口径，不是 App 启动 DAU；不要把两者当作同义词。

### 3.2 转化效率

**CTR**

- 公式：`SUM(clicks) / SUM(impressions)`
- 口径注意：先汇总再相除，不能对每日 CTR 简单平均。

**下单转化率**

- 公式：`SUM(orders) / SUM(clicks)`
- 口径注意：支付口径，未扣退款。

**客单价（AOV）**

- 公式：`SUM(gmv) / SUM(orders)`
- 口径注意：受品类结构影响大，跨品类比较前需拆分。

### 3.3 用户价值

**人均 GMV（ARPU）**

- 公式：`SUM(orders.total_amount WHERE pay_status='success') / COUNT(DISTINCT experiment_assignments.user_id)`
- 口径注意：A/B 实验的分母是**全部随机分流用户（含未下单用户，GMV 记 0）**；若业务看板只看下单用户，必须标记为「下单用户 ARPU」，两者不可混用。

**复购率**

- 公式：`COUNT(user_id WHERE order_count >= 2) / COUNT(DISTINCT user_id)`
- 演示数据口径：7 天窗口。
- 口径注意：演示数据每位用户固定 10 单，复购率天然偏高。复购率不是留存率，不能互为别名。

**留存率**

- 公式：`COUNT(DISTINCT retained.user_id) / COUNT(DISTINCT cohort.user_id)`
- 口径注意：演示数据用 user_orders 近似回访行为，真实留存应基于 sessions / events。

**商家集中度（帕累托）**

- 公式：`SUM(top_20pct_shops.gmv) / SUM(all_shops.gmv)`
- 口径注意：商家数较少时，20% 分位取整方式会影响结果。

### 3.4 实验评估

**实验提升幅度（lift）**

- 公式：`(mean(treatment_gmv) - mean(control_gmv)) / mean(control_gmv)`
- 口径注意：均值按 `experiment_assignments` 的全部随机分流用户计算（含未下单用户）；必须同时看显著性、置信区间和护栏。

**实验 p 值**

- 公式：`2 × (1 - Φ(|z|))`，`z = diff / SE`
- 口径注意：p < 0.05 不代表效应大或业务有价值。

**SRM**

- 公式：`χ² = Σ(observed - expected)² / expected`，df = 1
- 判定：p < 0.001 视为分流异常，结论不可用。

### 3.5 质量与运营

**任务完成率**

- 公式：`completed / max(started, finished)`
- 口径注意：完成率 = 成功任务数 / 已进入终态的任务数；不再用 `max()` 掩盖 started/completed 不一致。

**SQL 执行成功率**

- 公式：`successful_sql_events / sql_executed_events`
- 口径注意：只统计确实生成 SQL 的请求；未命中规则、缺 key 等不计入分母。

**CSAT**

- 公式：`AVG(product_feedback.rating)`（1-5）
- 口径注意：主动反馈有选择偏差。

**报告生成成功率**

- 公式：`successful_reports / report_attempts`
- "成功"定义：结构完整且含数据依据，不只是接口 200。

---

## 4. 口径冲突的处理原则

1. **一个指标只保留一个认证口径**（status=certified）。
2. 新口径先以观察状态（watch）存在，验证后再认证。
3. 口径变更必须写清原因、影响范围、生效日期。
4. 报告与分析必须引用指标 key，不写死数字含义。
5. LLM 生成 SQL 前检索指标口径，减少"同名不同义"。

---

## 5. 在系统中的使用位置

| 位置 | 用途 |
|---|---|
| 指标中心页面 | 用户查口径、看负责人、看坑位 |
| RAG prompt | 生成 SQL 前注入定义与注意事项 |
| 分析工作台 | 展示当前主指标口径 |
| 智能报告 | 报告引用同一套定义 |
| 评测 | 指标口径完整性检查 |
