from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass, field
from typing import Any

from backend.database.connection import get_connection
from backend.validators.metric_bindings import (
    SLOW_TABLES,
    BindingResult,
    evaluate_metric_binding,
    primary_metric_for_question,
    rules_for,
)

"""SQL 安全与口径校验（模块一 · 第一层到第三层）。

执行器里的正则是**前置诊断**，不是唯一防线；真正执行时由
tools.sql_executor 安装 SQLite authorizer 做强制约束。这里把校验拆成三层，
每层都产出结构化 issue，既能阻断危险 SQL，也能作为 Trace / 评测的证据：

1. syntax   —— 只读、单语句、无危险关键字、表在授权清单内
2. scope    —— 大表无时间过滤、无 LIMIT、SELECT * 等范围风险（预警，不阻断）
3. semantics—— 用户问的指标与 SQL 实际读取的表/列是否一致（错误，阻断）

设计取舍：
- 判定结果不是布尔值，而是 issue 列表 + 结构化的 metric_binding。
- 字符串字面量和注释会先被掩码再分析，避免误判。
- 表/列引用优先从 SQLite 编译计划（authorizer）收集，能正确处理
  CTE、JOIN、子查询、逗号连接、双引号/方括号标识符；正则只做失败兜底。
- 无法确认指标口径时返回 unknown（warning），而不是强行通过。
"""

# 写操作与 DDL：只允许 SELECT / WITH 开头，其余一律拒绝
_DANGEROUS = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|ATTACH|DETACH|PRAGMA|REPLACE|"
    r"VACUUM|REINDEX|TRUNCATE|GRANT|REVOKE)\b",
    re.IGNORECASE,
)
_READ_START = re.compile(r"^\s*(SELECT|WITH)\b", re.IGNORECASE)
_TABLE_REF = re.compile(
    r"\b(?:FROM|JOIN)\s+"
    r"(\"[^\"]+\"|`[^`]+`|\[[^\]]+\]|[A-Za-z_一-鿿][\w$一-鿿]*)"
    r"(?:\s*\.\s*(\"[^\"]+\"|`[^`]+`|\[[^\]]+\]|[A-Za-z_一-鿿][\w$一-鿿]*))?",
    re.IGNORECASE,
)
_CTE_NAME = re.compile(
    r"(?:\bWITH\s+(?:RECURSIVE\s+)?|,)\s*([A-Za-z_][\w$]*)"
    r"(?:\s*\([^)]*\))?\s+AS\s*\(",
    re.IGNORECASE,
)
_LIMIT = re.compile(r"\bLIMIT\s+\d+", re.IGNORECASE)
_AGGREGATE = re.compile(r"\b(COUNT|SUM|AVG|MIN|MAX|GROUP\s+BY)\b", re.IGNORECASE)
_SELECT_STAR = re.compile(r"\bSELECT\s+(?:DISTINCT\s+)?\*", re.IGNORECASE)
_TIME_FILTER = re.compile(
    r"\b(date|time|day|month|year|week|_at|_date|_time|strftime)\b", re.IGNORECASE
)
_INTERNAL_TABLES = frozenset(
    {
        "_meta_tables",
        "sqlite_sequence",
        "sqlite_master",
        "sqlite_schema",
        "sqlite_temp_master",
        "sqlite_temp_schema",
    }
)


@dataclass
class ValidationIssue:
    layer: str  # syntax | scope | semantics
    code: str
    message: str
    severity: str = "error"  # error | warning

    def to_dict(self) -> dict[str, str]:
        return {
            "layer": self.layer,
            "code": self.code,
            "message": self.message,
            "severity": self.severity,
        }


@dataclass
class SQLValidationReport:
    sql: str
    issues: list[ValidationIssue] = field(default_factory=list)
    tables: list[str] = field(default_factory=list)
    metric: str | None = None
    metric_binding: dict[str, Any] | None = None
    metric_bindings: list[dict[str, Any]] = field(default_factory=list)
    field_binding_status: str = "not_applicable"
    formula_status: str = "not_applicable"
    semantic_status: str = "not_applicable"

    @property
    def passed(self) -> bool:
        return not any(i.severity == "error" for i in self.issues)

    @property
    def errors(self) -> list[ValidationIssue]:
        return [i for i in self.issues if i.severity == "error"]

    @property
    def warnings(self) -> list[ValidationIssue]:
        return [i for i in self.issues if i.severity == "warning"]

    def error_message(self) -> str:
        return "；".join(f"[{i.layer}/{i.code}] {i.message}" for i in self.errors)

    def to_dict(self) -> dict[str, Any]:
        return {
            "passed": self.passed,
            "metric": self.metric,
            "metric_binding": self.metric_binding,
            "metric_bindings": self.metric_bindings,
            "field_binding_status": self.field_binding_status,
            "formula_status": self.formula_status,
            "semantic_status": self.semantic_status,
            "tables": self.tables,
            "issues": [i.to_dict() for i in self.issues],
            "error_count": len(self.errors),
            "warning_count": len(self.warnings),
        }


