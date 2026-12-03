from __future__ import annotations

import json
import random
import sqlite3
from datetime import date, datetime, timedelta

from backend.database.connection import get_connection
from backend.experiments.randomization import assign_variant

"""统一业务底座的确定性演示数据（90 天行为 + 交易事实）。

设计要点——三层事实必须**真的**是三层，否则「点击支付 ≠ 支付成功」只是口号：

- `events`   客户端行为事实。用户在 App 里的每一次动作，包括 add_cart、
              order_submit、pay_click、pay_success。
- `orders`   服务端订单事实。只有真正落库的订单才有行。
- `payments` 资金流水事实。支付成功与否只由 payments.pay_status 说了算。

数据里刻意埋了三种「不一致」，用来验证上层分析有没有偷懒：

1. **支付失败**：12 位买家各有一笔支付失败的订单（订单存在、pay_click 事件存在、
   但没有成功支付流水）。→ 漏斗的「支付成功」环节必须读 payments，
   读 events 会多算；GMV 口径只算成功支付，读 orders 的全部金额会多算。
2. **客户端误报**：其中 2 笔失败支付还上报了 pay_success 事件。→ 事件不是真相，
   数据质量检查必须能把它揪出来。
3. **未成单**：480 位只逛不买的用户会走到 add_cart 但不 order_submit，
   → 漏斗在 add_cart → order_submit 处有真实损耗。

窗口：2026-07-17 ~ 2026-09-14（90 天），末日与 daily_metrics 的最后一天对齐，
保证「最近 7 天」在两层数据里指的是同一段时间。

所有随机数都走固定种子，任何人重跑得到同一份数据。
"""

SEED = 20260901
WINDOW_DAYS = 90
END_DATE = date(2026, 9, 14)
START_DATE = END_DATE - timedelta(days=WINDOW_DAYS - 1)

CITIES = ("天津", "北京", "上海", "广州")
CATEGORIES = ("餐饮", "酒店", "美业", "娱乐")
BASE_PRICE = {"餐饮": 80.0, "酒店": 250.0, "美业": 150.0, "娱乐": 120.0}
CHANNELS = ("organic", "ads", "search", "social", "referral")
DEVICES = ("iOS", "Android", "H5", "mini_program")
USER_LEVELS = ("normal", "silver", "gold")

# 买家（老库口径：120 位，各 10 笔成交）+ 浏览型用户（只逛不买）
BUYER_COUNT = 120
BROWSER_COUNT = 480
TOTAL_USERS = BUYER_COUNT + BROWSER_COUNT

# 买家除老库的 10 笔之外，再补 4 笔更早的历史订单，让 cohort 有回看空间
HISTORY_ORDERS_PER_BUYER = 4

# 支付失败订单：每组 6 位买家各 1 笔，保证两组「成功订单数」完全一致
FAILED_PAYMENT_USERS_PER_GROUP = 6
# 其中 2 笔额外上报 pay_success 事件（客户端误报），用于数据质量检查
MISREPORT_PAYMENT_COUNT = 2

BUSINESS_EXPERIMENT_ID = "exp_checkout_uplift_2026_09"
EXPERIMENT_SALT = "di-biz-v1"
VARIANTS = (("control", 0.5), ("treatment", 0.5))
TREATMENT_LIFT = 1.08  # treatment 组客单价高约 8%，用于演示显著差异


# --------------------------------------------------------------------------
# 时间与工具
# --------------------------------------------------------------------------

def date_of(index: int) -> date:
    return START_DATE + timedelta(days=index)


def iso(day: date, hour: int, minute: int, second: int = 0) -> str:
    return f"{day.isoformat()}T{hour:02d}:{minute:02d}:{second:02d}"


def _daily(date_str: str) -> str:
    return f"{date_str}T00:00:00"


# --------------------------------------------------------------------------
# 维度数据
# --------------------------------------------------------------------------

def _shops() -> list[tuple]:
    """24 家商家：每城市 6 家，品类轮转。沿用老库 id 与命名。"""
    shops = []
    idx = 0
    for city in CITIES:
        for i in range(6):
            idx += 1
            category = CATEGORIES[i % len(CATEGORIES)]
            shops.append((f"s{idx:03d}", f"{city}{category}{i + 1}店", city, category))
    return shops


