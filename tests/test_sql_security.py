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


# ---- 2.1 复杂 CTE：同名、嵌套、递归 ----

def test_cte_same_name_as_table_uses_cte_not_table() -> None:
    """CTE 与真实表同名时，authorizer 应放行（SQLite 用 CTE 覆盖表）。"""
    result = run_query(
        "WITH daily_metrics AS (SELECT 1 AS x) SELECT * FROM daily_metrics"
    )
    assert result.rows[0]["x"] == 1


def test_nested_cte_chains_correctly() -> None:
    """多层嵌套 CTE：每一层都应能执行。"""
    result = run_query(
        "WITH a AS (SELECT city, SUM(gmv) AS g FROM daily_metrics GROUP BY city), "
        "b AS (SELECT city, g * 2 AS g2 FROM a) "
        "SELECT city FROM b WHERE g2 > 0 LIMIT 1"
    )
    assert result.rows


def test_multiple_ctes() -> None:
    """多个逗号分隔的 CTE 都应能执行。"""
    result = run_query(
        "WITH x AS (SELECT COUNT(*) AS n FROM daily_metrics), "
        "y AS (SELECT MAX(gmv) AS m FROM daily_metrics) "
        "SELECT x.n, y.m FROM x, y"
    )
    assert result.rows


# ---- 2.2 视图底层表授权 ----

def test_view_querying_underlying_table_succeeds() -> None:
    """视图 user_orders 应能查询——authorizer 检查的是底层表 orders。"""
    result = run_query("SELECT COUNT(*) AS n FROM user_orders")
    assert result.rows[0]["n"] > 0


# ---- 3.1 命名参数占位符 ----

def test_named_parameter_placeholder_is_supported() -> None:
    """SQLite 支持 :name / @name / ?NNN 占位符。"""
    # 只测试 ? 占位符（当前 Agent 只用 ?），但校验不应因占位符计数错误而拒绝
    result = run_query("SELECT COUNT(*) AS n FROM daily_metrics WHERE city = ?", ("天津",))
    assert result.rows[0]["n"] > 0


# ---- 2.3 函数白名单 ----

def test_load_extension_function_is_blocked() -> None:
    """load_extension 不在白名单中，应被拒绝。"""
    with pytest.raises(UnsafeQueryError):
        execute_query("SELECT load_extension('evil.dll')")


def test_allowed_functions_execute_correctly() -> None:
    """白名单内的函数应能正常执行。"""
    rows = execute_query("SELECT ROUND(SUM(gmv), 2) AS total FROM daily_metrics")
    assert rows[0]["total"] > 0


# ---- 2.5 authorizer 异常后清理 ----

def test_authorizer_cleared_after_exception() -> None:
    """执行异常后 authorizer 应被清理，不影响后续查询。"""
    try:
        run_query("SELECT * FROM nonexistent_table_xyz")
    except UnsafeQueryError:
        pass
    # 后续正常查询应不受影响
    result = run_query("SELECT 1 AS x")
    assert result.rows[0]["x"] == 1


# ---- 2.6 fail-closed：无法读取表清单时拒绝 ----

def test_fail_closed_when_table_list_unavailable(monkeypatch) -> None:
    """当 _allowed_table_names 返回 None 时，执行器应拒绝执行。"""
    import backend.tools.sql_executor as ex

    def _none(conn):
        return None

    monkeypatch.setattr(ex, "_allowed_table_names", _none)
    with pytest.raises(UnsafeQueryError, match="fail-closed"):
        run_query("SELECT 1")


# ---- 2.2 视图底层内部表必须被拒绝 ----

def test_view_over_internal_table_is_blocked() -> None:
    """用户可以通过视图间接引用内部表，authorizer 必须在底层表读取时拒绝。"""
    from backend.database.connection import get_connection
    from backend.tools.sql_executor import UnsafeQueryError

    conn = get_connection()
    try:
        conn.execute("DROP VIEW IF EXISTS leak_internal_view")
        conn.execute("CREATE VIEW leak_internal_view AS SELECT * FROM _meta_tables")
        conn.commit()
    finally:
        conn.close()
    try:
        with pytest.raises(UnsafeQueryError):
            execute_query("SELECT * FROM leak_internal_view")
    finally:
        conn = get_connection()
        try:
            conn.execute("DROP VIEW IF EXISTS leak_internal_view")
            conn.commit()
        finally:
            conn.close()


def test_nested_view_over_normal_table_is_allowed() -> None:
    """嵌套视图引用正常表应可查询。"""
    from backend.database.connection import get_connection

    conn = get_connection()
    try:
        conn.execute("DROP VIEW IF EXISTS daily_view_inner")
        conn.execute("DROP VIEW IF EXISTS daily_view_outer")
        conn.execute("CREATE VIEW daily_view_inner AS SELECT city, gmv FROM daily_metrics")
        conn.execute("CREATE VIEW daily_view_outer AS SELECT city, SUM(gmv) AS g FROM daily_view_inner GROUP BY city")
        conn.commit()
    finally:
        conn.close()
    try:
        rows = execute_query("SELECT * FROM daily_view_outer")
        assert rows
    finally:
        conn = get_connection()
        try:
            conn.execute("DROP VIEW IF EXISTS daily_view_outer")
            conn.execute("DROP VIEW IF EXISTS daily_view_inner")
            conn.commit()
        finally:
            conn.close()


