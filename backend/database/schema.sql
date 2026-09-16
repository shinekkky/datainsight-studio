-- 本地生活平台每日指标表
-- 数据源：data/raw/life_platform_daily.csv
CREATE TABLE IF NOT EXISTS daily_metrics (
    date         TEXT NOT NULL,   -- 日期 YYYY-MM-DD
    city         TEXT NOT NULL,    -- 城市，如 天津/北京/上海/广州
    category     TEXT NOT NULL,   -- 品类，如 餐饮/酒店/美业/娱乐
    impressions  INTEGER NOT NULL, -- 曝光
    clicks       INTEGER NOT NULL, -- 点击
    orders       INTEGER NOT NULL, -- 订单数
    gmv          REAL NOT NULL,    -- GMV（元）
    PRIMARY KEY (date, city, category)
);

CREATE INDEX IF NOT EXISTS idx_daily_metrics_city ON daily_metrics(city);
CREATE INDEX IF NOT EXISTS idx_daily_metrics_category ON daily_metrics(category);