def _products(shops: list[tuple]) -> list[tuple]:
    """每个商家 3 个团购/到店 SKU，标价围绕品类基准价浮动。"""
    rng = random.Random(SEED + 1)
    products = []
    for shop_id, shop_name, city, category in shops:
        for k in range(3):
            product_id = f"P{shop_id[1:]}{k + 1:02d}"
            list_price = round(BASE_PRICE[category] * rng.uniform(0.8, 1.2), 2)
            products.append(
                (
                    product_id,
                    shop_id,
                    f"{shop_name}·套餐{k + 1}",
                    category,
                    city,
                    list_price,
                    "active",
                    _daily(START_DATE.isoformat()),
                )
            )
    return products


def _users() -> list[dict]:
    """600 位用户：120 位买家（含老库 1200 笔成交口径）+ 480 位只逛不买。"""
    rng = random.Random(SEED + 2)
    users: list[dict] = []
    for i in range(TOTAL_USERS):
        user_id = f"u{i + 1:04d}"
        city = CITIES[i % len(CITIES)]
        # 买家集中在窗口早期注册（与老库 7 天成交窗口衔接），
        # 浏览型用户注册更晚 —— cohort 才有层次，活跃/留存曲线才有形状
        register_idx = rng.randint(0, 12) if i < BUYER_COUNT else rng.randint(0, 60)
        kind = "buyer" if i < BUYER_COUNT else "browser"
        group = assign_variant(
            user_id, BUSINESS_EXPERIMENT_ID, dict(VARIANTS), salt=EXPERIMENT_SALT
        )
        users.append(
            {
                "user_id": user_id,
                "city": city,
                "experiment_group": group,
                "register_time": iso(
                    date_of(register_idx), rng.randint(8, 22), rng.randint(0, 59)
                ),
                "channel": CHANNELS[rng.randrange(len(CHANNELS))],
                "user_level": USER_LEVELS[rng.randrange(len(USER_LEVELS))],
                "status": "active",
                "kind": kind,
                "register_idx": register_idx,
            }
        )
    return users


# --------------------------------------------------------------------------
# 交易事实：订单 → 明细 → 支付
# --------------------------------------------------------------------------

def _make_order(
    order_id: str,
    user: dict,
    shop_id: str,
    category: str,
    order_date: date,
    hour: int,
    minute: int,
    amount: float,
    pay_status: str,
    source: str,
) -> dict:
    return {
        "order_id": order_id,
        "user_id": user["user_id"],
        "shop_id": shop_id,
        "order_date": order_date.isoformat(),
        "order_time": iso(order_date, hour, minute),
        "order_status": "completed" if pay_status == "success" else "cancelled",
        "pay_status": pay_status,
        "total_amount": amount,
        "refund_amount": 0.0,
        "city": user["city"],
        "category": category,
        "channel": user["channel"],
        "source": source,
        "variant": user["experiment_group"],
    }


class _OrderIdSeq:
    """共享订单号计数器：三类订单（老库 / 历史 / 失败）共用一个序列，
    避免各自从 1 起号导致 ID 冲突、INSERT OR REPLACE 互相覆盖。"""

    def __init__(self) -> None:
        self.n = 0

    def next(self) -> str:
        self.n += 1
        return f"ORD{self.n:06d}"


def _legacy_orders(
    users: list[dict], shops: list[tuple], seq: _OrderIdSeq
) -> list[dict]:
    """老库口径的成交：120 位买家 × 10 笔，集中在最近 7 天。

    数值口径与老 seed_business 一致（品类基准价 × 0.7~1.3，treatment ×1.08），
    保证经营分析与 A/B 实验的结论保持稳定。
    """
    rng = random.Random(SEED + 3)
    city_shops: dict[str, list[tuple[str, str]]] = {}
    for sid, _, scity, scat in shops:
        city_shops.setdefault(scity, []).append((sid, scat))

    dates = [f"2026-09-{d:02d}" for d in range(8, 15)]
    orders: list[dict] = []
    for user in users:
        if user["kind"] != "buyer":
            continue
        for _ in range(10):
            shop_id, category = rng.choice(city_shops[user["city"]])
            amount = round(
                BASE_PRICE[category]
                * rng.uniform(0.7, 1.3)
                * (TREATMENT_LIFT if user["experiment_group"] == "treatment" else 1.0),
                2,
            )
            order_date = date.fromisoformat(rng.choice(dates))
            orders.append(
                _make_order(
                    seq.next(),
                    user,
                    shop_id,
                    category,
                    order_date,
                    rng.randint(8, 23),
                    rng.randint(0, 59),
                    amount,
                    "success",
                    "legacy",
                )
            )
    return orders