def mask_sql(sql: str) -> str:
    """把字符串字面量与注释替换为空格，保留标识符（双引号/反引号/方括号）。

    这样 `WHERE note = 'delete'` 不会被当成 DELETE 语句，且位置不变，
    后续正则诊断给出的上下文仍然可读。
    """
    out = list(sql)
    i, n = 0, len(sql)
    while i < n:
        ch = sql[i]
        if ch == "'":
            j = i + 1
            while j < n:
                if sql[j] == "'":
                    if j + 1 < n and sql[j + 1] == "'":  # '' 转义
                        j += 2
                        continue
                    break
                j += 1
            for k in range(i, min(j + 1, n)):
                out[k] = " "
            i = j + 1
        elif ch == "-" and i + 1 < n and sql[i + 1] == "-":
            j = sql.find("\n", i)
            j = n if j == -1 else j
            for k in range(i, j):
                out[k] = " "
            i = j
        elif ch == "/" and i + 1 < n and sql[i + 1] == "*":
            j = sql.find("*/", i + 2)
            end = n if j == -1 else min(j + 2, n)
            for k in range(i, end):
                out[k] = " "
            i = end
        else:
            i += 1
    return "".join(out)


def _unquote(name: str) -> str:
    name = name.strip()
    if len(name) >= 2 and name[0] == "[" and name[-1] == "]":
        return name[1:-1]
    if len(name) >= 2 and name[0] == name[-1] and name[0] in "\"`":
        return name[1:-1]
    return name


def extract_tables(sql: str, masked: str | None = None) -> list[str]:
    """从 SQL 中提取 FROM / JOIN 引用的表名（正则兜底，去掉别名与 schema 前缀）。"""
    masked = mask_sql(sql) if masked is None else masked
    names: list[str] = []
    for match in _TABLE_REF.finditer(masked):
        raw = match.group(2) or match.group(1)  # schema.table 取 table
        name = _unquote(raw)
        if name and name not in names:
            names.append(name)
    return names


def _count_placeholders(masked_sql: str) -> int:
    """统计 SQLite 所有合法参数占位符：? / ?NNN / :name / @name / $name。

    不能用简单 count("?")——它会把 :name 中的 ? 或字符串内的 ? 误算，
    也会漏掉命名占位符。EXPLAIN 需要正确的槽位数才能执行。
    """
    # 掩码后字符串字面量已被替换为空格，所以 ? 只出现在 SQL 结构中。
    # 按出现顺序统计，不重复计数命名占位符（SQLite 中同名 :name 只占一个槽位）。
    pattern = re.compile(r"\?(\d+)?|[:@$][A-Za-z_][\w$]*")
    names: set[str] = set()
    count = 0
    for m in pattern.finditer(masked_sql):
        token = m.group(0)
        if token.startswith("?"):
            # ?NNN 和 ? 都各占一个槽位（即使 ?NNN 重复也不合并）
            count += 1
        else:
            # :name / @name / $name：同名只占一个槽位
            if token not in names:
                names.add(token)
                count += 1
    return count


