from __future__ import annotations

from contextlib import asynccontextmanager
from functools import lru_cache
from pathlib import Path
import os
import time

from dotenv import load_dotenv
from fastapi import FastAPI, File, Query, UploadFile
from fastapi.responses import FileResponse, JSONResponse, PlainTextResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.agents.base import AgentResponse
from backend.agents.business_ops import BusinessOpsAgent
from backend.agents.ecommerce_ops import EcommerceOpsAgent
from backend.agents.llm_sql_agent import LlmSqlAgent
from backend.agents.pipeline import PipelineTrace
from backend.agents.sql_agent import SUPPORTED_INTENTS, SqlAgent
from backend.analysis import history as analysis_history
from backend.analysis import metrics_catalog
from backend.analysis import reports as analysis_reports
from backend.analysis import tasks as analysis_tasks
from backend.analysis import telemetry
from backend.database.connection import init_db
from backend.database.upload import drop_table, get_table_schema, ingest_csv, list_tables
from backend.evaluation import report as eval_report
from evaluation.benchmark import load_benchmark, run_llm_suite, run_oracle_suite, run_v1_suite
from evaluation.experiment_runner import (
    RESULTS_DIR,
    run_guardrail_ab,
    run_optimization_experiment,
)
from backend.optimization import cache_manager, cost_tracker, prompt_compressor, router
from backend.optimization.model_pricing import load_pricing
from backend.services.data_loader import load_data
from backend.tools.sql_executor import get_schema
from backend.tracing import trace_repository
from backend.validators.metric_bindings import catalog_rule_consistency
from backend.validators.result_validator import validate_analysis_result


BASE_DIR = Path(__file__).resolve().parents[2]
FRONTEND_DIR = BASE_DIR / "frontend"
PRODUCT_DIR = FRONTEND_DIR / "product"

load_dotenv(BASE_DIR / ".env")


@asynccontextmanager
async def lifespan(app: FastAPI):
    result = init_db()
    print(f"[startup] daily_metrics 行数：{result['rows']}（本次新灌入 {result['inserted']}）")
    yield


app = FastAPI(
    title="DataInsight Studio",
    description=(
        "面向业务团队的智能数据分析与决策工作台：自然语言问答、指标分析、"
        "A/B 实验评估、智能报告与产品效果评测。"
    ),
    version="2.1.0",
    lifespan=lifespan,
)


class EventIn(BaseModel):
    event: str
    session_id: str | None = None
    task_id: str | None = None
    module: str | None = None
    page: str | None = None
    status: str | None = None
    duration_ms: float | None = None
    meta: dict | None = None


class FeedbackIn(BaseModel):
    session_id: str | None = None
    target_type: str = "answer"
    target_id: str | None = None
    rating: int | None = Field(default=None, ge=1, le=5)
    helpful: bool | None = None
    comment: str | None = None


@lru_cache(maxsize=1)
def get_ecommerce_agent() -> EcommerceOpsAgent:
    return EcommerceOpsAgent(load_data())


@lru_cache(maxsize=1)
def get_sql_agent() -> SqlAgent:
    return SqlAgent()


def get_llm_agent() -> LlmSqlAgent | None:
    """懒加载 LLM Agent。无 ANTHROPIC_API_KEY 时返回 None。"""
    import os

    if not os.environ.get("ANTHROPIC_API_KEY"):
        return None
    return LlmSqlAgent()


@lru_cache(maxsize=1)
def get_business_agent() -> BusinessOpsAgent:
    return BusinessOpsAgent()


def _record(entry: dict) -> int | None:
    """把一次分析写入历史（失败不阻断主流程），返回历史 id。"""
    try:
        return analysis_history.record_history(entry)
    except Exception:
        return None


def _event(event: str, **fields) -> None:
    """埋点失败不影响主流程，但事件名与字段必须真实反映业务动作。"""
    try:
        telemetry.record_event({"event": event, **fields})
    except Exception:  # noqa: BLE001
        pass


def _task_status(result: dict) -> str:
    """把 Agent / 分析结果状态归一化为任务状态。"""
    raw = result.get("status")
    error = str(result.get("error") or "")
    if "超时" in error or "timeout" in error.lower():
        return "timeout"
    if raw in (None, "ok", "success", "complete"):
        return "success"
    if raw in ("failed", "error"):
        return "failed"
    if raw in ("timeout", "cancelled"):
        return raw
    return str(raw)


