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