# ---- 3.1 参数占位符：? / ?NNN / :name / @name ----

def test_placeholder_forms_are_counted() -> None:
    from backend.validators.sql_validator import _count_placeholders, mask_sql

    assert _count_placeholders(mask_sql("SELECT ? AS a")) == 1
    assert _count_placeholders(mask_sql("SELECT ?1 AS a, ?2 AS b")) == 2
    assert _count_placeholders(mask_sql("SELECT :city AS a")) == 1
    assert _count_placeholders(mask_sql("SELECT @city AS a")) == 1
    # 同名命名参数只占一个槽位
    assert _count_placeholders(mask_sql("SELECT :x AS a, :x AS b")) == 1
    # 字符串里的 ? 不应计数
    assert _count_placeholders(mask_sql("SELECT '?' AS a")) == 0


def test_named_parameter_query_executes() -> None:
    result = run_query("SELECT :city AS city", {"city": "天津"})
    assert result.rows[0]["city"] == "天津"


# ---- 最终收尾：参数绑定 / 副作用函数 / 清理与并发 ----

def test_missing_parameter_is_rejected_explicitly() -> None:
    with pytest.raises(ValueError, match="参数"):
        run_query("SELECT :city AS city")


def test_extra_parameter_is_rejected_explicitly() -> None:
    with pytest.raises(ValueError, match="参数"):
        run_query("SELECT ? AS x", (1, 2))


def test_numbered_parameter_binding() -> None:
    assert execute_query("SELECT ?1 AS x", (7,))[0]["x"] == 7
    assert execute_query("SELECT ?5 AS x", (1, 2, 3, 4, 5))[0]["x"] == 5
    with pytest.raises(ValueError, match="参数"):
        run_query("SELECT ?5 AS x", (1, 2))


def test_named_parameter_missing_key_is_rejected() -> None:
    with pytest.raises(ValueError, match="参数"):
        run_query("SELECT :city AS city", {"other": "x"})


def test_unsupported_parameter_type_is_rejected() -> None:
    with pytest.raises(ValueError, match="参数"):
        run_query("SELECT ? AS x", (object(),))


def test_side_effect_functions_are_blocked() -> None:
    for sql in (
        "SELECT load_extension('evil.dll')",
        "SELECT writefile('/tmp/x', 'data')",
        "SELECT readfile('/etc/passwd')",
    ):
        with pytest.raises(UnsafeQueryError):
            execute_query(sql)


def test_common_safe_functions_and_like_are_allowed() -> None:
    rows = execute_query(
        "SELECT ABS(-1) AS a, LENGTH('abc') AS b, "
        "STRFTIME('%Y', '2026-01-01') AS c"
    )
    assert rows[0]["a"] == 1
    assert rows[0]["b"] == 3
    assert rows[0]["c"] == "2026"
    like_rows = execute_query("SELECT city FROM daily_metrics WHERE city LIKE '天%' LIMIT 1")
    assert like_rows


def test_cte_cannot_shadow_forbidden_internal_table() -> None:
    with pytest.raises(UnsafeQueryError):
        execute_query(
            "WITH _meta_tables AS (SELECT 1 AS x) SELECT * FROM _meta_tables"
        )


def test_timeout_cleanup_allows_subsequent_query() -> None:
    slow = (
        "WITH RECURSIVE c(x) AS (SELECT 1 UNION ALL SELECT x + 1 FROM c WHERE x < 100000000) "
        "SELECT COUNT(*) FROM c"
    )
    with pytest.raises(QueryTimeoutError):
        run_query(slow, timeout_seconds=0.1)
    assert execute_query("SELECT 1 AS x")[0]["x"] == 1


def test_connection_closed_after_success_and_failure(monkeypatch) -> None:
    import backend.tools.sql_executor as ex
    from backend.database.connection import get_connection

    class _Tracked:
        def __init__(self) -> None:
            self._conn = get_connection()
            self.closed = False

        def __getattr__(self, name: str):
            return getattr(self._conn, name)

        def close(self) -> None:
            self.closed = True
            self._conn.close()

    tracked = _Tracked()
    monkeypatch.setattr(ex, "get_connection", lambda: tracked)
    result = run_query("SELECT 1 AS x")
    assert result.rows[0]["x"] == 1
    assert tracked.closed is True

    tracked2 = _Tracked()
    monkeypatch.setattr(ex, "get_connection", lambda: tracked2)
    with pytest.raises(Exception):
        run_query("SELECT * FROM missing_table_xyz")
    assert tracked2.closed is True


def test_concurrent_queries_do_not_cross_contaminate() -> None:
    from concurrent.futures import ThreadPoolExecutor

    def safe(i: int) -> int:
        return run_query(f"SELECT {i} AS x").rows[0]["x"]

    def blocked() -> bool:
        try:
            run_query("DELETE FROM daily_metrics")
        except UnsafeQueryError:
            return True
        return False

    with ThreadPoolExecutor(max_workers=5) as pool:
        values = list(pool.map(safe, range(5)))
        assert values == [0, 1, 2, 3, 4]
        assert list(pool.map(lambda _: blocked(), range(5))) == [True] * 5
