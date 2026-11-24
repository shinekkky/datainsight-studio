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
from backend.agents.sql_agent import SUPPORTED_INTENTS, SqlAgent
from backend.analysis import history as analysis_history
from backend.analysis import metrics_catalog
from backend.analysis import reports as analysis_reports
from backend.analysis import telemetry
from backend.database.connection import init_db
from backend.database.upload import drop_table, get_table_schema, ingest_csv, list_tables
from backend.evaluation import report as eval_report
from backend.services.data_loader import load_data
from backend.tools.sql_executor import get_schema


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
    version="2.0.0",
    lifespan=lifespan,
)


class EventIn(BaseModel):
    event: str
    session_id: str | None = None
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


def _record(entry: dict) -> None:
    """把一次分析写入历史（失败不阻断主流程）。"""
    try:
        analysis_history.record_history(entry)
    except Exception:
        pass


def _record_sql_event(mode: str, question: str, result: dict, latency_ms: float) -> None:
    """记录一次 SQL 执行事件，供「SQL 执行成功率」指标使用。

    只统计「确实生成了 SQL」的请求；未命中规则/缺 key 等没有 SQL 的情况不计入分母，
    否则会把产品能力缺口误算成 SQL 执行失败。
    """
    if not result.get("sql") and not result.get("error"):
        return
    try:
        telemetry.record_event(
            {
                "event": "sql_executed",
                "module": "ask",
                "status": "success" if result.get("sql") and not result.get("error") else "failed",
                "duration_ms": round(latency_ms, 1),
                "meta": {"mode": mode, "question": question},
            }
        )
    except Exception:
        pass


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
    result = get_sql_agent().answer(question)
    latency_ms = (time.perf_counter() - start) * 1000
    _record(
        {
            "kind": "sql_query",
            "mode": "v1",
            "question": question,
            "sql": result.get("sql"),
            "answer": result.get("answer"),
            "latency_ms": round(latency_ms, 1),
        }
    )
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
            error="未设置 ANTHROPIC_API_KEY，第二版 LLM Agent 不可用。请复制 .env.example 为 .env 并填入 key。",
        ).to_dict()
    start = time.perf_counter()
    result = agent.answer(question)
    latency_ms = (time.perf_counter() - start) * 1000
    usage = result.get("usage") or {}
    _record(
        {
            "kind": "sql_query",
            "mode": "llm",
            "question": question,
            "sql": result.get("sql"),
            "answer": result.get("answer"),
            "latency_ms": round(latency_ms, 1),
            "input_tokens": usage.get("input_tokens"),
            "output_tokens": usage.get("output_tokens"),
        }
    )
    _record_sql_event("llm", question, result, latency_ms)
    return result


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
    return get_business_agent().overview(current_days, baseline_days)


@app.get("/api/business/funnel")
def business_funnel(
    days: int = Query(7, ge=1, le=7),
    dimension: str | None = Query("city", description="city / category / 空"),
) -> dict:
    try:
        return get_business_agent().funnel(days, dimension or None)
    except ValueError as e:
        return JSONResponse(status_code=400, content={"error": str(e)})


@app.get("/api/business/retention")
def business_retention(days: int = Query(7, ge=2, le=7)) -> dict:
    return get_business_agent().retention(days)


@app.get("/api/business/dimension")
def business_dimension(
    metric: str = Query("gmv"),
    dimension: str = Query("city"),
    current_days: int = Query(3, ge=1, le=6),
    baseline_days: int = Query(3, ge=1, le=6),
) -> dict:
    try:
        return get_business_agent().dimension_analysis(
            metric, dimension, current_days, baseline_days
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
        result = get_business_agent().diagnose_anomaly(metric, current_days, baseline_days)
    except ValueError as e:
        return JSONResponse(status_code=400, content={"error": str(e)})
    _record(
        {
            "kind": "anomaly",
            "mode": "business",
            "metric": metric,
            "answer": result.get("answer"),
            "result": {
                "change": result.get("change"),
                "top_drivers": result.get("top_drivers"),
            },
        }
    )
    return result


@app.get("/api/business/segments/users")
def business_user_segments() -> dict:
    result = get_business_agent().segment_users()
    _record({"kind": "segmentation", "mode": "business", "metric": "users", "answer": result.get("answer")})
    return result


@app.get("/api/business/segments/shops")
def business_shop_segments() -> dict:
    result = get_business_agent().segment_shops()
    _record({"kind": "segmentation", "mode": "business", "metric": "shops", "answer": result.get("answer")})
    return result


@app.get("/api/business/experiment")
def business_experiment() -> dict:
    result = get_business_agent().analyze_experiment()
    _record({"kind": "ab_experiment", "mode": "business", "answer": result.get("answer")})
    return result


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
        return JSONResponse(status_code=400, content={"error": str(e)})
    _record(
        {
            "kind": "report",
            "mode": "report",
            "metric": metric,
            "answer": result.get("summary"),
            "result": {
                "report_id": result.get("id"),
                "title": result.get("title"),
                "report_type": report_type,
            },
        }
    )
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
    return {"id": feedback_id}


@app.get("/api/product/metrics")
def product_metrics(days: int = Query(30, ge=1, le=365)) -> dict:
    return telemetry.product_metrics(days)


@app.get("/api/product/feedback")
def product_feedback_list(limit: int = Query(20, ge=1, le=200)) -> dict:
    return {"feedback": telemetry.list_feedback(limit)}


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