def _record_agent_telemetry(
    result: dict, kind: str, module: str, task_id: str | None = None
) -> None:
    """从 Agent 的结构化结果中补齐 SQL 各阶段埋点（成功与失败都记）。

    事件带 task_id，便于按任务去重和统计，而不是用事件数量冒充任务数量。
    """
    if result.get("sql"):
        _event("sql_generated", task_id=task_id, module=module, meta={"kind": kind})
    elif kind == "sql_query" and result.get("status") in ("failed", "unsupported"):
        # 没有生成 SQL 的请求必须单独计入生成失败，不能混进「执行失败」。
        _event(
            "sql_generation_failed",
            task_id=task_id,
            module=module,
            status="failed",
            meta={"kind": kind, "error": result.get("error")},
        )
    reliability = result.get("reliability") or {}
    validations = reliability.get("sql_validations")
    if validations is None and reliability.get("sql_validation"):
        validations = [reliability["sql_validation"]]
    for item in validations or []:
        passed = bool(item.get("passed"))
        _event(
            "sql_validation_passed" if passed else "sql_validation_failed",
            task_id=task_id,
            module=module,
            status="success" if passed else "failed",
            meta={"kind": kind, "metric": item.get("metric")},
        )
    result_validations = reliability.get("result_validations")
    if result_validations is None and reliability.get("result_validation"):
        result_validations = [reliability["result_validation"]]
    for item in result_validations or []:
        if not item.get("passed", True):
            _event(
                "result_validation_failed",
                task_id=task_id,
                module=module,
                status="failed",
                meta={
                    "kind": kind,
                    "status": item.get("status"),
                    "errors": item.get("error_count"),
                },
            )


def _task_summary(result: dict) -> dict:
    """任务结果摘要：只保留可读结论与关键证据，不把整页数据塞进任务表。"""
    summary: dict = {}
    for key in (
        "status",
        "answer",
        "sql",
        "metric",
        "metric_label",
        "data_range",
        "window",
        "change",
        "top_drivers",
        "bottleneck",
        "segments",
        "experiment",
        "lift",
        "decision",
        "trace_id",
        "reliability",
    ):
        if key in result:
            summary[key] = result[key]
    if isinstance(summary.get("reliability"), dict):
        # 证据明细可能很大，任务表只保留可靠性结论，完整证据在 Trace 表中。
        reliability = dict(summary["reliability"])
        reliability.pop("evidence_items", None)
        summary["reliability"] = reliability
    if "rows" in result:
        summary["row_count"] = len(result.get("rows") or [])
    if result.get("truncated"):
        summary["truncated"] = True
    return summary


# 这些分析结果有明确的业务约束（漏斗单调、贡献守恒、比率区间等），
# 执行完必须过一遍结果校验；sql_query / report 由各自链路自行校验。
_RELIABILITY_CHECK_KINDS = {
    "funnel",
    "retention",
    "dimension",
    "anomaly",
    "segmentation",
    "ab_experiment",
}


def _persist_trace(result: dict, task_id: str, kind: str, module: str) -> None:
    """把执行链路落库，并把 task_id ↔ trace_id 双向关联。

    持久化失败不能影响主流程：分析结果仍然返回，只是回到「无 Trace」状态。
    """
    trace = result.get("trace")
    if not isinstance(trace, dict):
        return
    reliability = result.get("reliability") or {}
    claims = result.get("claims") or (reliability.get("evidence") or {}).get("claims") or []
    usage = result.get("usage") or {}
    estimated_cost = usage.get("estimated_cost")
    try:
        trace_id = trace_repository.save_trace(
            trace,
            task_id=task_id,
            model=result.get("model"),
            usage=result.get("usage"),
            evidence=reliability.get("evidence_items"),
            claims=claims,
            final_report=result.get("answer"),
            error=result.get("error"),
            cost=float(estimated_cost) if isinstance(estimated_cost, (int, float)) else None,
            meta={"kind": kind, "module": module, "claims": claims},
        )
        analysis_tasks.attach_trace(task_id, trace_id)
        cost_tracker.bind_task(trace_id, task_id)
        result["trace_id"] = trace_id
        result["trace_persisted"] = True
        result["trace_persist_error"] = None
    except Exception as exc:  # noqa: BLE001 - Trace 失败可观测，但不反向阻断分析
        result["trace_persisted"] = False
        result["trace_persist_error"] = str(exc)
        _event(
            "trace_persist_failed",
            task_id=task_id,
            module=module,
            status="failed",
            meta={"kind": kind, "error": str(exc)},
        )


