-- ============================================================================
-- DataInsight Studio · 统一业务数据底座（V2 核心库）
--
-- 分层原则：三层事实互不替代
--   1) events   —— 客户端行为事实：用户「做了什么」。
--                  用户点了支付按钮（payment_click）只说明点了，不代表支付成功。
--   2) orders   —— 服务端订单事实：订单「是否存在」。
--   3) payments —— 资金流水事实：钱「是否到账」。
--                  「支付是否成功」的唯一判据是 payments.pay_status = 'success'，
--                  任何报表都不允许用 events 推导支付成功。
--
-- 维度表：users / shops / products / experiments
-- 桥接表：sessions / order_items / experiment_assignments / experiment_metrics
--
-- 约定：
--   * 全局主键 user_id 贯穿所有事实表，用户主数据只有 users 一处
--   * 业务时间字段（*_time / *_date）= 业务发生时间；
--     系统时间字段（created_at / received_at）= 落库时间
--   * 所有外键列声明 REFERENCES；连接层开启 PRAGMA foreign_keys=ON 后强制生效
-- ============================================================================

-- ---------- 维度：商家 ----------
CREATE TABLE IF NOT EXISTS shops (
    shop_id   TEXT PRIMARY KEY,
    shop_name TEXT NOT NULL,
    city      TEXT NOT NULL,
    category  TEXT NOT NULL
);

-- ---------- 维度：用户 ----------
-- experiment_group 为历史冗余字段（便于旧版分析直接取分组）；
-- 实验分组的唯一事实来源是 experiment_assignments。
CREATE TABLE IF NOT EXISTS users (
    user_id          TEXT PRIMARY KEY,
    city             TEXT NOT NULL,
    experiment_group TEXT NOT NULL DEFAULT 'control',
    register_time    TEXT NOT NULL DEFAULT '2026-08-16T00:00:00',
    channel          TEXT NOT NULL DEFAULT 'organic',
    user_level       TEXT NOT NULL DEFAULT 'normal',
    status           TEXT NOT NULL DEFAULT 'active',
    created_at       TEXT NOT NULL DEFAULT '2026-08-16T00:00:00'
);

-- ---------- 桥接：访问会话 ----------
CREATE TABLE IF NOT EXISTS sessions (
    session_id TEXT PRIMARY KEY,
    user_id    TEXT NOT NULL REFERENCES users(user_id),
    started_at TEXT NOT NULL,
    ended_at   TEXT,
    device     TEXT NOT NULL DEFAULT 'app',
    channel    TEXT NOT NULL DEFAULT 'organic',
    city       TEXT,
    created_at TEXT NOT NULL
);

-- ---------- 事实：行为事件（客户端上报，可能丢失 / 重复 / 越界）----------
CREATE TABLE IF NOT EXISTS events (
    event_id       TEXT PRIMARY KEY,
    user_id        TEXT NOT NULL REFERENCES users(user_id),
    session_id     TEXT NOT NULL REFERENCES sessions(session_id),
    event_name     TEXT NOT NULL,
    schema_version INTEGER NOT NULL DEFAULT 1,
    event_time     TEXT NOT NULL,
    received_at    TEXT NOT NULL,
    properties_json TEXT NOT NULL DEFAULT '{}',
    source         TEXT NOT NULL DEFAULT 'client',
    created_at     TEXT NOT NULL
);

-- ---------- 事实：错误事件（校验不通过时留痕，不进主表）----------
CREATE TABLE IF NOT EXISTS event_errors (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id      TEXT,
    user_id       TEXT,
    session_id    TEXT,
    event_name    TEXT,
    event_time    TEXT,
    error_code    TEXT NOT NULL,
    error_message TEXT NOT NULL,
    payload_json  TEXT NOT NULL,
    created_at    TEXT NOT NULL
);

-- ---------- 维度：商品（本地生活团购 / 到店服务 SKU）----------
CREATE TABLE IF NOT EXISTS products (
    product_id   TEXT PRIMARY KEY,
    shop_id      TEXT NOT NULL REFERENCES shops(shop_id),
    product_name TEXT NOT NULL,
    category     TEXT NOT NULL,
    city         TEXT NOT NULL,
    list_price   REAL NOT NULL,
    status       TEXT NOT NULL DEFAULT 'active',
    created_at   TEXT NOT NULL
);

-- ---------- 事实：订单（服务端）----------
-- city / category 是下单时刻的冗余快照，避免分析时每次 JOIN shops。
CREATE TABLE IF NOT EXISTS orders (
    order_id      TEXT PRIMARY KEY,
    user_id       TEXT NOT NULL REFERENCES users(user_id),
    shop_id       TEXT NOT NULL REFERENCES shops(shop_id),
    order_date    TEXT NOT NULL,
    order_time    TEXT NOT NULL,
    order_status  TEXT NOT NULL,
    pay_status    TEXT NOT NULL,
    total_amount  REAL NOT NULL,
    refund_amount REAL NOT NULL DEFAULT 0,
    city          TEXT NOT NULL,
    category      TEXT NOT NULL,
    channel       TEXT NOT NULL DEFAULT 'organic',
    created_at    TEXT NOT NULL
);

