from __future__ import annotations

from contextlib import asynccontextmanager
from functools import lru_cache
from pathlib import Path
import os

from dotenv import load_dotenv
from fastapi import FastAPI, File, Query, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.agents.ecommerce_ops import EcommerceOpsAgent
from backend.agents.llm_sql_agent import LlmSqlAgent
from backend.agents.sql_agent import SUPPORTED_INTENTS, SqlAgent
from backend.database.connection import init_db
from backend.database.upload import drop_table, get_table_schema, ingest_csv, list_tables
from backend.services.data_loader import load_data
from backend.tools.sql_executor import get_schema


BASE_DIR = Path(__file__).resolve().parents[2]
FRONTEND_DIR = BASE_DIR / "frontend"

load_dotenv(BASE_DIR / ".env")


@asynccontextmanager
async def lifespan(app: FastAPI):
    result = init_db()
    print(f"[startup] daily_metrics 行数：{result['rows']}（本次新灌入 {result['inserted']}）")
    yield


app = FastAPI(
    title="DataInsight-Agent",
    description="本地生活平台 SQL Agent —— 第一版手写 SQL，第二版接 LLM 自动生成 SQL。",
    version="0.1.0",
    lifespan=lifespan,
)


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


# ---- 基础 ----
@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "service": "datainsight-agent"}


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
    return get_sql_agent().answer(question)


@app.get("/api/sql-agent/schema")
def sql_agent_schema() -> dict:
    return {"table": "daily_metrics", "columns": get_schema(), "intents": SUPPORTED_INTENTS}


@app.get("/api/sql-agent/llm")
def sql_agent_llm(question: str = Query(..., description="自然语言问题")) -> dict:
    agent = get_llm_agent()
    if agent is None:
        return {
            "question": question,
            "mode": "llm",
            "error": "未设置 ANTHROPIC_API_KEY，第二版 LLM Agent 不可用。请复制 .env.example 为 .env 并填入 key。",
            "steps": [],
            "answer": "",
        }
    return agent.answer(question)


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


# ---- 前端页面 ----
if FRONTEND_DIR.exists():
    app.mount("/assets", StaticFiles(directory=FRONTEND_DIR), name="assets")


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "sql_agent.html")


@app.get("/ecommerce", include_in_schema=False)
def ecommerce_page() -> FileResponse:
    return FileResponse(FRONTEND_DIR / "ecommerce.html")
