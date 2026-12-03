from __future__ import annotations

from backend.database.connection import init_db
from backend.database.upload import (
    drop_table,
    ingest_csv,
    list_tables,
)
from backend.tools.sql_executor import execute_query
from rag.knowledge import build_dynamic_schema_context


def setup_module(module) -> None:
    init_db()


def _csv(name: str) -> bytes:
    return (
        b"name,age,score,joined\n"
        b"\xe5\xbc\xa0\xe4\xb8\x89,28,89.5,2026-09-01\n"
        b"\xe6\x9d\x8e\xe5\x9b\x9b,35,76,2026-08-15\n"
        b"\xe7\x8e\x8b\xe4\xba\x94,42,90.0,2026-07-20\n"
    )


def test_infer_and_query_uploaded_table() -> None:
    info = ingest_csv("members.csv", _csv("members"))
    assert info["row_count"] == 3
    col_types = {c["name"]: c["type"] for c in info["columns"]}
    assert col_types["age"] == "INTEGER"
    assert col_types["score"] == "REAL"
    assert col_types["name"] == "TEXT"
    # joined 是日期列
    joined = next(c for c in info["columns"] if c["name"] == "joined")
    assert joined["date_format"] is not None

    tables = list_tables()
    names = [t["table_name"] for t in tables]
    assert "daily_metrics" in names  # 内置仍在
    assert info["table_name"] in names

    rows = execute_query(f'SELECT name FROM "{info["table_name"]}" ORDER BY age')
    assert [r["name"] for r in rows] == ["张三", "李四", "王五"]


def test_reupload_same_name_overwrites() -> None:
    ingest_csv("members.csv", _csv("members"))
    info2 = ingest_csv("members.csv", _csv("members"))
    # 不会出现两个同名上传表
    uploads = [t for t in list_tables() if t["table_name"] == info2["table_name"]]
    assert len(uploads) == 1


def test_drop_table() -> None:
    info = ingest_csv("temp_drop.csv", _csv("temp_drop"))
    assert drop_table("temp_drop") is True
    assert drop_table("temp_drop") is False  # 已删
    names = [t["table_name"] for t in list_tables()]
    assert info["table_name"] not in names


def test_dynamic_schema_context_contains_uploaded_table() -> None:
    info = ingest_csv("ctx_demo.csv", _csv("ctx_demo"))
    ctx = build_dynamic_schema_context()
    assert info["table_name"] in ctx
    assert "joined" in ctx


def test_upload_rejects_duplicate_or_empty_headers() -> None:
    import pytest

    with pytest.raises(ValueError):
        ingest_csv("bad.csv", b"a,a\n1,2\n")
    with pytest.raises(ValueError):
        ingest_csv("bad.csv", b"a,,c\n1,2,3\n")


def test_upload_converts_nan_and_invalid_numbers_to_null() -> None:
    info = ingest_csv("dirty.csv", b"id,amount\n1,NaN\n2,Infinity\n3,5\n")
    rows = execute_query(f'SELECT amount FROM "{info["table_name"]}" ORDER BY id')
    assert rows[0]["amount"] is None
    assert rows[1]["amount"] is None
    assert rows[2]["amount"] == 5


def test_execute_query_blocks_writes_to_uploaded_table() -> None:
    from backend.tools.sql_executor import UnsafeQueryError

    info = ingest_csv("safe_demo.csv", _csv("safe_demo"))
    try:
        execute_query(f'DELETE FROM "{info["table_name"]}"')
        assert False, "应被拒绝"
    except UnsafeQueryError:
        pass