def _run_tracked(
    kind: str,
    module: str,
    fn,
    *,
    mode: str | None = None,
    question: str | None = None,
    metric: str | None = None,
    params: dict | None = None,
) -> dict:
    """统一任务生命周期：创建任务 → 执行 → 结果校验 → 写历史 → 落 Trace → 结束任务。

    所有用户可见的分析入口都走这里，保证查询、诊断、漏斗、留存、分层、
    实验共用同一个 task_id 实体，而不是各写各的日志。
    """
    task_id = analysis_tasks.start_task(
        kind,
        module,
        mode=mode,
        question=question,
        metric=metric,
        params=params,
    )
    _event(
        "task_started",
        task_id=task_id,
        module=module,
        meta={"kind": kind, "task_id": task_id, "mode": mode},
    )
    started = time.perf_counter()
    # 规则化分析没有自己的 Agent 循环，这里补一个最小执行链路；
    # LLM / v1 结果自带更细的 trace，优先使用它们。
    wrapper = PipelineTrace(question or f"{kind} 分析")
    try:
        with wrapper.stage(
            "analysis_execution",
            input_summary=f"kind={kind}, metric={metric or '-'}, params={params or {}}",
        ) as stage:
            result = fn()
            stage.output(_task_summary(result))
    except Exception as exc:
        wrapper.finish("failed")
        duration = round((time.perf_counter() - started) * 1000, 1)
        analysis_tasks.finish_task(task_id, "failed", error=str(exc), duration_ms=duration)
        trace_persist_error = None
        try:
            trace_id = trace_repository.save_trace(
                wrapper.to_dict(),
                task_id=task_id,
                error=str(exc),
                meta={"kind": kind, "module": module},
            )
            analysis_tasks.attach_trace(task_id, trace_id)
        except Exception as trace_exc:  # noqa: BLE001
            trace_persist_error = str(trace_exc)
            _event(
                "trace_persist_failed",
                task_id=task_id,
                module=module,
                status="failed",
                meta={"kind": kind, "error": trace_persist_error},
            )
        _event(
            "task_failed",
            task_id=task_id,
            module=module,
            status="failed",
            duration_ms=duration,
            meta={
                "kind": kind,
                "task_id": task_id,
                "error": str(exc),
                "trace_persist_error": trace_persist_error,
            },
        )
        raise

    result = dict(result)
    result["task_id"] = task_id
    if kind in _RELIABILITY_CHECK_KINDS:
        result_validation = validate_analysis_result(kind, result)
        existing = result.get("reliability")
        if isinstance(existing, dict):
            existing["result_validation"] = result_validation
            if not result_validation["passed"] and existing.get("overall") == "trusted":
                existing["overall"] = "needs_review"
        else:
            result["reliability"] = {
                "result_validation": result_validation,
                "overall": "trusted" if result_validation["passed"] else "needs_review",
            }
        wrapper.record_node(
            "result_validation",
            status="success" if result_validation["passed"] else "failed",
            input_summary=f"kind={kind}",
            output_summary=(
                f"passed={result_validation['passed']}，"
                f"errors={result_validation['error_count']}，"
                f"warnings={result_validation['warning_count']}"
            ),
        )
    duration_ms = round((time.perf_counter() - started) * 1000, 1)
    status = _task_status(result)
    if not isinstance(result.get("trace"), dict):
        wrapper.finish("success" if status == "success" else status)
        result["trace"] = wrapper.to_dict()
    _persist_trace(result, task_id, kind, module)
    usage = result.get("usage") or {}
    history_id = _record(
        {
            "task_id": task_id,
            "kind": kind,
            "mode": mode,
            "question": question,
            "metric": metric,
            "sql": result.get("sql"),
            "answer": result.get("answer"),
            "result": {"task_id": task_id, **_task_summary(result)},
            "latency_ms": duration_ms,
            "input_tokens": usage.get("input_tokens"),
            "output_tokens": usage.get("output_tokens"),
        }
    )
    if history_id:
        analysis_tasks.attach_history(task_id, history_id)
    _record_agent_telemetry(result, kind, module, task_id)
    finished = analysis_tasks.finish_task(
        task_id, status, result=_task_summary(result), duration_ms=duration_ms
    )
    # status 可能是 success / failed / timeout / needs_clarification 等；
    # 只有 success 记 completed，其余终态统一记 failed，避免成功率虚高。
    _event(
        "task_completed" if status == "success" else "task_failed",
        task_id=task_id,
        module=module,
        status=status,
        duration_ms=duration_ms,
        meta={
            "kind": kind,
            "task_id": task_id,
            "trace_persisted": result.get("trace_persisted"),
            "trace_persist_error": result.get("trace_persist_error"),
            "reliability": (result.get("reliability") or {}).get("overall"),
            "already_finished": not finished,
        },
    )
    return result