-- ---------- 事实：订单明细（一单多商品）----------
CREATE TABLE IF NOT EXISTS order_items (
    order_item_id TEXT PRIMARY KEY,
    order_id      TEXT NOT NULL REFERENCES orders(order_id),
    product_id    TEXT NOT NULL REFERENCES products(product_id),
    quantity      INTEGER NOT NULL,
    unit_price    REAL NOT NULL,
    amount        REAL NOT NULL,
    created_at    TEXT NOT NULL
);

-- ---------- 事实：支付流水（资金事实）----------
CREATE TABLE IF NOT EXISTS payments (
    payment_id     TEXT PRIMARY KEY,
    order_id       TEXT NOT NULL REFERENCES orders(order_id),
    user_id        TEXT NOT NULL REFERENCES users(user_id),
    pay_method     TEXT NOT NULL,
    pay_status     TEXT NOT NULL,
    pay_amount     REAL NOT NULL,
    paid_at        TEXT,
    failure_reason TEXT,
    created_at     TEXT NOT NULL
);

-- ---------- 维度：实验配置 ----------
CREATE TABLE IF NOT EXISTS experiments (
    experiment_id     TEXT PRIMARY KEY,
    name              TEXT NOT NULL,
    hypothesis        TEXT NOT NULL,
    status            TEXT NOT NULL,
    start_date        TEXT NOT NULL,
    end_date          TEXT,
    traffic_ratio     REAL NOT NULL DEFAULT 1.0,
    primary_metric    TEXT NOT NULL,
    guardrail_metrics TEXT NOT NULL DEFAULT '[]',
    alpha             REAL NOT NULL DEFAULT 0.05,
    power             REAL NOT NULL DEFAULT 0.8,
    mde               REAL,
    variants_json     TEXT NOT NULL,
    owner             TEXT NOT NULL DEFAULT '增长实验组',
    created_at        TEXT NOT NULL
);

-- ---------- 事实：实验分组（随机分流落地）----------
CREATE TABLE IF NOT EXISTS experiment_assignments (
    experiment_id TEXT NOT NULL REFERENCES experiments(experiment_id),
    user_id       TEXT NOT NULL REFERENCES users(user_id),
    variant       TEXT NOT NULL,
    assigned_at   TEXT NOT NULL,
    PRIMARY KEY (experiment_id, user_id)
);

-- ---------- 事实：实验指标结果（每个变体每个指标的落库结果）----------
CREATE TABLE IF NOT EXISTS experiment_metrics (
    metric_id     TEXT PRIMARY KEY,
    experiment_id TEXT NOT NULL REFERENCES experiments(experiment_id),
    variant       TEXT NOT NULL,
    metric_name   TEXT NOT NULL,
    metric_value  REAL NOT NULL,
    sample_size   INTEGER NOT NULL,
    computed_at   TEXT NOT NULL,
    UNIQUE (experiment_id, variant, metric_name)
);

-- ============================================================================
-- 索引
-- ============================================================================
CREATE INDEX IF NOT EXISTS idx_events_user_time   ON events(user_id, event_time);
CREATE INDEX IF NOT EXISTS idx_events_session     ON events(session_id);
CREATE INDEX IF NOT EXISTS idx_events_name_time   ON events(event_name, event_time);
CREATE INDEX IF NOT EXISTS idx_events_time        ON events(event_time);
CREATE INDEX IF NOT EXISTS idx_sessions_user      ON sessions(user_id, started_at);
CREATE INDEX IF NOT EXISTS idx_sessions_started   ON sessions(started_at);
CREATE INDEX IF NOT EXISTS idx_orders_user        ON orders(user_id, order_date);
CREATE INDEX IF NOT EXISTS idx_orders_date        ON orders(order_date);
CREATE INDEX IF NOT EXISTS idx_orders_pay_status  ON orders(pay_status, order_date);
CREATE INDEX IF NOT EXISTS idx_order_items_order  ON order_items(order_id);
CREATE INDEX IF NOT EXISTS idx_order_items_product ON order_items(product_id);
CREATE INDEX IF NOT EXISTS idx_payments_order     ON payments(order_id);
CREATE INDEX IF NOT EXISTS idx_payments_status    ON payments(pay_status, paid_at);
CREATE INDEX IF NOT EXISTS idx_assignments_user   ON experiment_assignments(user_id);
CREATE INDEX IF NOT EXISTS idx_event_errors_code  ON event_errors(error_code, created_at);