def _history_orders(
    users: list[dict], shops: list[tuple], seq: _OrderIdSeq
) -> list[dict]:
    """买家更早的历史订单：让 90 天窗口内的订单与 cohort 都能回看。"""
    rng = random.Random(SEED + 4)
    city_shops: dict[str, list[tuple[str, str]]] = {}
    for sid, _, scity, scat in shops:
        city_shops.setdefault(scity, []).append((sid, scat))

    orders: list[dict] = []
    for user in users:
        if user["kind"] != "buyer":
            continue
        used_days: set[int] = set()
        for _ in range(HISTORY_ORDERS_PER_BUYER):
            idx = rng.randint(user["register_idx"], WINDOW_DAYS - 8)
            while idx in used_days:
                idx = rng.randint(user["register_idx"], WINDOW_DAYS - 8)
            used_days.add(idx)
            shop_id, category = rng.choice(city_shops[user["city"]])
            amount = round(
                BASE_PRICE[category]
                * rng.uniform(0.7, 1.3)
                * (TREATMENT_LIFT if user["experiment_group"] == "treatment" else 1.0),
                2,
            )
            orders.append(
                _make_order(
                    seq.next(),
                    user,
                    shop_id,
                    category,
                    date_of(idx),
                    rng.randint(8, 23),
                    rng.randint(0, 59),
                    amount,
                    "success",
                    "app",
                )
            )
    return orders


def _failed_payment_orders(
    users: list[dict], shops: list[tuple], seq: _OrderIdSeq
) -> list[dict]:
    """每组 6 位买家各加一笔「支付失败」订单。

    两组人数相同 → 两组的成功订单数完全一致，A/B 的人均订单数护栏不会被污染。
    其中 2 笔额外标记为「客户端误报成功」，供数据质量检查演示。
    """
    rng = random.Random(SEED + 6)
    by_group: dict[str, list[dict]] = {}
    for user in users:
        if user["kind"] == "buyer":
            by_group.setdefault(user["experiment_group"], []).append(user)

    city_shops: dict[str, list[tuple[str, str]]] = {}
    for sid, _, scity, scat in shops:
        city_shops.setdefault(scity, []).append((sid, scat))

    failed: list[dict] = []
    for group, members in sorted(by_group.items()):
        for user in rng.sample(members, FAILED_PAYMENT_USERS_PER_GROUP):
            shop_id, category = rng.choice(city_shops[user["city"]])
            amount = round(BASE_PRICE[category] * rng.uniform(0.7, 1.3), 2)
            order = _make_order(
                seq.next(),
                user,
                shop_id,
                category,
                date_of(rng.randint(WINDOW_DAYS - 7, WINDOW_DAYS - 1)),
                rng.randint(8, 23),
                rng.randint(0, 59),
                amount,
                "failed",
                "app",
            )
            failed.append(order)

    # 挑 2 笔失败订单，模拟「客户端误报支付成功」
    rng.shuffle(failed)
    for order in failed[:MISREPORT_PAYMENT_COUNT]:
        order["misreport_pay_success"] = True
    return failed