def _record_sql_event(mode: str, question: str, result: dict, latency_ms: float) -> None:
    """记录一次 SQL 执行事件，供「SQL 执行成功率」指标使用。

    只统计「确实生成了 SQL」的请求；未命中规则/缺 key 等没有 SQL 的情况不计入分母，
    否则会把产品能力缺口误算成 SQL 执行失败。
    """
    reliability = result.get("reliability") or {}
    blocked = bool(reliability.get("blocked_sql"))
    if not blocked:
        validation = reliability.get("sql_validation")
        if isinstance(validation, dict) and validation.get("passed") is False:
            blocked = True
    # SQL 校验被拦截 / 根本没有 SQL = 没有执行，不能计入「SQL 执行失败」。
    if blocked or not result.get("sql"):
        return
    task_id = result.get("task_id")
    executed_ok = not result.get("error")
    _event(
        "sql_executed",
        task_id=task_id,
        module="ask",
        status="success" if executed_ok else "failed",
        duration_ms=round(latency_ms, 1),
        meta={"mode": mode, "question": question},
    )
    if not executed_ok:
        _event(
            "sql_execution_failed",
            task_id=task_id,
            module="ask",
            status="failed",
            duration_ms=round(latency_ms, 1),
            meta={"mode": mode, "error": result.get("error")},
        )


# ---- 基础 ----
@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "datainsight-studio"}


# ---- 电商运营诊断（原有功能，迁入新结构）----
@app.get("/api/dashboard")
def dashboard() -> dict:
    return get_ecommerce_agent().analyze()


@app.get("/api/report")
def report() -> dict[str, str]:
    return {"report": get_ecommerce_agent().analyze()["report"]}


# ---- SQL Agent（新）----
@app.get("/api/sql-agent/query")
def sql_agent_query(question: str = Query(..., description="自然语言问题")) -> dict:
    start = time.perf_counter()
    result = _run_tracked(
        "sql_query",
        "ask",
        lambda: get_sql_agent().answer(question),
        mode="v1",
        question=question,
    )
    latency_ms = (time.perf_counter() - start) * 1000
    _record_sql_event("v1", question, result, latency_ms)
    return result


@app.get("/api/sql-agent/schema")
def sql_agent_schema() -> dict:
    return {"table": "daily_metrics", "columns": get_schema(), "intents": SUPPORTED_INTENTS}


@app.get("/api/sql-agent/llm")
def sql_agent_llm(question: str = Query(..., description="自然语言问题")) -> dict:
    agent = get_llm_agent()
    if agent is None:
        return AgentResponse(
            question=question,
            mode="llm",
            status="failed",
            suggestions=["切回规则模式 v1", "配置 ANTHROPIC_API_KEY 后重试"],
            error="未设置 ANTHROPIC_API_KEY，第二版 LLM Agent 不可用。请复制 .env.example 为 .env 并填入 key。",
        ).to_dict()
    start = time.perf_counter()
    result = _run_tracked(
        "sql_query",
        "ask",
        lambda: agent.answer(question),
        mode="llm",
        question=question,
    )
    latency_ms = (time.perf_counter() - start) * 1000
    _record_sql_event("llm", question, result, latency_ms)
    return result


@app.get("/api/sql-agent/auto")
def sql_agent_auto(question: str = Query(..., description="自然语言问题")) -> dict:
    """模型调用策略：规则能覆盖就不调用模型，覆盖不了才进 LLM。"""
    route = router.route_question(question)
    agent = get_llm_agent()
    if route["strategy"] == "rule":
        start = time.perf_counter()
        result = _run_tracked(
            "sql_query",
            "ask",
            lambda: get_sql_agent().answer(question),
            mode="auto",
            question=question,
        )
        result["optimization"] = {**(result.get("optimization") or {}), "routing": route}
        _record_sql_event("auto", question, result, (time.perf_counter() - start) * 1000)
        return result
    if agent is None:
        return AgentResponse(
            question=question,
            mode="auto",
            status="unsupported",
            suggestions=[
                "配置 ANTHROPIC_API_KEY 后重试",
                "改用规则可覆盖的问法，例如：最近 7 天各城市 GMV 排名？",
            ],
            answer="规则模式没有覆盖这个问法，且当前未配置 LLM。",
            optimization={"routing": route},
        ).to_dict()
    start = time.perf_counter()
    result = _run_tracked(
        "sql_query",
        "ask",
        lambda: agent.answer(question),
        mode="auto",
        question=question,
    )
    result["optimization"] = {**(result.get("optimization") or {}), "routing": route}
    _record_sql_event("auto", question, result, (time.perf_counter() - start) * 1000)
    return result


# ---- Token 成本 / 缓存 / Prompt 压缩观测 ----
@app.get("/api/cost/report")
def cost_report(days: int = Query(30, ge=1, le=365)) -> dict:
    return cost_tracker.cost_report(days)


