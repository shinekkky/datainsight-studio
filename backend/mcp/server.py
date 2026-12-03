from __future__ import annotations

"""MCP server：把本地生活平台的 SQL 查询能力暴露成 MCP 工具。

JD 加分项里提到 MCP/Skill。这个 server 用 MCP 协议（默认 stdio 传输）暴露两个工具：
- run_sql：执行只读 SELECT
- get_schema：返回表结构

任何 MCP 客户端（Claude Desktop / Claude Code / 自己写的客户端）都可以连接它，
让 LLM 通过标准 MCP 协议调用这些工具，而不是各自硬编码 tool schema。

运行：
    python -m backend.mcp.server
然后在 MCP 客户端配置里把这条命令注册为 stdio server。
"""

from mcp.server.mcpserver import MCPServer

from backend.tools.sql_executor import UnsafeQueryError, execute_query, get_schema as fetch_schema
from backend.validators.sql_validator import validate_sql

server = MCPServer("datainsight-studio-sql")


@server.tool()
def run_sql(sql: str, question: str | None = None) -> str:
    """在本地生活平台 SQLite 上执行只读 SELECT，返回结果行（JSON 字符串）。

    - 始终执行语法/安全/范围校验（由 execute_query 的执行器底座完成）；
    - 如果提供 question，额外做指标语义校验，避免查询结果与业务口径不符；
    - 校验不通过时抛错，不执行 SQL。
    """
    report = validate_sql(sql, question=question, strict_business=bool(question))
    if not report.passed:
        raise UnsafeQueryError(report.error_message())
    rows = execute_query(sql)
    import json

    return json.dumps(rows, ensure_ascii=False)


@server.tool()
def get_schema() -> str:
    """返回 daily_metrics 表的列信息。"""
    cols = fetch_schema()
    return "\n".join(f"{c['name']} {c['type']}" for c in cols)


def main() -> None:
    server.run(transport="stdio")


if __name__ == "__main__":
    main()