def _order_items(orders: list[dict], products: list[tuple]) -> list[tuple]:
    """订单明细：明细金额之和恒等于订单金额（可校验的硬约束）。"""
    rng = random.Random(SEED + 5)
    by_shop: dict[str, list[tuple]] = {}
    for p in products:
        by_shop.setdefault(p[1], []).append(p)

    items: list[tuple] = []
    for order in orders:
        candidates = by_shop.get(order["shop_id"], [])
        if not candidates:
            continue
        if order["source"] == "legacy":
            # 老库只有「一单一个品类」的扁平数据：明细金额取订单实际成交额
            items.append(
                (
                    f"ITM{order['order_id'][3:]}-1",
                    order["order_id"],
                    candidates[0][0],
                    1,
                    order["total_amount"],
                    order["total_amount"],
                    order["order_time"],
                )
            )
            continue
        n = rng.randint(1, 3)
        chosen = rng.sample(candidates, min(n, len(candidates)))
        remaining = order["total_amount"]
        for i, p in enumerate(chosen):
            if i == len(chosen) - 1:
                amount = round(remaining, 2)
            else:
                amount = round(order["total_amount"] * rng.uniform(0.3, 0.6), 2)
                remaining = round(remaining - amount, 2)
            items.append(
                (
                    f"ITM{order['order_id'][3:]}-{i + 1}",
                    order["order_id"],
                    p[0],
                    1,
                    amount,
                    amount,
                    order["order_time"],
                )
            )
    return items


def _payments(orders: list[dict]) -> list[tuple]:
    """支付流水：订单成功 → success；失败订单 → failed 且没有 paid_at。"""
    rows = []
    for order in orders:
        success = order["pay_status"] == "success"
        rows.append(
            (
                f"PAY{order['order_id'][3:]}",
                order["order_id"],
                order["user_id"],
                "wechat" if success else "alipay",
                "success" if success else "failed",
                order["total_amount"],
                order["order_time"] if success else None,
                None if success else "用户支付超时",
                order["order_time"],
            )
        )
    return rows


# --------------------------------------------------------------------------
# 行为事实：会话 + 事件
# --------------------------------------------------------------------------

def _sessions_and_events(
    users: list[dict], orders: list[dict], rng: random.Random
) -> tuple[list[tuple], list[tuple]]:
    """生成 90 天的会话与事件。

    事件流必须与订单事实对得上：
    - 有订单的当天，对应会话里出现 order_submit / pay_click / pay_success
    - 只逛不买的用户，最多走到 add_cart
    - 支付失败订单也有 pay_click 事件（点了但没付成功）
    - 少数失败订单还上报 pay_success（客户端误报）
    """
    orders_by_user_day: dict[tuple[str, str], list[dict]] = {}
    for order in orders:
        orders_by_user_day.setdefault((order["user_id"], order["order_date"]), []).append(order)

    sessions: list[tuple] = []
    events: list[tuple] = []
    session_seq = 0
    event_seq = 0

    for user in users:
        # 活跃画像：重度/中度/轻度，叠加随窗口推进的轻微衰减
        profile = rng.random()
        if profile < 0.3:
            base_active, sessions_per_day = 0.78, 2
        elif profile < 0.75:
            base_active, sessions_per_day = 0.46, 1
        else:
            base_active, sessions_per_day = 0.18, 1
        if user["kind"] == "buyer":
            base_active = min(0.95, base_active + 0.12)

        for idx in range(user["register_idx"], WINDOW_DAYS):
            day = date_of(idx)
            decay = 1.0 - 0.25 * (idx / WINDOW_DAYS)
            if rng.random() > base_active * decay:
                continue

            day_orders = orders_by_user_day.get((user["user_id"], day.isoformat()), [])
            n_sessions = max(sessions_per_day if rng.random() < 0.35 else 1, len(day_orders))
            for s in range(n_sessions):
                session_seq += 1
                session_id = f"ses{session_seq:07d}"
                started = iso(day, rng.randint(7, 22), rng.randint(0, 59))
                ended_dt = datetime.fromisoformat(started) + timedelta(
                    seconds=rng.randint(30, 900)
                )
                sessions.append(
                    (
                        session_id,
                        user["user_id"],
                        started,
                        ended_dt.isoformat(timespec="seconds"),
                        DEVICES[rng.randrange(len(DEVICES))],
                        user["channel"],
                        user["city"],
                        started,
                    )
                )

                order = day_orders[s] if s < len(day_orders) else None
                cursor = datetime.fromisoformat(started)

                def emit(name: str, props: dict, offset: int) -> None:
                    nonlocal event_seq
                    event_seq += 1
                    t = cursor + timedelta(seconds=offset)
                    events.append(
                        (
                            f"evt_{event_seq:08d}",
                            user["user_id"],
                            session_id,
                            name,
                            1,
                            t.isoformat(timespec="seconds"),
                            t.isoformat(timespec="seconds"),
                            json.dumps(props, ensure_ascii=False),
                            "client",
                            t.isoformat(timespec="seconds"),
                        )
                    )

                emit("app_launch", {"source": user["channel"], "device": "app"}, 0)
                offset = rng.randint(3, 25)
                if rng.random() < 0.86:
                    emit(
                        "page_view",
                        {"page": rng.choice(("home", "feed", "search")), "module": "main"},
                        offset,
                    )
                    offset += rng.randint(3, 20)
                if rng.random() < 0.62:
                    emit("category_view", {"category": rng.choice(CATEGORIES)}, offset)
                    offset += rng.randint(3, 20)

                if order is not None:
                    # 有订单：走到下单 → 点支付 → （成功才报 pay_success）
                    product_id = f"P{order['shop_id'][1:]}01"
                    emit(
                        "product_view",
                        {
                            "product_id": product_id,
                            "category": order["category"],
                            "position": rng.randint(1, 20),
                            "source": "category",
                        },
                        offset,
                    )
                    offset += rng.randint(4, 30)
                    emit("add_cart", {"product_id": product_id, "quantity": 1}, offset)
                    offset += rng.randint(4, 30)
                    emit(
                        "order_submit",
                        {
                            "order_id": order["order_id"],
                            "amount": order["total_amount"],
                            "item_count": 1,
                        },
                        offset,
                    )
                    offset += rng.randint(3, 25)
                    emit(
                        "pay_click",
                        {
                            "order_id": order["order_id"],
                            "amount": order["total_amount"],
                            "pay_method": "wechat",
                        },
                        offset,
                    )
                    offset += rng.randint(3, 20)
                    if order["pay_status"] == "success" or order.get("misreport_pay_success"):
                        emit(
                            "pay_success",
                            {"order_id": order["order_id"], "amount": order["total_amount"]},
                            offset,
                        )
                    continue

                # 无订单：最多走到加购，之后流失
                if rng.random() < 0.58:
                    product_id = f"P{rng.randint(1, 24):03d}{rng.randint(1, 3):02d}"
                    emit(
                        "product_view",
                        {
                            "product_id": product_id,
                            "category": rng.choice(CATEGORIES),
                            "position": rng.randint(1, 20),
                            "source": rng.choice(("category", "search", "feed")),
                        },
                        offset,
                    )
                    offset += rng.randint(4, 30)
                    if rng.random() < 0.34:
                        emit(
                            "add_cart",
                            {"product_id": product_id, "quantity": rng.randint(1, 2)},
                            offset,
                        )

    return sessions, events