@app.get("/api/cost/pricing")
def cost_pricing() -> dict:
    config = load_pricing()
    return {
        "currency": config.currency,
        "unit": config.unit,
        "effective_date": config.effective_date,
        "note": config.note,
        "path": config.path,
        "models": {name: entry.to_dict() for name, entry in config.models.items()},
        "default": config.default.to_dict() if config.default else None,
    }


@app.get("/api/cache/stats")
def cache_stats(days: int = Query(7, ge=1, le=90)) -> dict:
    return cache_manager.cache_report(days)


@app.post("/api/cache/clear")
def cache_clear() -> dict:
    return cache_manager.clear_cache()


@app.get("/api/optimization/prompt")
def optimization_prompt(question: str = Query(..., description="自然语言问题")) -> dict:
    """对比压缩前后的上下文大小；用于人工检查压缩是否丢掉了相关表。"""
    full = prompt_compressor.build_full_context(question)
    optimized = prompt_compressor.compress_context(question, full)
    return {
        "question": question,
        "baseline": {
            "chars": len(full),
            "estimated_tokens": prompt_compressor.estimate_tokens(full),
            "preview": full[:300],
        },
        "optimized": {
            **optimized.to_dict(),
            "preview": optimized.text[:300],
        },
        "estimated_token_saved": max(
            0,
            prompt_compressor.estimate_tokens(full) - optimized.estimated_tokens_after,
        ),
    }


# ---- 数据管理：上传 / 列表 / schema / 删除 / 爬取占位 ----
MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10MB


@app.post("/api/data/upload")
async def data_upload(file: UploadFile = File(...)) -> JSONResponse:
    """上传任意 CSV，自动建表灌数。同名覆盖。"""
    name = os.path.basename(file.filename or "")
    if not name.lower().endswith(".csv"):
        return JSONResponse(
            status_code=400, content={"error": "只支持 .csv 文件"}
        )
    content = await file.read()
    if len(content) > MAX_UPLOAD_BYTES:
        return JSONResponse(
            status_code=413, content={"error": f"文件超过 {MAX_UPLOAD_BYTES // 1024 // 1024}MB 限制"}
        )
    try:
        info = ingest_csv(name, content)
    except ValueError as e:
        return JSONResponse(status_code=400, content={"error": str(e)})
    return JSONResponse(content=info)


@app.get("/api/data/tables")
def data_tables() -> dict:
    return {"tables": list_tables()}


@app.get("/api/data/schema")
def data_schema(table: str = Query(..., description="表名")) -> dict:
    cols = get_table_schema(table)
    if cols is None:
        return JSONResponse(status_code=404, content={"error": f"表 {table} 不存在"})
    return {"table": table, "columns": cols}


@app.delete("/api/data/tables/{name}")
def data_delete(name: str) -> dict:
    ok = drop_table(name)
    if not ok:
        return JSONResponse(status_code=404, content={"error": f"表 {name} 不存在"})
    return {"deleted": name}


@app.post("/api/data/scrape")
def data_scrape() -> JSONResponse:
    """爬取采集功能占位——待开发。"""
    return JSONResponse(
        status_code=501,
        content={"status": "not_implemented", "error": "爬取采集功能待开发"},
    )


# ---- 经营分析：总览 / 漏斗 / 留存 / 多维 ----
@app.get("/api/business/overview")
def business_overview(
    current_days: int = Query(3, ge=1, le=6),
    baseline_days: int = Query(3, ge=1, le=6),
) -> dict:
    # 总览是首页/分析页的看板数据，不是用户显式发起的分析任务，不写入任务账本。
    return get_business_agent().overview(current_days, baseline_days)


@app.get("/api/business/funnel")
def business_funnel(
    days: int = Query(7, ge=1, le=7),
    dimension: str | None = Query("city", description="city / category / 空"),
) -> dict:
    try:
        return _run_tracked(
            "funnel",
            "analysis",
            lambda: get_business_agent().funnel(days, dimension or None),
            mode="business",
            params={"days": days, "dimension": dimension},
        )
    except ValueError as e:
        return JSONResponse(status_code=400, content={"error": str(e)})


@app.get("/api/business/retention")
def business_retention(days: int = Query(7, ge=2, le=7)) -> dict:
    return _run_tracked(
        "retention",
        "analysis",
        lambda: get_business_agent().retention(days),
        mode="business",
        params={"days": days},
    )


