from __future__ import annotations

import json
import math
from datetime import datetime, timedelta
from typing import Any

from backend.database.connection import get_connection

"""产品埋点与反馈：让「产品效果评估」不是一句口号。

记录两类数据：
- product_events：页面访问、任务开始/完成/失败、报告生成等行为事件
- product_feedback：用户对回答/分析/报告的评分与文字反馈

基于这些数据计算任务完成率、平均任务耗时、功能使用分布、报告成功率、
CSAT 等产品指标。演示环境数据量小，指标只用于验证口径与埋点链路，
不代表真实用户表现——这一点会同时写在 API 返回和前端看板里。
"""

_EVENTS = "product_events"
_FEEDBACK = "product_feedback"


def _ensure_tables(conn) -> None:
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {_EVENTS} (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id  TEXT,
            event       TEXT NOT NULL,
            module      TEXT,
            page        TEXT,
            status      TEXT,
            duration_ms REAL,
            meta_json   TEXT,
            created_at  TEXT NOT NULL
        )
        """
    )
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {_FEEDBACK} (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id  TEXT,
            target_type TEXT NOT NULL,
            target_id   TEXT,
            rating      INTEGER,
            helpful     INTEGER,
            comment     TEXT,
            created_at  TEXT NOT NULL
        )
        """
    )


def record_event(entry: dict[str, Any]) -> int:
    """写入一条产品事件。event 必填；duration_ms 会被限制为非负。"""
    event = (entry.get("event") or "").strip()
    if not event:
        raise ValueError("event 不能为空")
    duration = entry.get("duration_ms")
    if duration is not None:
        duration = float(duration)
        if not math.isfinite(duration):
            raise ValueError("duration_ms 必须是有限数值")
        duration = max(0.0, duration)
    conn = get_connection()
    try:
        _ensure_tables(conn)
        cur = conn.execute(
            f"""
            INSERT INTO {_EVENTS}
                (session_id, event, module, page, status, duration_ms, meta_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                entry.get("session_id"),
                event,
                entry.get("module"),
                entry.get("page"),
                entry.get("status"),
                duration,
                json.dumps(entry.get("meta") or {}, ensure_ascii=False),
                datetime.now().isoformat(timespec="seconds"),
            ),
        )
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()


def record_feedback(entry: dict[str, Any]) -> int:
    """写入一条反馈。rating 为 1-5，helpful 为 0/1。"""
    target_type = (entry.get("target_type") or "answer").strip()
    rating = entry.get("rating")
    if rating is not None:
        rating = int(rating)
        if not 1 <= rating <= 5:
            raise ValueError("rating 必须在 1-5 之间")
    helpful = entry.get("helpful")
    if helpful is not None:
        helpful = 1 if bool(helpful) else 0
    if rating is None and helpful is None and not entry.get("comment"):
        raise ValueError("反馈至少需要 rating、helpful 或 comment 之一")
    conn = get_connection()
    try:
        _ensure_tables(conn)
        cur = conn.execute(
            f"""
            INSERT INTO {_FEEDBACK}
                (session_id, target_type, target_id, rating, helpful, comment, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                entry.get("session_id"),
                target_type,
                entry.get("target_id"),
                rating,
                helpful,
                entry.get("comment"),
                datetime.now().isoformat(timespec="seconds"),
            ),
        )
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()