# --------------------------------------------------------------------------
# 实验层
# --------------------------------------------------------------------------

def _experiments() -> list[tuple]:
    return [
        (
            BUSINESS_EXPERIMENT_ID,
            "结算页改版实验",
            "简化结算路径可降低下单摩擦，从而提升人均 GMV。",
            "completed",
            (START_DATE + timedelta(days=30)).isoformat(),
            END_DATE.isoformat(),
            1.0,
            "人均 GMV",
            json.dumps(["人均订单数", "客单价", "支付成功率"], ensure_ascii=False),
            0.05,
            0.8,
            0.08,
            json.dumps([{"name": n, "weight": w} for n, w in VARIANTS], ensure_ascii=False),
            "增长实验组",
            _daily(START_DATE.isoformat()),
        )
    ]


def _assignments(users: list[dict]) -> list[tuple]:
    return [
        (
            BUSINESS_EXPERIMENT_ID,
            user["user_id"],
            user["experiment_group"],
            _daily(user["register_time"][:10]),
        )
        for user in users
    ]


def _experiment_metrics(orders: list[dict]) -> list[tuple]:
    """每个变体的主指标与护栏指标落库结果（实验结束后 T+1 写入）。"""
    from backend.experiments.metric_analysis import variant_metric_summary

    summary = variant_metric_summary(orders)
    rows = []
    for group, metrics in summary.items():
        for metric_name, (value, sample) in metrics.items():
            rows.append(
                (
                    f"METRIC-{BUSINESS_EXPERIMENT_ID}-{group}-{metric_name}",
                    BUSINESS_EXPERIMENT_ID,
                    group,
                    metric_name,
                    round(float(value), 4),
                    int(sample),
                    _daily(END_DATE.isoformat()),
                )
            )
    return rows


