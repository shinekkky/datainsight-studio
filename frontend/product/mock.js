/* 原型模式下的本地模拟数据。
   页面通过 /api/* 访问真实后端；如果后端不可用（例如直接用 file:// 打开
   这份原型），就退回这里的数据，保证四个核心页面仍可点击、可演示。
   所有数字均为合成演示数据，不构成真实业务结论。 */

(function () {
  const kpi = (key, label, value, baseline, format, deltaType, trend) => ({
    key, label, value, baseline,
    delta: value - baseline,
    delta_relative: baseline ? (value - baseline) / baseline : 0,
    delta_type: deltaType || "relative",
    format: format || "number",
    good_direction: "up",
    trend: (trend || []).map((v, i) => ({ date: `2026-09-${String(8 + i).padStart(2, "0")}`, value: v })),
  });

  const overview = {
    type: "overview",
    task_id: "AN-20260915-100000-A001",
    data_range: { start: "2026-09-08", end: "2026-09-14", days: 7, freshness: "2026-09-14" },
    current_period: { start: "2026-09-12", end: "2026-09-14", days: 3 },
    baseline_period: { start: "2026-09-09", end: "2026-09-11", days: 3 },
    kpis: [
      kpi("gmv", "GMV", 1227710, 1187060, "currency", "relative", [401180, 392350, 397220, 397490, 418820, 418290, 390600]),
      kpi("orders", "订单量", 10849, 10492, "number", "relative", [3548, 3469, 3506, 3517, 3705, 3697, 3447]),
      kpi("order_cvr", "下单转化率", 0.1040, 0.1040, "percent", "pp", [0.1040, 0.1040, 0.1039, 0.1041, 0.1041, 0.1040, 0.1039]),
      kpi("aov", "客单价", 113.16, 113.14, "currency", "relative", [113.07, 113.10, 113.30, 113.02, 113.04, 113.14, 113.32]),
    ],
    trend: [
      { date: "2026-09-08", gmv: 401180, orders: 3548, impressions: 315000, clicks: 34800, ctr: 0.1105, order_cvr: 0.1019, aov: 113.07 },
      { date: "2026-09-09", gmv: 392350, orders: 3469, impressions: 312000, clicks: 34400, ctr: 0.1103, order_cvr: 0.1008, aov: 113.10 },
      { date: "2026-09-10", gmv: 397220, orders: 3506, impressions: 310000, clicks: 34200, ctr: 0.1103, order_cvr: 0.1025, aov: 113.30 },
      { date: "2026-09-11", gmv: 397490, orders: 3517, impressions: 309000, clicks: 34100, ctr: 0.1104, order_cvr: 0.1031, aov: 113.02 },
      { date: "2026-09-12", gmv: 418820, orders: 3705, impressions: 312000, clicks: 34500, ctr: 0.1106, order_cvr: 0.1074, aov: 113.04 },
      { date: "2026-09-13", gmv: 418290, orders: 3697, impressions: 311000, clicks: 34400, ctr: 0.1106, order_cvr: 0.1075, aov: 113.14 },
      { date: "2026-09-14", gmv: 390600, orders: 3447, impressions: 307000, clicks: 33800, ctr: 0.1101, order_cvr: 0.1020, aov: 113.32 },
    ],
    top_city: { name: "上海", gmv: 384980, orders: 3401, share: 0.3136 },
    top_category: { name: "酒店", gmv: 462300, orders: 2488, share: 0.3766 },
    anomaly_preview: [
      { name: "北京", current: 311000, baseline: 299150, change: 11850, contribution_ratio: 0.2915 },
      { name: "广州", current: 273820, baseline: 263520, change: 10300, contribution_ratio: 0.2534 },
      { name: "上海", current: 384980, baseline: 375230, change: 9750, contribution_ratio: 0.2399 },
      { name: "天津", current: 257910, baseline: 249160, change: 8750, contribution_ratio: 0.2153 },
    ],
    insight: "最近 3 天 GMV 增长 ¥40,650（+3.4%）。主要拉动来自北京（+¥11,850）。",
    data_quality: {
      source: "合成演示数据",
      row_count: 112,
      last_updated: "2026-09-15T06:00:00",
      status: "delayed",
      status_label: "延迟",
      coverage: "2026-09-08 ~ 2026-09-14",
      refresh_cadence: "T+1（演示数据为静态快照）",
      note: "数据覆盖 2026-09-08 ~ 2026-09-14，按 T+1 预计刷新时间 2026-09-15 06:00；当前为静态演示数据，不会自动更新。",
    },
  };

  const anomaly = {
    type: "anomaly_diagnosis",
    task_id: "AN-20260915-095500-A002",
    metric: "gmv",
    metric_label: "GMV",
    current_period: { start: "2026-09-12", end: "2026-09-14", days: 3, total: 1227710 },
    baseline_period: { start: "2026-09-09", end: "2026-09-11", days: 3, total: 1187060 },
    change: { absolute: 40650, relative: 0.0342 },
    top_drivers: [
      { city: "上海", category: "美业", baseline: 73920, current: 78120, change: 4200, contribution_ratio: 0.1033 },
      { city: "北京", category: "餐饮", baseline: 69940, current: 73840, change: 3900, contribution_ratio: 0.0959 },
      { city: "广州", category: "餐饮", baseline: 63840, current: 67440, change: 3600, contribution_ratio: 0.0886 },
      { city: "北京", category: "美业", baseline: 58300, current: 61600, change: 3300, contribution_ratio: 0.0812 },
      { city: "上海", category: "酒店", baseline: 165310, current: 168360, change: 3050, contribution_ratio: 0.0750 },
      { city: "天津", category: "餐饮", baseline: 47520, current: 50220, change: 2700, contribution_ratio: 0.0664 },
      { city: "广州", category: "娱乐", baseline: 34100, current: 35800, change: 1700, contribution_ratio: 0.0418 },
      { city: "天津", category: "酒店", baseline: 104200, current: 105700, change: 1500, contribution_ratio: 0.0369 },
    ],
    evidence: "整体GMV增长 ¥40,650，主要来自：上海×美业 增 ¥4,200、北京×餐饮 增 ¥3,900、广州×餐饮 增 ¥3,600",
    answer: "最近周期 GMV 上升 ¥40,650（↑3.4%）。主要驱动维度：\n  - 上海·美业：拉动增长 ¥4,200\n  - 北京·餐饮：拉动增长 ¥3,900\n  - 广州·餐饮：拉动增长 ¥3,600",
    city_contributions: [
      { dim: "上海", current: 384980, baseline: 375230, change: 9750, contribution_ratio: 0.2399 },
      { dim: "北京", current: 311000, baseline: 299150, change: 11850, contribution_ratio: 0.2915 },
      { dim: "广州", current: 273820, baseline: 263520, change: 10300, contribution_ratio: 0.2534 },
      { dim: "天津", current: 257910, baseline: 249160, change: 8750, contribution_ratio: 0.2153 },
    ],
    category_contributions: [
      { dim: "酒店", current: 462300, baseline: 451200, change: 11100, contribution_ratio: 0.2731 },
      { dim: "餐饮", current: 301200, baseline: 289300, change: 11900, contribution_ratio: 0.2927 },
      { dim: "美业", current: 260400, baseline: 249900, change: 10500, contribution_ratio: 0.2583 },
      { dim: "娱乐", current: 203810, baseline: 196660, change: 7150, contribution_ratio: 0.1759 },
    ],
  };

  const funnel = {
    type: "funnel",
    task_id: "AN-20260915-095300-A003",
    window: { start: "2026-09-08", end: "2026-09-14", days: 7 },
    stages: [
      { key: "impressions", label: "曝光", value: 2166074, rate_from_prev: 1, rate_from_top: 1, drop_from_prev: 0 },
      { key: "clicks", label: "点击", value: 239309, rate_from_prev: 0.1105, rate_from_top: 0.1105, drop_from_prev: 0.8895 },
      { key: "orders", label: "下单", value: 24889, rate_from_prev: 0.104, rate_from_top: 0.0115, drop_from_prev: 0.896 },
    ],
    bottleneck: { key: "orders", label: "下单", rate_from_prev: 0.104, drop_from_prev: 0.896, hint: "下单环节转化率最低，是当前漏斗的主要损耗点。" },
    by_dimension: [
      { name: "上海", impressions: 585000, clicks: 66200, orders: 7010, ctr: 0.1132, order_cvr: 0.1059, order_rate: 0.012 },
      { name: "北京", impressions: 548000, clicks: 60100, orders: 6350, ctr: 0.1097, order_cvr: 0.1057, order_rate: 0.0116 },
      { name: "广州", impressions: 531000, clicks: 57900, orders: 6020, ctr: 0.109, order_cvr: 0.104, order_rate: 0.0113 },
      { name: "天津", impressions: 502074, clicks: 55109, orders: 5509, ctr: 0.1098, order_cvr: 0.1, order_rate: 0.011 },
    ],
    dimension: "city",
    answer: "最近 7 天曝光 2,166,074 → 点击 239,309（CTR 11.0%）→ 下单 24,889（点击转化 10.4%）。主要损耗在「下单」环节。",
  };

  const retention = {
    type: "retention",
    task_id: "AN-20260915-095200-A004",
    window: { start: "2026-09-08", end: "2026-09-14", days: 7 },
    total_users: 120,
    repurchase_rate: 1,
    repeat_users: 120,
    avg_orders_per_user: 10,
    avg_gmv_per_user: 1671,
    d1_retention: 0.7666,
    overall: [
      { day: 0, rate: 1, base_users: 120 }, { day: 1, rate: 0.7666, base_users: 120 },
      { day: 2, rate: 0.7416, base_users: 120 }, { day: 3, rate: 0.7666, base_users: 120 },
      { day: 4, rate: 0.8235, base_users: 119 }, { day: 5, rate: 0.7807, base_users: 114 },
      { day: 6, rate: 0.8172, base_users: 93 },
    ],
    cohorts: [
      { cohort: "2026-09-08", size: 93, retention: [1, 0.7634, 0.7204, 0.7419, 0.7957, 0.7849, 0.8172] },
      { cohort: "2026-09-09", size: 21, retention: [1, 0.7619, 0.8095, 0.8095, 0.9048, 0.7619, null] },
      { cohort: "2026-09-10", size: 5, retention: [1, 0.8, 0.8, 1, 1, null, null] },
      { cohort: "2026-09-11", size: 1, retention: [1, 1, 1, 1, null, null, null] },
    ],
    distribution: [
      { bucket: "1 单", users: 0, share: 0 }, { bucket: "2-3 单", users: 0, share: 0 },
      { bucket: "4-6 单", users: 0, share: 0 }, { bucket: "7 单及以上", users: 120, share: 1 },
    ],
    activity_distribution: [
      { bucket: "1-2 天", users: 0, share: 0 }, { bucket: "3-4 天", users: 13, share: 0.1083 },
      { bucket: "5 天", users: 47, share: 0.3917 }, { bucket: "6-7 天", users: 60, share: 0.5 },
    ],
    caveats: "演示数据每位用户固定 10 单，复购率天然偏高；真实业务需按自然周/月口径重算。",
    answer: "120 个下单用户中，120 人产生复购，复购率 100.0%；D1 回访率 76.7%，人均 10.0 单、¥1,671。",
  };

  const users = {
    task_id: "AN-20260915-095100-A005",
    type: "user_segmentation", method: "gmv_tier", total_users: 120, total_gmv: 200542,
    segments: [
      { tier: "高价值", user_count: 24, gmv: 49169, gmv_share: 0.2452, avg_gmv_per_user: 2049 },
      { tier: "中价值", user_count: 48, gmv: 82130, gmv_share: 0.4095, avg_gmv_per_user: 1711 },
      { tier: "低价值", user_count: 48, gmv: 69243, gmv_share: 0.3453, avg_gmv_per_user: 1443 },
    ],
    answer: "共 120 个用户，累计 GMV ¥200,542。高价值用户（前 20%）24 人，贡献 24.5% 的 GMV，人均 ¥2,049。",
  };

  const shops = {
    task_id: "AN-20260915-095000-A006",
    type: "shop_segmentation", total_shops: 24, total_gmv: 200542,
    top_shops: [
      { shop_name: "上海酒店1店", city: "上海", category: "酒店", gmv: 22140, gmv_share: 0.1104 },
      { shop_name: "北京酒店1店", city: "北京", category: "酒店", gmv: 20880, gmv_share: 0.1041 },
      { shop_name: "广州酒店1店", city: "广州", category: "酒店", gmv: 19220, gmv_share: 0.0958 },
      { shop_name: "天津酒店1店", city: "天津", category: "酒店", gmv: 18100, gmv_share: 0.0903 },
      { shop_name: "上海美业2店", city: "上海", category: "美业", gmv: 12640, gmv_share: 0.063 },
    ],
    pareto: { top_20pct_shop_share: 0.38 },
    answer: "共 24 家商家。前 5 家（约 20%）贡献了 38.0% 的 GMV，头部集中度一般。",
  };

  const experiment = {
    type: "ab_experiment",
    task_id: "AN-20260915-094900-A007",
    experiment: {
      id: "exp_checkout_uplift_2026_09",
      name: "结算页改版实验",
      hypothesis: "简化结算路径可降低下单摩擦，从而提升人均 GMV。",
      primary_metric: "人均 GMV",
      guardrail_metrics: ["人均订单数", "客单价"],
      design: "用户级 50/50 随机分流（含未下单用户）",
      start: "2026-09-08", end: "2026-09-14",
      owner: "增长实验组", status: "已完成", alpha: 0.05,
    },
    metric: "人均 GMV",
    sample: { total_users: 600, control_users: 294, treatment_users: 306, total_orders: 1200, no_order_users: 480, assignment_source: "experiment_assignments" },
    control: { user_count: 294, avg_gmv: 292.99, std: 695.51, total_gmv: 86138.72, avg_orders: 1.8571, avg_aov: 157.58 },
    treatment: { user_count: 306, avg_gmv: 363.2, std: 823.32, total_gmv: 111140, avg_orders: 2.1373, avg_aov: 169.69 },
    lift: { absolute: 70.21, relative: 0.2396 },
    confidence_interval: { level: 0.95, low: -51.57, high: 191.996, low_relative: -0.176, high_relative: 0.6553, excludes_zero: false },
    statistical_test: { method: "z-test（Welch t-test 大样本近似）", z: 1.13, p_value: 0.2585, significant: false, alpha: 0.05 },
    power: { alpha: 0.05, power: 0.8, mde_relative: 0.5938, note: "按当前样本量与方差，80% 把握能检测到约 59.4% 的相对变化。" },
    srm: { method: "卡方拟合优度检验（df=1）", control: 294, treatment: 306, observed_ratio: 0.49, expected_ratio: 0.5, chi_square: 0.24, p_value: 0.6242, pass: true, note: "分流比例正常。" },
    guardrails: [
      { key: "orders_per_user", label: "人均订单数", control: 1.8571, treatment: 2.1373, diff: 0.2801, relative: 0.1508, p_value: 0.4517, status: "通过", pass: true, level: "good" },
      { key: "aov", label: "客单价", control: 157.58, treatment: 169.69, diff: 12.11, relative: 0.0769, p_value: 0.0407, status: "通过", pass: true, level: "good" },
    ],
    decision: {
      status: "hold", label: "继续观测",
      summary: "主指标差异不显著，当前样本不足以支持全量决策。",
      rationale: ["主指标提升 +24.0%，p ≥ 0.05", "完整随机分流样本含未下单用户"],
      next_steps: ["延长实验周期或扩大样本", "复核指标口径与异常值", "评估是否值得继续投入"],
    },
    answer: "按完整随机分流样本（含 480 位未下单用户）计算，实验组人均 GMV ¥363，对照组 ¥293，变化 +24.0%。差异不显著（p=0.2585），暂不能下结论。决策建议：继续观测。",
  };

  const metricItems = [
    ["gmv", "GMV", "核心规模", "统计周期内所有成交订单的商品交易总额。", "SUM(daily_metrics.gmv)", "daily_metrics", "经营分析组", "certified", "不扣除退款与补贴；演示数据为合成数据。"],
    ["orders", "订单量", "核心规模", "统计周期内成交的订单笔数。", "SUM(daily_metrics.orders)", "daily_metrics", "经营分析组", "certified", "聚合表按城市 × 品类汇总。"],
    ["impressions", "曝光量", "核心规模", "内容或商品被展示给用户的次数。", "SUM(daily_metrics.impressions)", "daily_metrics", "流量运营组", "certified", "PV 口径，UV 另算。"],
    ["clicks", "点击量", "核心规模", "用户曝光后点击内容或商品的次数。", "SUM(daily_metrics.clicks)", "daily_metrics", "流量运营组", "certified", "点击后未下单也计入。"],
    ["ctr", "点击率（CTR）", "转化效率", "点击量占曝光量的比例。", "SUM(clicks) / SUM(impressions)", "daily_metrics（派生）", "流量运营组", "certified", "先汇总再相除，不能对每日 CTR 简单平均。"],
    ["order_cvr", "下单转化率", "转化效率", "订单量占点击量的比例。", "SUM(orders) / SUM(clicks)", "daily_metrics（派生）", "交易产品组", "certified", "支付口径，未扣退款。"],
    ["aov", "客单价（AOV）", "用户价值", "GMV 除以订单量。", "SUM(gmv) / SUM(orders)", "daily_metrics（派生）", "经营分析组", "certified", "受品类结构影响大。"],
    ["arpu", "人均 GMV", "用户价值", "GMV 除以实验分流全部用户数，A/B 核心主指标。", "SUM(orders.total_amount) / COUNT(DISTINCT experiment_assignments.user_id)", "experiment_assignments / orders", "增长实验组", "certified", "分母是全部随机分流用户（含未下单）。"],
    ["repurchase_rate", "复购率", "用户价值", "下单次数 ≥ 2 的用户占全部下单用户比例。", "COUNT(order_count >= 2) / COUNT(user_id)", "user_orders", "用户运营组", "watch", "演示数据每位用户固定 10 单，复购率偏高。"],
    ["active_users", "下单用户数", "核心规模", "至少产生一笔成交订单的去重用户数。", "COUNT(DISTINCT user_orders.user_id)", "user_orders", "用户运营组", "certified", "成交活跃口径，不是 App DAU。"],
    ["ab_lift", "实验提升幅度", "实验评估", "实验组主指标相对对照组的变化。", "(mean_treatment - mean_control) / mean_control", "user_orders / users", "增长实验组", "certified", "需同时看显著性、置信区间和护栏。"],
    ["ab_p_value", "实验 p 值", "实验评估", "原假设成立时观察到当前差异的概率。", "2 × (1 - Φ(|z|))", "user_orders / users（计算）", "增长实验组", "certified", "p<0.05 不代表业务价值。"],
    ["ab_srm", "样本比例失衡（SRM）", "实验评估", "实际分流是否符合设计比例。", "χ² = Σ(observed-expected)² / expected", "users / user_orders（计算）", "增长实验组", "certified", "p<0.001 视为分流异常。"],
    ["shop_pareto", "商家集中度", "用户价值", "前 20% 商家贡献的 GMV 占比。", "SUM(top_20pct.gmv) / SUM(all.gmv)", "user_orders / shops", "商家运营组", "watch", "商家数少时取整方式会影响结果。"],
    ["task_completion_rate", "任务完成率", "质量与运营", "成功完成的分析任务数 / 发起任务数。", "completed_tasks / started_tasks", "product_events", "产品团队", "watch", "演示环境事件量小。"],
    ["sql_execution_success_rate", "SQL 执行成功率", "质量与运营", "成功执行并返回结果的 SQL 次数 / 确实生成 SQL 的请求数。", "successful_sql_events / sql_executed_events", "product_events", "产品团队", "watch", "未命中规则/缺 key 的请求不计入分母。"],
    ["feedback_csat", "用户满意度（CSAT）", "质量与运营", "用户对回答/分析/报告的 1-5 分评分均值。", "AVG(product_feedback.rating)", "product_feedback", "产品团队", "watch", "主动反馈有选择偏差。"],
    ["report_success_rate", "报告生成成功率", "质量与运营", "成功生成且章节完整的报告占比。", "successful_reports / report_attempts", "product_events + reports", "产品团队", "watch", "成功 = 结构完整且含数据依据。"],
  ];
  const metricScenarios = {
    "核心规模": ["经营总览与趋势", "异动贡献度拆解", "多维对比"],
    "转化效率": ["转化漏斗", "异动诊断", "实验主指标与护栏评估"],
    "用户价值": ["留存复购", "用户/商家分层", "A/B 实验主指标"],
    "实验评估": ["A/B 实验有效性判断", "实验复盘报告"],
    "质量与运营": ["评测与质量看板", "产品迭代评估"],
  };
  const metricType = (key, category) => {
    if (category === "实验评估") return "统计指标";
    if (category === "质量与运营") return "运营指标";
    if (key === "ctr" || key === "order_cvr" || key === "repurchase_rate" || key === "shop_pareto") return "比率指标";
    if (key === "aov" || key === "arpu" || key === "ab_lift") return "派生指标";
    return "规模指标";
  };
  const metrics = metricItems.map(([key, name, category, definition, formula, source, owner, status, caveats]) => ({
    key, name, category, definition, formula, source, owner, status, caveats,
    aliases: [], grain: "日期 × 城市 × 品类", unit: key === "gmv" ? "元" : "",
    dimensions: ["date", "city", "category"], freshness: "T+1",
    metric_type: metricType(key, category),
    period: category === "实验评估" ? "实验周期（结束后 T+1）" : "日（演示数据窗口 7 天）",
    version: "V1.0",
    updated_at: "2026-11-24",
    scenarios: metricScenarios[category] || [],
    change_history: [{ version: "V1.0", date: "2026-11-24", change: "纳入指标中心：统一名称、公式、数据源与口径注意事项，并接入问答 RAG、报告与评测。", owner }],
  }));

  const reportDetail = {
    id: 1,
    task_id: "AN-20261124-110900",
    title: "经营周报（2026-09-08 ~ 2026-09-14）",
    report_type: "weekly",
    report_type_label: "经营周报",
    period: { start: "2026-09-08", end: "2026-09-14", days: 7 },
    metric: "gmv",
    metric_label: "GMV",
    summary: "最近 3 天 GMV 增长 ¥40,650（+3.4%）。主要拉动来自北京（+¥11,850）。整体GMV增长 ¥40,650，主要来自：上海×美业 增 ¥4,200、北京×餐饮 增 ¥3,900、广州×餐饮 增 ¥3,600。转化漏斗的主要损耗在「下单」环节。实验结论：建议全量。",
    sections: [
      { id: "summary", title: "核心结论", kind: "text", body: "最近 3 天 GMV 增长 ¥40,650（+3.4%）。主要拉动来自北京（+¥11,850）。整体GMV增长 ¥40,650，主要来自：上海×美业 增 ¥4,200、北京×餐饮 增 ¥3,900、广州×餐饮 增 ¥3,600。转化漏斗的主要损耗在「下单」环节。实验结论：建议全量。" },
      { id: "kpis", title: "核心指标", kind: "kpis", data: { items: overview.kpis, current_period: overview.current_period, baseline_period: overview.baseline_period, trend: overview.trend } },
      { id: "anomaly", title: "异动归因", kind: "anomaly", data: { metric_label: "GMV", change: anomaly.change, current_period: anomaly.current_period, baseline_period: anomaly.baseline_period, top_drivers: anomaly.top_drivers, evidence: anomaly.evidence, city_contributions: anomaly.city_contributions, category_contributions: anomaly.category_contributions, cross_contributions: [] } },
      { id: "funnel", title: "转化漏斗", kind: "funnel", data: funnel },
      { id: "retention", title: "用户复购与留存", kind: "retention", data: retention },
      { id: "segments", title: "用户与商家分层", kind: "segments", data: { user: users, shop: shops } },
      { id: "experiment", title: "实验评估", kind: "experiment", data: experiment },
      { id: "recommendations", title: "行动建议", kind: "recommendations", data: { items: [
        { priority: "P0", action: "按灰度节奏放量实验方案，并持续监控护栏指标。", evidence: "主指标提升 +7.0%，p=0.0154，护栏通过。" },
        { priority: "P1", action: "复盘 上海×美业 的增长动作，判断是否可复制到其他城市/品类。", evidence: "该维度贡献变化 +¥4,200，是本期最大增长来源。" },
        { priority: "P1", action: "优先优化「下单」环节的转化体验，并做单变量实验验证。", evidence: "下单环节转化率 10.4%，是漏斗最大损耗点。" },
        { priority: "P2", action: "在真实业务数据上重算复购与留存口径。", evidence: "当前 user_orders 为合成演示数据，每位用户固定 10 单。" },
      ] } },
      { id: "caveats", title: "数据说明与边界", kind: "text", body: "本报告基于本地生活平台的合成演示数据生成，用于展示产品功能与评测方法；所有数值、提升幅度和结论均不代表真实企业业务表现。SQL 执行层只允许只读 SELECT，分析结论由规则化计算产生，可追溯到具体指标与查询。" },
    ],
    markdown: "# 经营周报（2026-09-08 ~ 2026-09-14）\n\n> 演示报告。真实报告由后端规则化分析生成，可在启动后端后导出完整 Markdown。\n",
    meta: {
      report_no: "RPT-20261124-110900",
      task_id: "AN-20261124-110900",
      generated_at: new Date().toISOString(),
      period: { start: "2026-09-08", end: "2026-09-14", days: 7 },
      data_updated_at: "2026-09-15T06:00:00",
      data_status: "delayed",
      metric_version: "V1.0",
      data_source: "合成演示数据（daily_metrics / user_orders / users / shops）",
      engine: "规则化分析（BusinessOpsAgent）",
      disclaimer: "本报告为项目演示与评测材料，不代表真实业务提升。",
    },
    status: "complete",
    created_at: new Date().toISOString(),
  };

  const evalRuns = [
    { id: 3, label: "分析一致性 + 产品指标校验", mode: "product", model: null, num_cases: 10, passed: 10, accuracy: 1, total_latency_ms: 26.1, est_cost_usd: 0, created_at: "2026-09-15T10:00:00" },
    { id: 2, label: "v1 手写 SQL", mode: "v1", model: null, num_cases: 16, passed: 16, accuracy: 1, total_latency_ms: 38.2, est_cost_usd: 0, created_at: "2026-09-15T09:58:00" },
    { id: 1, label: "v2 LLM（演示模型）", mode: "llm", model: "demo-model", num_cases: 16, passed: 15, accuracy: 0.9375, total_latency_ms: 21800, est_cost_usd: 0.42, created_at: "2026-09-15T09:50:00" },
  ];

  const productMetrics = {
    window_days: 30,
    has_data: true,
    task_completion_rate: 0.92,
    tasks: { started: 25, completed: 23, failed: 2, finished: 25 },
    avg_task_duration_ms: 1840,
    sql_execution_success_rate: 0.96,
    sql_executions: { attempts: 25, success: 24, failed: 1 },
    feature_usage: [
      { module: "ask", tasks: 9 }, { module: "analysis", tasks: 6 },
      { module: "experiment", tasks: 4 }, { module: "reports", tasks: 3 }, { module: "metrics", tasks: 1 },
    ],
    report_success_rate: 0.86,
    report_attempts: 7,
    report_success: 6,
    feedback_count: 8,
    csat: 4.4,
    helpful_rate: 0.875,
    feedback_by_target: [{ target_type: "answer", count: 5, avg_rating: 4.4 }, { target_type: "report", count: 3, avg_rating: 4.3 }],
    daily_tasks: [
      { date: "2026-09-12", started: 5, completed: 5, failed: 0 },
      { date: "2026-09-13", started: 7, completed: 6, failed: 1 },
      { date: "2026-09-14", started: 6, completed: 6, failed: 0 },
      { date: "2026-09-15", started: 7, completed: 6, failed: 1 },
    ],
    recent_feedback: [
      { id: 3, target_type: "answer", rating: 5, helpful: 1, comment: "结论直接，能追到 SQL。", created_at: "2026-09-15T10:12:00" },
      { id: 2, target_type: "report", rating: 4, helpful: 1, comment: "报告结构清晰，建议再短一点。", created_at: "2026-09-15T10:05:00" },
      { id: 1, target_type: "analysis", rating: 4, helpful: 1, comment: "漏斗定位有用。", created_at: "2026-09-14T17:22:00" },
    ],
    notes: ["演示环境事件量小，指标仅用于验证埋点链路与口径，不代表真实用户表现。"],
  };

  const history = [
    { id: 5, task_id: "AN-20261124-110900", kind: "report", mode: "report", question: null, metric: "gmv", answer: "经营周报（2026-09-08 ~ 2026-09-14）", created_at: "2026-09-15T10:00:00" },
    { id: 4, task_id: "AN-20260915-095800-A009", kind: "sql_query", mode: "v1", question: "最近天津哪个品类的 GMV 最高？", answer: "天津 GMV 最高的品类是「酒店」…", created_at: "2026-09-15T09:58:00" },
    { id: 3, task_id: "AN-20260915-095500-A002", kind: "anomaly", mode: "business", question: null, metric: "gmv", answer: "最近周期 GMV 上升 ¥40,650（↑3.4%）…", created_at: "2026-09-15T09:55:00" },
    { id: 2, task_id: "AN-20260915-094900-A007", kind: "ab_experiment", mode: "business", question: null, metric: null, answer: "实验组人均 GMV ¥1,728，对照组 ¥1,615…", created_at: "2026-09-15T09:50:00" },
    { id: 1, task_id: "AN-20260915-095100-A005", kind: "segmentation", mode: "business", question: null, metric: "users", answer: "共 120 个用户，高价值用户贡献 24.5% GMV。", created_at: "2026-09-15T09:45:00" },
  ];

  const tables = [
    { table_name: "daily_metrics", display_name: "本地生活每日指标", source: "builtin", row_count: 112, columns: [{ name: "date", type: "TEXT" }, { name: "city", type: "TEXT" }, { name: "category", type: "TEXT" }, { name: "impressions", type: "INTEGER" }, { name: "clicks", type: "INTEGER" }, { name: "orders", type: "INTEGER" }, { name: "gmv", type: "REAL" }] },
    { table_name: "users", display_name: "用户", source: "builtin", row_count: 120, columns: [{ name: "user_id", type: "TEXT" }, { name: "city", type: "TEXT" }, { name: "experiment_group", type: "TEXT" }] },
    { table_name: "shops", display_name: "商家", source: "builtin", row_count: 24, columns: [{ name: "shop_id", type: "TEXT" }, { name: "shop_name", type: "TEXT" }, { name: "city", type: "TEXT" }, { name: "category", type: "TEXT" }] },
    { table_name: "user_orders", display_name: "用户订单明细", source: "builtin", row_count: 1200, columns: [{ name: "order_id", type: "INTEGER" }, { name: "user_id", type: "TEXT" }, { name: "shop_id", type: "TEXT" }, { name: "city", type: "TEXT" }, { name: "category", type: "TEXT" }, { name: "order_date", type: "TEXT" }, { name: "gmv", type: "REAL" }] },
  ];

  const tasks = [
    { task_id: "AN-20261124-110900", kind: "report", module: "report", mode: "report", status: "success", history_id: 5, report_id: 1, created_at: "2026-09-15T10:00:00", duration_ms: 1820.4, result: { report_id: 1, title: reportDetail.title } },
    { task_id: "AN-20260915-095800-A009", kind: "sql_query", module: "ask", mode: "v1", status: "success", history_id: 4, report_id: null, created_at: "2026-09-15T09:58:00", duration_ms: 12.6 },
    { task_id: "AN-20260915-095500-A002", kind: "anomaly", module: "analysis", mode: "business", status: "success", history_id: 3, report_id: null, created_at: "2026-09-15T09:55:00", duration_ms: 8.1 },
    { task_id: "AN-20260915-094900-A007", kind: "ab_experiment", module: "analysis", mode: "business", status: "success", history_id: 2, report_id: null, created_at: "2026-09-15T09:50:00", duration_ms: 6.4 },
    { task_id: "AN-20260915-095100-A005", kind: "segmentation", module: "analysis", mode: "business", status: "success", history_id: 1, report_id: null, created_at: "2026-09-15T09:45:00", duration_ms: 5.2 },
  ];

  // ---- 执行 Trace（与后端 /api/traces 结构一致） ----
  const traceDetails = [
    {
      trace_id: "trace_20260915_095812_A1B2",
      task_id: tasks[1].task_id,
      user_query: "哪个城市的 GMV 最高？",
      status: "success",
      model: "demo-model",
      started_at: "2026-09-15T09:58:12.100",
      finished_at: "2026-09-15T09:58:14.380",
      total_duration_ms: 2140.0,
      total_tokens: 1560,
      total_cost: null,
      evidence_total: 1,
      evidence_verified: 1,
      final_report: "上海 GMV 最高，为 ¥355,200。",
      error_message: null,
      created_at: "2026-09-15T09:58:14",
      meta: {
        kind: "sql_query",
        module: "ask",
        claims: [
          {
            claim_id: "CL-001",
            claim: "上海 GMV 最高，为 355200。",
            evidence_ids: ["EV-001"],
            verified: true,
            reasons: [],
          },
        ],
      },
      steps: [
        { step_id: 1, step_index: 0, step_name: "intent", status: "success", input_summary: "哪个城市的 GMV 最高？", output_summary: "命中指标口径：gmv", duration_ms: 3.1, retry_count: 0, error_message: null },
        { step_id: 2, step_index: 1, step_name: "schema_retrieval", status: "success", input_summary: "哪个城市的 GMV 最高？", output_summary: "检索上下文 812 字符", duration_ms: 1.8, retry_count: 0, error_message: null },
        { step_id: 3, step_index: 2, step_name: "llm_call", status: "success", input_summary: "第 1 轮", output_summary: "stop_reason=tool_use，tokens in/out=780/120", duration_ms: 902.0, retry_count: 0, error_message: null },
        { step_id: 4, step_index: 3, step_name: "sql_generation", status: "success", input_summary: "LLM tool_use", output_summary: "SELECT city, SUM(gmv) AS gmv FROM daily_metrics GROUP BY city ORDER BY gmv DESC", duration_ms: 0.2, retry_count: 0, error_message: null },
        { step_id: 5, step_index: 4, step_name: "sql_validation", status: "success", input_summary: "SELECT city, SUM(gmv) ...", output_summary: "通过；1 条范围建议", duration_ms: 1.4, retry_count: 0, error_message: null },
        { step_id: 6, step_index: 5, step_name: "sql_execution", status: "success", input_summary: "SELECT city, SUM(gmv) ...", output_summary: "4 行，8.6ms，truncated=False", duration_ms: 8.6, retry_count: 0, error_message: null },
        { step_id: 7, step_index: 6, step_name: "result_validation", status: "success", input_summary: "4 行结果", output_summary: "passed=True，errors=0，warnings=0", duration_ms: 0.4, retry_count: 0, error_message: null },
        { step_id: 8, step_index: 7, step_name: "llm_call", status: "success", input_summary: "第 2 轮", output_summary: "stop_reason=end_turn，tokens in/out=560/100", duration_ms: 1180.0, retry_count: 0, error_message: null },
        { step_id: 9, step_index: 8, step_name: "conclusion", status: "success", input_summary: "第 2 轮模型输出", output_summary: "上海 GMV 最高，为 ¥355,200。", duration_ms: 0.3, retry_count: 0, error_message: null },
        { step_id: 10, step_index: 9, step_name: "evidence_validation", status: "success", input_summary: "1 条查询证据", output_summary: "conclusion 1 条，verified 1 条，unverified 0 条", duration_ms: 2.2, retry_count: 0, error_message: null },
      ],
      evidence: [
        {
          evidence_id: "EV-001",
          trace_id: "trace_20260915_095812_A1B2",
          step_id: 6,
          evidence_type: "sql_result",
          source_query: "SELECT city, SUM(gmv) AS gmv FROM daily_metrics GROUP BY city ORDER BY gmv DESC",
          result_summary: "返回 4 行",
          observed_value: null,
          baseline_value: null,
          verification_status: "verified",
          created_at: "2026-09-15T09:58:14",
        },
      ],
    },
    {
      trace_id: "trace_20260915_095500_A002",
      task_id: tasks[2].task_id,
      user_query: "最近 3 天 GMV 为什么变化？",
      status: "success",
      model: null,
      started_at: "2026-09-15T09:55:00.200",
      finished_at: "2026-09-15T09:55:00.213",
      total_duration_ms: 13.0,
      total_tokens: null,
      total_cost: null,
      evidence_total: 0,
      evidence_verified: null,
      final_report: "GMV 当前周期合计 ¥1,227,710，变化 +¥40,650。",
      error_message: null,
      created_at: "2026-09-15T09:55:00",
      meta: { kind: "anomaly", module: "analysis", claims: [] },
      steps: [
        { step_id: 11, step_index: 0, step_name: "analysis_execution", status: "success", input_summary: "kind=anomaly, metric=gmv", output_summary: "GMV 当前周期合计 ¥1,227,710，变化 +¥40,650。", duration_ms: 12.4, retry_count: 0, error_message: null },
        { step_id: 12, step_index: 1, step_name: "result_validation", status: "success", input_summary: "kind=anomaly", output_summary: "passed=True，errors=0，warnings=0", duration_ms: 0.6, retry_count: 0, error_message: null },
      ],
      evidence: [],
    },
    {
      trace_id: "trace_20260915_094920_F009",
      task_id: "AN-20260915-094920-F009",
      user_query: "按地区看漏斗",
      status: "failed",
      model: null,
      started_at: "2026-09-15T09:49:20.100",
      finished_at: "2026-09-15T09:49:20.104",
      total_duration_ms: 4.1,
      total_tokens: null,
      total_cost: null,
      evidence_total: 0,
      evidence_verified: null,
      final_report: null,
      error_message: "dimension 只能是 city / category / 空",
      created_at: "2026-09-15T09:49:20",
      meta: { kind: "funnel", module: "analysis", claims: [] },
      steps: [
        { step_id: 13, step_index: 0, step_name: "analysis_execution", status: "failed", input_summary: "kind=funnel, dimension=region", output_summary: "", duration_ms: 4.1, retry_count: 0, error_message: "dimension 只能是 city / category / 空" },
      ],
      evidence: [],
    },
  ];
  const traces = traceDetails.map((t) => ({
    trace_id: t.trace_id,
    task_id: t.task_id,
    user_query: t.user_query,
    status: t.status,
    model: t.model,
    started_at: t.started_at,
    finished_at: t.finished_at,
    total_duration_ms: t.total_duration_ms,
    total_tokens: t.total_tokens,
    total_cost: t.total_cost,
    evidence_total: t.evidence_total,
    evidence_verified: t.evidence_verified,
    final_report: t.final_report,
    error_message: t.error_message,
    created_at: t.created_at,
  }));
  const traceSummary = {
    window_days: 7,
    total: traces.length,
    success: 2,
    failed: 1,
    success_rate: 0.6667,
    avg_duration_ms: 719.0,
    total_tokens: 1560,
    avg_tokens: 1560,
    failed_nodes: [{ step_name: "analysis_execution", n: 1 }],
  };

  const benchmark = {
    name: "DataInsight Studio Benchmark 60",
    num_cases: 60,
    categories: [
      { name: "基础指标查询", count: 10 },
      { name: "多表关联分析", count: 10 },
      { name: "时间趋势分析", count: 10 },
      { name: "异常归因", count: 10 },
      { name: "用户行为分析", count: 10 },
      { name: "复杂业务问题", count: 10 },
    ],
  };

  window.MOCK = {
    overview, anomaly, funnel, retention, users, shops, experiment, metrics, report: reportDetail,
    evalRuns, productMetrics, history, tasks, tables,
    feedback: productMetrics.recent_feedback,
    traces, traceSummary, benchmark,
  };

  // 路径 → mock 的简单映射，供 apiOrMock 使用
  window.mockFor = function (path) {
    if (path.startsWith("/api/traces/")) {
      const id = path.split("/api/traces/")[1].split("?")[0];
      return traceDetails.find((t) => t.trace_id === id) || traceDetails[0];
    }
    if (path.startsWith("/api/traces")) return { traces, summary: traceSummary };
    if (path.startsWith("/api/tasks/")) {
      const id = path.split("/api/tasks/")[1];
      return tasks.find((t) => t.task_id === id) || tasks[0];
    }
    if (path.startsWith("/api/tasks")) return { tasks };
    if (path.startsWith("/api/business/overview")) return overview;
    if (path.startsWith("/api/business/anomaly")) return anomaly;
    if (path.startsWith("/api/business/funnel")) return funnel;
    if (path.startsWith("/api/business/retention")) return retention;
    if (path.startsWith("/api/business/dimension")) {
      const byCategory = path.includes("dimension=category");
      return {
        task_id: "AN-20260915-095400-A008", type: "dimension_analysis", metric: "gmv", metric_label: "GMV",
        dimension: byCategory ? "category" : "city",
        current_period: anomaly.current_period, baseline_period: anomaly.baseline_period,
        total_current: 1227710, total_change: 40650,
        rows: (byCategory ? anomaly.category_contributions : anomaly.city_contributions).map((c, i) => ({
          name: c.dim, current: c.current, baseline: c.baseline, change: c.change,
          share: c.current / 1227710, contribution_ratio: c.contribution_ratio,
          change_relative: c.change / c.baseline, rank: i + 1,
        })),
        answer: "GMV 当前周期合计 ¥1,227,710，变化 +¥40,650。",
      };
    }
    if (path.startsWith("/api/business/segments/users")) return users;
    if (path.startsWith("/api/business/segments/shops")) return shops;
    if (path.startsWith("/api/business/experiment")) return experiment;
    if (path.startsWith("/api/metrics/")) {
      const key = path.split("/api/metrics/")[1];
      return metrics.find((m) => m.key === key) || null;
    }
    if (path.startsWith("/api/metrics")) return { metrics, categories: ["核心规模", "转化效率", "用户价值", "实验评估", "质量与运营"], summary: { total: metrics.length, certified: 13, watch: 3 } };
    if (path.startsWith("/api/reports/generate") || path.startsWith("/api/reports/1")) return reportDetail;
    if (path.startsWith("/api/reports")) return { reports: [{ id: 1, title: reportDetail.title, report_type: "weekly", period_start: "2026-09-08", period_end: "2026-09-14", summary: reportDetail.summary, created_at: new Date().toISOString() }] };
    if (path.startsWith("/api/product/metrics")) return productMetrics;
    if (path.startsWith("/api/product/feedback")) return { feedback: productMetrics.recent_feedback };
    if (path.startsWith("/api/eval/runs")) return { comparisons: [], runs: evalRuns, comparison: [{ mode: "product", model: null, run_count: 1, avg_accuracy: 1, avg_latency_ms: 26, total_input_tokens: 0, total_output_tokens: 0, total_cost_usd: 0 }, { mode: "v1", model: null, run_count: 1, avg_accuracy: 1, avg_latency_ms: 38, total_input_tokens: 0, total_output_tokens: 0, total_cost_usd: 0 }, { mode: "llm", model: "demo-model", run_count: 1, avg_accuracy: 0.9375, avg_latency_ms: 21800, total_input_tokens: 12000, total_output_tokens: 2400, total_cost_usd: 0.42 }] };
    if (path.startsWith("/api/analysis/history")) return { history };
    if (path.startsWith("/api/data/tables")) return { tables };
    if (path.startsWith("/api/data/schema")) {
      const name = path.includes("table=") ? decodeURIComponent(path.split("table=")[1]) : "daily_metrics";
      const t = tables.find((x) => x.table_name === name);
      return { table: name, columns: t ? t.columns : [] };
    }
    if (path.startsWith("/api/sql-agent/query")) {
      const q = decodeURIComponent((path.split("question=")[1] || "").replace(/\+/g, " "));
      if (!q || /GMV\s*怎么样|订单.*怎么样/.test(q)) {
        return {
          question: q, mode: "v1", status: "needs_clarification",
          missing: ["时间范围", "城市/品类", "分析维度"],
          suggestions: ["最近 7 天各城市 GMV 排名？", "最近天津哪个品类的 GMV 最高？", "各城市订单量与转化率对比"],
          rows: [], answer: "这个问题还缺一些信息：时间范围、城市/品类、分析维度。补全后我才能生成可靠的查询，而不是猜一个范围。",
          error: null,
        };
      }
      if (/去年|2025|2024/.test(q)) {
        return {
          question: q, mode: "v1", status: "insufficient_data", missing: [],
          suggestions: ["放宽时间范围", "换一个城市或品类"],
          rows: [], answer: "当前演示数据只覆盖 2026-09-08 ~ 2026-09-14，无法支持去年的分析。",
          error: null,
        };
      }
      return {
        question: q || "最近天津哪个品类的 GMV 最高？", mode: "v1", status: "ok", missing: [], suggestions: [], intent: "top_category_by_gmv",
        sql: "SELECT category, SUM(gmv) AS total_gmv\nFROM daily_metrics\nWHERE city = ?\nGROUP BY category\nORDER BY total_gmv DESC",
        params: ["天津"], rows: [{ category: "酒店", total_gmv: 118420 }, { category: "餐饮", total_gmv: 64320 }, { category: "美业", total_gmv: 50210 }, { category: "娱乐", total_gmv: 28740 }],
        truncated: false, steps: [], answer: "在最近这段时间，天津 GMV 最高的品类是「酒店」，合计 GMV 为 ¥118,420.00。",
        error: null,
      };
    }
    return null;
  };
})();