@app.get("/api/business/dimension")
def business_dimension(
    metric: str = Query("gmv"),
    dimension: str = Query("city"),
    current_days: int = Query(3, ge=1, le=6),
    baseline_days: int = Query(3, ge=1, le=6),
) -> dict:
    try:
        return _run_tracked(
            "dimension",
            "analysis",
            lambda: get_business_agent().dimension_analysis(
                metric, dimension, current_days, baseline_days
            ),
            mode="business",
            metric=metric,
            params={
                "dimension": dimension,
                "current_days": current_days,
                "baseline_days": baseline_days,
            },
        )
    except ValueError as e:
        return JSONResponse(status_code=400, content={"error": str(e)})


# ---- 经营分析：异动诊断 + 贡献度 ----
@app.get("/api/business/anomaly")
def business_anomaly(
    metric: str = Query("gmv", description="gmv/orders/clicks/impressions"),
    current_days: int = Query(3, ge=1, le=6),
    baseline_days: int = Query(3, ge=1, le=6),
) -> dict:
    try:
        return _run_tracked(
            "anomaly",
            "analysis",
            lambda: get_business_agent().diagnose_anomaly(
                metric, current_days, baseline_days
            ),
            mode="business",
            metric=metric,
            params={"current_days": current_days, "baseline_days": baseline_days},
        )
    except ValueError as e:
        return JSONResponse(status_code=400, content={"error": str(e)})


@app.get("/api/business/segments/users")
def business_user_segments() -> dict:
    return _run_tracked(
        "segmentation",
        "analysis",
        lambda: get_business_agent().segment_users(),
        mode="business",
        metric="users",
    )


@app.get("/api/business/segments/shops")
def business_shop_segments() -> dict:
    return _run_tracked(
        "segmentation",
        "analysis",
        lambda: get_business_agent().segment_shops(),
        mode="business",
        metric="shops",
    )


@app.get("/api/business/experiment")
def business_experiment() -> dict:
    return _run_tracked(
        "ab_experiment",
        "analysis",
        lambda: get_business_agent().analyze_experiment(),
        mode="business",
    )


# ---- 指标口径知识库 ----
@app.get("/api/metrics")
def metrics_list(
    q: str | None = Query(None, description="关键词"),
    category: str | None = Query(None),
) -> dict:
    return {
        "metrics": metrics_catalog.list_metrics(q, category),
        "categories": list(metrics_catalog.CATEGORIES),
        "summary": metrics_catalog.catalog_summary(),
    }


@app.get("/api/metrics/governance/consistency")
def metrics_governance_consistency() -> dict:
    """指标目录公式/来源与 SQL 绑定规则的一致性检查（口径治理入口）。"""
    issues = catalog_rule_consistency()
    return {"passed": not issues, "issues": issues, "count": len(issues)}


@app.get("/api/metrics/{key}")
def metrics_get(key: str) -> dict:
    item = metrics_catalog.get_metric(key)
    if item is None:
        return JSONResponse(status_code=404, content={"error": f"指标 {key} 不存在"})
    return item


# ---- 智能报告 ----
@app.post("/api/reports/generate")
def report_generate(
    report_type: str = Query("weekly", alias="type", description="weekly/experiment/adhoc"),
    metric: str = Query("gmv"),
) -> dict:
    try:
        result = analysis_reports.generate_report(report_type, metric)
    except ValueError as e:
        _event(
            "report_generation_failed",
            module="report",
            status="failed",
            meta={"report_type": report_type, "metric": metric, "error": str(e)},
        )
        return JSONResponse(status_code=400, content={"error": str(e)})
    except Exception as e:
        _event(
            "report_generation_failed",
            module="report",
            status="failed",
            meta={"report_type": report_type, "metric": metric, "error": str(e)},
        )
        raise
    _event(
        "report_generated",
        task_id=result.get("task_id"),
        module="report",
        status="success" if result.get("generation_status") == "complete" else "failed",
        meta={
            "report_type": report_type,
            "metric": metric,
            "report_id": result.get("id"),
            "task_id": result.get("task_id"),
            "evidence_status": result.get("evidence_status"),
            "generation_status": result.get("generation_status"),
            "trace_persisted": result.get("trace_persisted"),
        },
    )
    task_id = result.get("task_id") or result.get("meta", {}).get("task_id")
    history_id = _record(
        {
            "task_id": task_id,
            "kind": "report",
            "mode": "report",
            "metric": metric,
            "answer": result.get("summary"),
            "result": {
                "task_id": task_id,
                "report_id": result.get("id"),
                "title": result.get("title"),
                "report_type": report_type,
            },
        }
    )
    if task_id and history_id:
        analysis_tasks.attach_history(task_id, history_id)
    return result


@app.get("/api/reports")
def reports_list(limit: int = Query(20, ge=1, le=100)) -> dict:
    return {"reports": analysis_reports.list_reports(limit)}