# --------------------------------------------------------------------------
# 落库
# --------------------------------------------------------------------------

def _has_data(conn: sqlite3.Connection, table: str) -> bool:
    try:
        return conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] > 0
    except sqlite3.OperationalError:
        return False


def ensure_core_data() -> dict[str, int]:
    """幂等生成统一业务底座的演示数据。返回各表行数。"""
    conn = get_connection()
    try:
        if _has_data(conn, "orders") and _has_data(conn, "events"):
            return _counts(conn)

        rng = random.Random(SEED)
        shops = _shops()
        products = _products(shops)
        users = _users()

        seq = _OrderIdSeq()
        legacy = _legacy_orders(users, shops, seq)
        history = _history_orders(users, shops, seq)
        failed = _failed_payment_orders(users, shops, seq)
        orders = legacy + history + failed
        items = _order_items(orders, products)
        payments = _payments(orders)
        sessions, events = _sessions_and_events(users, orders, rng)

        conn.executemany(
            "INSERT OR REPLACE INTO shops (shop_id, shop_name, city, category) VALUES (?, ?, ?, ?)",
            shops,
        )
        conn.executemany(
            "INSERT OR REPLACE INTO products (product_id, shop_id, product_name, category, city, "
            "list_price, status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            products,
        )
        conn.executemany(
            "INSERT OR REPLACE INTO users (user_id, city, experiment_group, register_time, channel, "
            "user_level, status, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            [
                (
                    u["user_id"], u["city"], u["experiment_group"], u["register_time"],
                    u["channel"], u["user_level"], u["status"], u["register_time"],
                )
                for u in users
            ],
        )
        conn.executemany(
            "INSERT OR REPLACE INTO orders (order_id, user_id, shop_id, order_date, order_time, "
            "order_status, pay_status, total_amount, refund_amount, city, category, channel, "
            "created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [
                (
                    o["order_id"], o["user_id"], o["shop_id"], o["order_date"], o["order_time"],
                    o["order_status"], o["pay_status"], o["total_amount"], o["refund_amount"],
                    o["city"], o["category"], o["channel"], o["order_time"],
                )
                for o in orders
            ],
        )
        conn.executemany(
            "INSERT OR REPLACE INTO order_items (order_item_id, order_id, product_id, quantity, "
            "unit_price, amount, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            items,
        )
        conn.executemany(
            "INSERT OR REPLACE INTO payments (payment_id, order_id, user_id, pay_method, pay_status, "
            "pay_amount, paid_at, failure_reason, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            payments,
        )
        conn.executemany(
            "INSERT OR REPLACE INTO sessions (session_id, user_id, started_at, ended_at, device, "
            "channel, city, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            sessions,
        )
        conn.executemany(
            "INSERT OR REPLACE INTO events (event_id, user_id, session_id, event_name, schema_version, "
            "event_time, received_at, properties_json, source, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            events,
        )
        conn.executemany(
            "INSERT OR REPLACE INTO experiments (experiment_id, name, hypothesis, status, start_date, "
            "end_date, traffic_ratio, primary_metric, guardrail_metrics, alpha, power, mde, "
            "variants_json, owner, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            _experiments(),
        )
        conn.executemany(
            "INSERT OR REPLACE INTO experiment_assignments (experiment_id, user_id, variant, "
            "assigned_at) VALUES (?, ?, ?, ?)",
            _assignments(users),
        )
        conn.executemany(
            "INSERT OR REPLACE INTO experiment_metrics (metric_id, experiment_id, variant, metric_name, "
            "metric_value, sample_size, computed_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
            _experiment_metrics(orders),
        )
        conn.commit()
        return _counts(conn)
    finally:
        conn.close()


def _counts(conn: sqlite3.Connection) -> dict[str, int]:
    out: dict[str, int] = {}
    for table in (
        "shops", "products", "users", "sessions", "events",
        "orders", "order_items", "payments",
        "experiments", "experiment_assignments", "experiment_metrics",
    ):
        out[table] = int(conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])
    return out


def data_window() -> dict[str, str]:
    """演示数据覆盖的时间窗口（供 API 与文档引用）。"""
    return {"start": START_DATE.isoformat(), "end": END_DATE.isoformat()}
