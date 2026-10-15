from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any

"""所有 SQL Agent 的统一返回格式。

v1 手写规则与 v2 LLM 返回的字典键完全一致（缺省字段取默认值），
API 层、前端、评测脚本只需面向这一套结构编程：

- question / mode / answer：问题、来源（v1|llm）、最终回答
- intent / sql / params：v1 的规则匹配信息（v2 下 intent/params 为空）
- rows / truncated：最后一次查询的行数据与截断标记
- steps：v2 的 agent 循环 trace（v1 为空列表）
- model / usage：v2 的模型与 token 统计
- error：失败原因（成功时为 None）
"""


@dataclass
class AgentResponse:
    question: str
    mode: str
    answer: str = ""
    intent: str | None = None
    sql: str | None = None
    params: list[Any] = field(default_factory=list)
    rows: list[dict[str, Any]] = field(default_factory=list)
    truncated: bool = False
    steps: list[dict[str, Any]] = field(default_factory=list)
    model: str | None = None
    usage: dict[str, int] | None = None
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