@app.get("/api/reports/{report_id}")
def reports_get(report_id: int) -> dict:
    item = analysis_reports.get_report(report_id)
    if item is None:
        return JSONResponse(status_code=404, content={"error": f"报告 {report_id} 不存在"})
    return item


@app.get("/api/reports/{report_id}/markdown", response_class=PlainTextResponse)
def reports_markdown(report_id: int):
    item = analysis_reports.get_report(report_id)
    if item is None:
        return PlainTextResponse("报告不存在", status_code=404)
    return PlainTextResponse(item["markdown"], media_type="text/markdown; charset=utf-8")


@app.delete("/api/reports/{report_id}")
def reports_delete(report_id: int) -> dict:
    if not analysis_reports.delete_report(report_id):
        return JSONResponse(status_code=404, content={"error": f"报告 {report_id} 不存在"})
    return {"deleted": report_id}


# ---- 产品埋点与反馈（效果评估的数据基础）----
@app.post("/api/product/events", status_code=201)
def product_event(payload: EventIn) -> dict:
    try:
        event_id = telemetry.record_event(payload.model_dump())
    except ValueError as e:
        return JSONResponse(status_code=400, content={"error": str(e)})
    return {"id": event_id}


@app.post("/api/product/feedback", status_code=201)
def product_feedback(payload: FeedbackIn) -> dict:
    try:
        feedback_id = telemetry.record_feedback(payload.model_dump())
    except ValueError as e:
        return JSONResponse(status_code=400, content={"error": str(e)})
    _event(
        "feedback_submitted",
        module="feedback",
        meta={
            "feedback_id": feedback_id,
            "target_type": payload.target_type,
            "target_id": payload.target_id,
            "rating": payload.rating,
            "helpful": payload.helpful,
        },
    )
    return {"id": feedback_id}


@app.get("/api/product/metrics")
def product_metrics(days: int = Query(30, ge=1, le=365)) -> dict:
    return telemetry.product_metrics(days)


@app.get("/api/product/feedback")
def product_feedback_list(limit: int = Query(20, ge=1, le=200)) -> dict:
    return {"feedback": telemetry.list_feedback(limit)}


# ---- 统一分析任务 / 报告追踪 ----
@app.get("/api/tasks")
def tasks_list(
    limit: int = Query(50, ge=1, le=200),
    kind: str | None = Query(None, description="sql_query / anomaly / funnel / retention / report 等"),
) -> dict:
    return {"tasks": analysis_tasks.list_tasks(limit, kind)}


@app.get("/api/tasks/{task_id}")
def tasks_get(task_id: str) -> dict:
    item = analysis_tasks.get_task(task_id)
    if item is None:
        return JSONResponse(status_code=404, content={"error": f"任务 {task_id} 不存在"})
    if item.get("history_id"):
        item["history"] = analysis_history.get_history(item["history_id"])
    if item.get("report_id"):
        item["report"] = analysis_reports.get_report(item["report_id"])
    if item.get("trace_id"):
        item["trace"] = trace_repository.get_trace(item["trace_id"])
    return item


# ---- Agent 执行 Trace（可审计的分析过程）----
@app.get("/api/traces")
def traces_list(
    limit: int = Query(50, ge=1, le=200),
    status: str | None = Query(None, description="success / failed / needs_review 等"),
    days: int = Query(7, ge=1, le=90),
) -> dict:
    return {
        "traces": trace_repository.list_traces(limit, status),
        "summary": trace_repository.trace_summary(days),
    }


@app.get("/api/traces/{trace_id}")
def traces_get(trace_id: str) -> dict:
    item = trace_repository.get_trace(trace_id)
    if item is None:
        return JSONResponse(status_code=404, content={"error": f"Trace {trace_id} 不存在"})
    if item.get("task_id"):
        item["task"] = analysis_tasks.get_task(item["task_id"])
    return item


@app.delete("/api/traces/{trace_id}")
def traces_delete(trace_id: str) -> dict:
    if not trace_repository.delete_trace(trace_id):
        return JSONResponse(status_code=404, content={"error": f"Trace {trace_id} 不存在"})
    return {"deleted": trace_id}


# ---- 分析任务历史 / 报告追踪 ----
@app.get("/api/analysis/history")
def analysis_history_list(limit: int = Query(50, ge=1, le=200)) -> dict:
    return {"history": analysis_history.list_history(limit)}


@app.get("/api/analysis/history/{history_id}")
def analysis_history_get(history_id: int) -> dict:
    item = analysis_history.get_history(history_id)
    if item is None:
        return JSONResponse(status_code=404, content={"error": f"记录 {history_id} 不存在"})
    return item