def analyze_sql_references(
    sql: str, conn: sqlite3.Connection | None = None
) -> dict[str, Any] | None:
    """用 SQLite 编译计划收集真实读取的表 / 列 / 函数。

    通过临时 authorizer + `EXPLAIN` 让 SQLite 自己告诉我们它要读什么：
    CTE、视图、JOIN、子查询、逗号连接、各种引号标识符都由 SQLite 处理，
    不依赖正则猜测。SQL 非法或表不存在时返回 None，调用方标记为 unknown。
    """
    # 始终使用独立连接做 EXPLAIN，避免修改调用方连接上已安装的 authorizer。
    # analyze_sql_references 是纯只读分析，不能有清除外部安全状态的副作用。
    # conn 参数保留仅为接口兼容；真正的分析连接独立创建并关闭。
    try:
        target = get_connection()
        owned = True
    except Exception:  # noqa: BLE001 - 数据库不可用时无法分析
        return None

    refs: dict[str, Any] = {"tables": set(), "columns": set(), "functions": set()}

    def authorizer(
        action: int, arg1: str | None, arg2: str | None, dbname: str | None, source: str | None
    ) -> int:
        if action == sqlite3.SQLITE_READ:
            if arg1:
                refs["tables"].add(str(arg1))
            if arg2:
                refs["columns"].add(str(arg2))
        elif action == sqlite3.SQLITE_FUNCTION and arg2:
            refs["functions"].add(str(arg2))
        return sqlite3.SQLITE_OK

    # SQLite 支持多种参数占位符：? / ?NNN / :name / @name / $name。
    # EXPLAIN 只需要编译 SQL，不需要真实参数值；把占位符替换为 NULL 可以
    # 避免「命名参数 + 位置参数混合绑定」的问题，也不会改变访问计划结构。
    analysis_sql = re.sub(
        r"\?\d*|[:@$][A-Za-z_][\w$]*", "NULL", sql
    )
    try:
        target.set_authorizer(authorizer)
        target.execute("EXPLAIN " + analysis_sql)
        return {
            "tables": sorted(refs["tables"]),
            "columns": sorted(refs["columns"]),
            "functions": sorted(refs["functions"]),
        }
    except sqlite3.Error:
        return None
    finally:
        target.set_authorizer(None)
        if owned:
            target.close()


def _available_tables(conn: sqlite3.Connection | None) -> set[str] | None:
    """返回数据库里真实存在的表/视图。

    返回 None 表示无法读取表清单。validate_sql 在 strict_business=False（执行器底座）
    路径中使用此结果做表授权检查；当返回 None 时，执行器 sql_executor.run_query
    会按 fail-closed 策略拒绝执行，不会默认放行。
    """
    owned = False
    if conn is None:
        try:
            conn = get_connection()
            owned = True
        except Exception:  # noqa: BLE001 - 数据库不可用时无法检查
            return None
    try:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type IN ('table', 'view')"
        ).fetchall()
        return {r[0] for r in rows}
    except sqlite3.Error:
        return None
    finally:
        if owned:
            conn.close()


def _contains_token(text: str, token: str) -> bool:
    token = token.lower()
    if re.fullmatch(r"[a-z_][\w$]*", token):
        return re.search(rf"(?<![a-z0-9_]){re.escape(token)}(?![a-z0-9_])", text) is not None
    return token in text


