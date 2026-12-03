from __future__ import annotations

import pytest

from backend.database.connection import init_db
from backend.database.upload import ingest_csv
from backend.tools.sql_executor import (
    QueryTimeoutError,
    UnsafeQueryError,
    execute_query,
    run_query,
)


def setup_module(module) -> None:
    init_db()


def _csv() -> bytes:
    return "name,amount\n甲,10\n乙,20\n".encode("utf-8")


# ---- 合法查询必须能通过 authorizer ----

@pytest.mark.parametrize(
    "sql",
    [
        "SELECT SUM(gmv) AS total FROM daily_metrics",
        "WITH x AS (SELECT city, SUM(gmv) AS g FROM daily_metrics GROUP BY city) "
        "SELECT * FROM x ORDER BY g DESC LIMIT 2",
        "SELECT a.city, b.category FROM daily_metrics a "
        "JOIN daily_metrics b ON a.date = b.date AND a.city = b.city LIMIT 1",
        "SELECT * FROM (SELECT city, SUM(gmv) AS g FROM daily_metrics GROUP BY city) t LIMIT 2",
        "SELECT a.city, b.category FROM daily_metrics a, daily_metrics b "
        "WHERE a.date = b.date AND a.city = b.city LIMIT 1",
        'SELECT "city", SUM("gmv") FROM "daily_metrics" GROUP BY "city" LIMIT 2',
        "SELECT [city], SUM([gmv]) FROM [daily_metrics] GROUP BY [city] LIMIT 2",
        "SELECT * FROM user_orders LIMIT 2",
        "WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM c WHERE x < 5) "
        "SELECT COUNT(*) AS n FROM c",
    ],
)
def test_authorizer_allows_safe_select_shapes(sql: str) -> None:
    result = run_query(sql)
    assert result.rows


def test_uploaded_table_is_queryable_but_write_is_blocked() -> None:
    info = ingest_csv("security_upload.csv", _csv())
    table = info["table_name"]
    rows = execute_query(f'SELECT name FROM "{table}" ORDER BY amount DESC')
    assert [r["name"] for r in rows] == ["乙", "甲"]

    with pytest.raises(UnsafeQueryError):
        execute_query(f'DELETE FROM "{table}"')
    with pytest.raises(UnsafeQueryError):
        execute_query(f'UPDATE "{table}" SET amount = 0')


# ---- 写操作 / DDL / 多语句 / 内部表 ----

@pytest.mark.parametrize(
    "sql",
    [
        "INSERT INTO daily_metrics VALUES ('x','x','x',0,0,0,0)",
        "UPDATE daily_metrics SET gmv = 0",
        "DELETE FROM daily_metrics",
        "DROP TABLE daily_metrics",
        "ALTER TABLE daily_metrics ADD COLUMN x TEXT",
        "CREATE TABLE hack (id INTEGER)",
        "ATTACH DATABASE 'x.db' AS x",
        "DETACH DATABASE x",
        "PRAGMA table_info(daily_metrics)",
        "SELECT 1; DELETE FROM daily_metrics",
        "SELECT * FROM sqlite_master",
        "SELECT * FROM _meta_tables",
        "SELECT 1 FROM daily_metrics, _meta_tables LIMIT 1",
        "SELECT * FROM table_that_does_not_exist",
    ],
)
def test_dangerous_sql_is_rejected(sql: str) -> None:
    with pytest.raises(UnsafeQueryError):
        execute_query(sql)


def test_string_literal_mentioning_delete_is_still_safe() -> None:
    rows = execute_query("SELECT 'DELETE FROM daily_metrics' AS note")
    assert rows[0]["note"].startswith("DELETE")


# ---- 资源上限 ----

def test_row_cap_marks_truncated() -> None:
    result = run_query("SELECT * FROM daily_metrics", max_rows=3)
    assert len(result.rows) == 3
    assert result.truncated is True


def test_invalid_limits_are_rejected() -> None:
    for kwargs in (
        {"max_rows": 0},
        {"max_rows": 100_001},
        {"timeout_seconds": 0},
        {"timeout_seconds": -1},
    ):
        with pytest.raises(ValueError):
            run_query("SELECT 1", **kwargs)


def test_timeout_raises_explicit_exception() -> None:
    slow = (
        "WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM c WHERE x < 100000000) "
        "SELECT COUNT(*) FROM c"
    )
    with pytest.raises(QueryTimeoutError):
        run_query(slow, timeout_seconds=0.1)