@app.delete("/api/analysis/history")
def analysis_history_clear() -> dict:
    return {"deleted": analysis_history.clear_history()}


# ---- 60 条 Benchmark / 对照实验 ----
@app.get("/api/benchmark")
def benchmark_meta() -> dict:
    data = load_benchmark()
    return {
        "name": data["name"],
        "version": data.get("version"),
        "description": data.get("description"),
        "num_cases": len(data["cases"]),
        "categories": data.get("categories"),
        "cases": [
            {
                "id": c["id"],
                "category": c["category"],
                "question": c["question"],
                "difficulty": c.get("difficulty"),
            }
            for c in data["cases"]
        ],
    }


@app.post("/api/benchmark/run")
def benchmark_run(
    mode: str = Query("oracle", description="oracle / v1 / llm"),
    limit: int | None = Query(None, ge=1, le=60),
) -> dict:
    if mode == "oracle":
        suite = run_oracle_suite(limit)
    elif mode == "v1":
        suite = run_v1_suite(limit)
    elif mode == "llm":
        suite = run_llm_suite(limit or 5)
        if suite is None:
            return JSONResponse(
                status_code=400,
                content={"error": "未设置 ANTHROPIC_API_KEY，无法运行 LLM 评测"},
            )
    else:
        return JSONResponse(status_code=400, content={"error": "mode 只能是 oracle / v1 / llm"})
    run_id = eval_report.record_run(suite)
    return {"run_id": run_id, **suite}


@app.post("/api/experiments/optimization")
def experiment_optimization(limit: int | None = Query(None, ge=1, le=60)) -> dict:
    return run_optimization_experiment(limit)


@app.post("/api/experiments/guardrail")
def experiment_guardrail() -> dict:
    return run_guardrail_ab()


@app.get("/api/experiments/results/{name}")
def experiment_result(name: str) -> dict:
    allowed = {"benchmark_oracle", "benchmark_v1", "benchmark_llm", "optimization", "guardrail_ab"}
    if name not in allowed:
        return JSONResponse(status_code=404, content={"error": f"实验结果 {name} 不存在"})
    path = RESULTS_DIR / f"{name}.json"
    if not path.exists():
        return JSONResponse(status_code=404, content={"error": f"尚未生成 {name} 结果，请先运行实验"})
    import json

    return json.loads(path.read_text(encoding="utf-8"))


# ---- AI 评测工作台 ----
@app.get("/api/eval/runs")
def eval_runs() -> dict:
    return eval_report.compare_runs()


@app.get("/api/eval/runs/{run_id}")
def eval_run_detail(run_id: int) -> dict:
    item = eval_report.get_run(run_id)
    if item is None:
        return JSONResponse(status_code=404, content={"error": f"run {run_id} 不存在"})
    return item


@app.post("/api/eval/run")
def eval_run(
    mode: str = Query(
        "v1", description="v1 免 key；llm 需 ANTHROPIC_API_KEY；product 跑分析一致性"
    )
) -> dict:
    """触发一次评测并落库，返回 run 详情。v1 / product 免 key 可随时跑。"""
    if mode == "v1":
        from evaluation.run_eval import run_v1_suite

        suite = run_v1_suite()
        suite["label"] = "v1 手写 SQL"
    elif mode == "llm":
        from evaluation.run_eval import run_llm_suite

        suite = run_llm_suite()
        if suite is None:
            return JSONResponse(
                status_code=400,
                content={"error": "未设置 ANTHROPIC_API_KEY，无法跑 LLM 评测"},
            )
        suite["label"] = f"v2 LLM（{suite['model']}）"
    elif mode == "product":
        from evaluation.product_cases import run_product_suite

        suite = run_product_suite()
    else:
        return JSONResponse(status_code=400, content={"error": "mode 只能是 v1 / llm / product"})

    run_id = eval_report.record_run(suite)
    return {"run_id": run_id, **eval_report.get_run(run_id)}


# ---- 前端页面 ----
if FRONTEND_DIR.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIR), name="assets")

# 产品工作台（高保真可点击原型，也是实际使用界面）
if PRODUCT_DIR.exists():
    app.mount("/product", StaticFiles(directory=PRODUCT_DIR, html=True), name="product")


@app.get("/", include_in_schema=False)
def index():
    if PRODUCT_DIR.exists():
        return RedirectResponse("/product/")
    return FileResponse(FRONTEND_DIR / "sql_agent.html")


@app.get("/legacy/sql-agent", include_in_schema=False)
def legacy_sql_agent() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "sql_agent.html")


@app.get("/ecommerce", include_in_schema=False)
def ecommerce_page() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "ecommerce.html")


@app.get("/business", include_in_schema=False)
def business_page() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "business.html")