def validate_sql(
    sql: str,
    *,
    question: str | None = None,
    metric_key: str | None = None,
    conn: sqlite3.Connection | None = None,
    strict_business: bool = True,
) -> SQLValidationReport:
    """执行三层校验。strict_business=False 时只做语法 / 范围两层（执行器底座用）。"""
    sql = (sql or "").strip()
    report = SQLValidationReport(sql=sql)
    masked = mask_sql(sql)
    normalized = re.sub(r"\s+", " ", masked.lower())

    if not sql:
        report.issues.append(ValidationIssue("syntax", "empty_sql", "SQL 为空"))
        return report

    if not _READ_START.search(masked):
        report.issues.append(
            ValidationIssue("syntax", "not_select", "只允许 SELECT / WITH 查询")
        )
        return report  # 结构不合法时不再做后续分析

    if _DANGEROUS.search(masked):
        hit = _DANGEROUS.search(masked)
        report.issues.append(
            ValidationIssue(
                "syntax",
                "write_operation",
                f"检测到写操作或 DDL 关键字 {hit.group(0).upper()}，只允许只读查询",
            )
        )

    # 多语句：去掉末尾分号后仍出现分号，说明一次提交了多条语句
    body = normalized.strip()
    body = body[:-1].rstrip() if body.endswith(";") else body
    if ";" in body:
        report.issues.append(
            ValidationIssue("syntax", "multiple_statements", "一次只允许执行一条 SELECT 语句")
        )

    # ---- 表引用：优先 SQLite 编译结果，失败再用正则兜底 ----
    references = analyze_sql_references(sql, conn=conn)
    regex_tables = extract_tables(sql, masked)
    if references is not None:
        ref_tables = list(references["tables"])
        # 视图展开会同时暴露视图名与底层表；两者都应授权。
        tables = list(dict.fromkeys(ref_tables + regex_tables))
    else:
        tables = regex_tables
    report.tables = tables

    cte_names = {m.group(1).lower() for m in _CTE_NAME.finditer(masked)}
    allowed = _available_tables(conn)
    if allowed is None:
        # fail-closed（3.3）：无法确认表清单时不能默认放行。
        report.issues.append(
            ValidationIssue(
                "syntax",
                "table_check_unavailable",
                "无法读取数据库表清单，按 fail-closed 策略拒绝执行",
            )
        )
    if allowed is not None:
        allowed_lower = {a.lower() for a in allowed}
        unknown = [
            t
            for t in tables
            if t.lower() not in allowed_lower
            and t.lower() not in cte_names
            and t.lower() not in _INTERNAL_TABLES
        ]
        if unknown:
            report.issues.append(
                ValidationIssue(
                    "syntax",
                    "unauthorized_table",
                    f"表不在可查询清单内：{', '.join(unknown)}",
                )
            )
        internal = [t for t in tables if t.lower() in _INTERNAL_TABLES]
        if internal:
            report.issues.append(
                ValidationIssue(
                    "syntax", "internal_table", f"内部表不允许直接查询：{', '.join(internal)}"
                )
            )

    # ---- 第二层：查询范围 ----
    if _SELECT_STAR.search(masked):
        report.issues.append(
            ValidationIssue(
                "scope",
                "select_star",
                "使用了 SELECT *，建议只取需要的列，减少传输与误读",
                severity="warning",
            )
        )
    slow_hits = [t for t in tables if t.lower() in SLOW_TABLES]
    has_limit = bool(_LIMIT.search(masked))
    has_time_filter = bool(_TIME_FILTER.search(masked)) and bool(
        re.search(r"\bWHERE\b", masked, re.IGNORECASE)
    )
    if slow_hits and not has_limit and not has_time_filter:
        report.issues.append(
            ValidationIssue(
                "scope",
                "missing_time_filter",
                f"查询大表 {', '.join(slow_hits)} 时缺少时间过滤或 LIMIT，可能扫描全表",
                severity="warning",
            )
        )
    if not _AGGREGATE.search(masked) and not has_limit:
        report.issues.append(
            ValidationIssue(
                "scope",
                "missing_limit",
                "明细查询未使用聚合或 LIMIT，结果可能被行数上限截断",
                severity="warning",
            )
        )

    # ---- 第三层：业务语义（真实读取字段，而非别名字符串）----
    if strict_business:
        if metric_key:
            candidates = [metric_key]
        elif question:
            # 一个问题可能同时问多个指标（GMV、点击率、客单价）：
            # 逐个校验，避免只检查第一个指标而漏掉其余口径错误。
            from backend.analysis.metrics_catalog import matched_metrics

            candidates = [m["key"] for m in matched_metrics(question, limit=4)]
        else:
            candidates = []
        report.metric = candidates[0] if candidates else None
        primary_status: str | None = None
        for index, metric in enumerate(candidates):
            binding = evaluate_metric_binding(
                metric,
                tables=(references or {}).get("tables") if references else None,
                columns=(references or {}).get("columns") if references else None,
                reference_available=references is not None,
                normalized_sql=normalized,
                raw_sql=sql,
            )
            payload = binding.to_dict()
            report.metric_bindings.append(payload)
            if index == 0:
                report.metric_binding = payload
                report.field_binding_status = binding.field_binding_status
                report.formula_status = binding.formula_status
                primary_status = binding.status
            if binding.status == "mismatch":
                report.issues.append(
                    ValidationIssue(
                        "semantics",
                        "metric_mismatch",
                        binding.reason,
                    )
                )
            elif binding.status == "unknown" and index == 0:
                report.issues.append(
                    ValidationIssue(
                        "semantics",
                        "metric_unverified",
                        binding.reason,
                        severity="warning",
                    )
                )
        if any(b.get("status") == "mismatch" for b in report.metric_bindings):
            report.semantic_status = "mismatch"
        else:
            report.semantic_status = primary_status or "not_applicable"

    return report


def assert_safe(
    sql: str,
    *,
    conn: sqlite3.Connection | None = None,
    question: str | None = None,
    metric_key: str | None = None,
) -> SQLValidationReport:
    """校验并抛出不安全异常；供执行器 / Agent 在真正执行前调用。"""
    from backend.tools.sql_executor import UnsafeQueryError

    report = validate_sql(
        sql, conn=conn, question=question, metric_key=metric_key, strict_business=False
    )
    if not report.passed:
        raise UnsafeQueryError(report.error_message())
    return report