def list_feedback(limit: int = 20) -> list[dict[str, Any]]:
    conn = get_connection()
    try:
        _ensure_tables(conn)
        rows = conn.execute(
            f"SELECT * FROM {_FEEDBACK} ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def product_metrics(days: int = 30) -> dict[str, Any]:
    """聚合产品指标：完成率、耗时、功能使用、报告成功率、满意度。"""
    days = max(1, min(365, int(days)))
    since = (datetime.now() - timedelta(days=days)).isoformat(timespec="seconds")
    conn = get_connection()
    try:
        _ensure_tables(conn)
        events = [
            dict(r)
            for r in conn.execute(
                f"SELECT * FROM {_EVENTS} WHERE created_at >= ? ORDER BY id", (since,)
            ).fetchall()
        ]
        feedback = [
            dict(r)
            for r in conn.execute(
                f"SELECT * FROM {_FEEDBACK} WHERE created_at >= ? ORDER BY id", (since,)
            ).fetchall()
        ]
    finally:
        conn.close()

    def count(event: str) -> int:
        return sum(1 for e in events if e["event"] == event)

    started = count("task_started")
    completed = count("task_completed")
    failed = count("task_failed")
    finished = completed + failed
    # 分母取「发起数」与「有结束状态的任务数」的较大值：
    # 埋点可能漏掉 task_started（例如旧版本页面或手工测试），
    # 若只用 started 作分母，完成率会超过 100%，反而不可信。
    denominator = max(started, finished, completed)
    # 无样本时必须返回 null，不能把「没有数据」伪装成 0%。
    completion_rate = min(1.0, completed / denominator) if denominator else None
    unfinished = max(0, started - finished)
    durations = [
        float(e["duration_ms"])
        for e in events
        if e["event"] == "task_completed" and e.get("duration_ms") is not None
    ]
    avg_duration_ms = sum(durations) / len(durations) if durations else None

    # 功能使用：按模块统计完成的任务数
    module_counts: dict[str, int] = {}
    for e in events:
        if e["event"] == "task_completed":
            module = e.get("module") or "unknown"
            module_counts[module] = module_counts.get(module, 0) + 1
    feature_usage = [
        {"module": k, "tasks": v}
        for k, v in sorted(module_counts.items(), key=lambda kv: kv[1], reverse=True)
    ]

    # SQL 各阶段独立统计：生成 / 校验 / 执行不能混成一个成功率。
    sql_generated = count("sql_generated")
    sql_generation_failed = count("sql_generation_failed")
    validation_events = [
        e for e in events if e["event"] in ("sql_validation_passed", "sql_validation_failed")
    ]
    validation_failed = count("sql_validation_failed")
    validation_passed = count("sql_validation_passed")
    validation_rate = (
        validation_passed / len(validation_events) if validation_events else None
    )
    result_failed = count("result_validation_failed")

    sql_events = [e for e in events if e["event"] == "sql_executed"]
    sql_success = sum(1 for e in sql_events if e.get("status") == "success")
    sql_failed = sum(1 for e in sql_events if e.get("status") != "success")
    sql_attempts = len(sql_events)
    sql_success_rate = sql_success / sql_attempts if sql_attempts else None

    # 报告生成成功率
    report_events = [e for e in events if e["event"] == "report_generated"]
    report_success = sum(1 for e in report_events if e.get("status") == "success")
    report_attempts = len(report_events)
    report_success_rate = report_success / report_attempts if report_attempts else None

    # 满意度：无评分时返回 null；主动反馈存在选择偏差。
    ratings = [f["rating"] for f in feedback if f.get("rating") is not None]
    helpful_flags = [f["helpful"] for f in feedback if f.get("helpful") is not None]
    csat = sum(ratings) / len(ratings) if ratings else None
    helpful_rate = (
        sum(1 for h in helpful_flags if h == 1) / len(helpful_flags)
        if helpful_flags
        else None
    )

    # Token / 成本从实际模型调用落库的 agent_traces 聚合，而不是再记一份。
    token_stats: dict[str, Any] = {
        "traces": 0,
        "total_tokens": 0,
        "total_cost": None,
        "avg_tokens": None,
        "has_data": False,
    }
    try:
        conn = get_connection()
        try:
            row = conn.execute(
                "SELECT COUNT(*) AS n, COUNT(total_tokens) AS n_tokens, "
                "COALESCE(SUM(total_tokens), 0) AS tokens, "
                "SUM(total_cost) AS cost FROM agent_traces WHERE created_at >= ?",
                (since,),
            ).fetchone()
            if row:
                traces = int(row["n"] or 0)
                token_traces = int(row["n_tokens"] or 0)
                tokens = int(row["tokens"] or 0)
                token_stats = {
                    "traces": traces,
                    "token_traces": token_traces,
                    "total_tokens": tokens if token_traces else None,
                    "total_cost": round(float(row["cost"]), 6) if row["cost"] is not None else None,
                    "avg_tokens": round(tokens / token_traces, 1) if token_traces else None,
                    # 只有确实记录了 token 的 trace 才声称有 token 数据。
                    "has_data": token_traces > 0,
                }
        finally:
            conn.close()
    except Exception:  # noqa: BLE001 - Trace 表尚未创建时不影响产品指标
        pass

    # 每日任务量
    daily: dict[str, dict[str, int]] = {}
    for e in events:
        if e["event"] not in ("task_started", "task_completed", "task_failed"):
            continue
        day = (e.get("created_at") or "")[:10]
        row = daily.setdefault(day, {"started": 0, "completed": 0, "failed": 0})
        row[e["event"].replace("task_", "")] += 1
    daily_tasks = [
        {"date": d, **v} for d, v in sorted(daily.items())
    ]

    by_target: dict[str, list[dict[str, Any]]] = {}
    for f in feedback:
        by_target.setdefault(f["target_type"], []).append(f)
    feedback_by_target = [
        {
            "target_type": k,
            "count": len(v),
            "avg_rating": round(
                sum(x["rating"] for x in v if x.get("rating") is not None)
                / max(1, sum(1 for x in v if x.get("rating") is not None)),
                2,
            ),
        }
        for k, v in by_target.items()
    ]

    def _round(value: float | None, digits: int) -> float | None:
        return round(value, digits) if value is not None else None

    return {
        "window_days": days,
        "has_data": bool(events or feedback),
        "task_completion_rate": _round(completion_rate, 4),
        "tasks": {
            "started": started,
            "completed": completed,
            "failed": failed,
            "finished": finished,
            "unfinished": unfinished,
            "denominator": denominator,
        },
        "avg_task_duration_ms": _round(avg_duration_ms, 1),
        "request_total": started,
        "data_completeness": _round(finished / started, 4) if started else None,
        "sample_size": {
            "events": len(events),
            "feedback": len(feedback),
            "tasks": denominator,
        },
        "sql_generated": sql_generated,
        "sql_generation_failed": sql_generation_failed,
        "sql_validation": {
            "checked": len(validation_events),
            "passed": validation_passed,
            "failed": validation_failed,
            "passed_rate": _round(validation_rate, 4),
        },
        "sql_execution_success_rate": _round(sql_success_rate, 4),
        "sql_executions": {
            "attempts": sql_attempts,
            "success": sql_success,
            "failed": sql_failed,
        },
        "result_validation_failed": result_failed,
        "feature_usage": feature_usage,
        "report_success_rate": _round(report_success_rate, 4),
        "report_attempts": report_attempts,
        "report_success": report_success,
        "feedback_count": len(feedback),
        "csat": _round(csat, 2),
        "helpful_rate": _round(helpful_rate, 4),
        "feedback_by_target": feedback_by_target,
        "daily_tasks": daily_tasks,
        "recent_feedback": feedback[-10:][::-1],
        "tokens": token_stats,
        "notes": [
            "演示环境事件量小，指标仅用于验证埋点链路与口径，不代表真实用户表现。",
            "无样本的指标返回 null（而非 0%），has_data 用于区分「无数据」与「真实为 0」。",
            "任务完成率按 task_completed / 有终态的任务数计算；SQL 生成、校验、执行分别统计。",
            "CSAT 为 1-5 分均值；主动反馈存在选择偏差，需结合可用性测试解读。",
        ],
    }
