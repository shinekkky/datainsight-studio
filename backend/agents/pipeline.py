from __future__ import annotations

import secrets
import time
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Iterator

"""Agent 执行状态机（模块一 · 可解释执行的骨架，模块二负责持久化）。

把一次分析拆成命名节点，每个节点记录：状态、耗时、输入/输出摘要、失败原因、
重试次数。它不是「展示模型隐藏思维链」，而是可审计的执行事实：

    intent → schema_retrieval → plan → sql_generation → sql_validation
          → sql_execution → result_validation → conclusion → evidence_validation

设计取舍：
- 记录摘要，不记录原始用户数据 / 完整结果集。摘要长度统一裁剪，避免 Trace
  变成第二个数据仓库，也避免把敏感字段写进日志。
- 节点失败不吞异常：stage() 记录后继续向上抛，由调用方决定重试或终止。
- trace_id 在问题进入 Agent 时生成，模块二会把它作为主键落库，并和
  analysis_tasks.task_id 关联。
"""

NODE_NAMES: tuple[str, ...] = (
    "request_received",
    "intent",
    "schema_retrieval",
    "metric_retrieval",
    "plan",
    "llm_call",
    "tool_call",
    "sql_generation",
    "sql_validation",
    "sql_execution",
    "error_repair",
    "result_validation",
    "evidence_binding",
    "evidence_validation",
    "claim_validation",
    "response_generation",
    "conclusion",
    "persistence",
    # 规则化报告/分析使用的阶段
    "analysis_execution",
)

_MAX_SUMMARY = 180


def new_trace_id() -> str:
    now = datetime.now()
    return f"trace_{now:%Y%m%d_%H%M%S}_{secrets.token_hex(2).upper()}"


def summarize(value: Any, limit: int = _MAX_SUMMARY) -> str:
    """把任意输入压成一行可读摘要；绝不写入完整结果集。"""
    if value is None:
        return ""
    text = str(value).replace("\n", " ").strip()
    return text if len(text) <= limit else text[: limit - 1] + "…"


@dataclass
class StageRecord:
    node_name: str
    status: str = "success"  # success | failed | skipped
    input_summary: str = ""
    output_summary: str = ""
    duration_ms: float = 0.0
    error_message: str | None = None
    retry_count: int = 0
    token_usage: int | None = None
    started_at: str = ""
    finished_at: str = ""
    step_index: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "step_index": self.step_index,
            "node_name": self.node_name,
            "status": self.status,
            "input_summary": self.input_summary,
            "output_summary": self.output_summary,
            "duration_ms": round(self.duration_ms, 2),
            "error_message": self.error_message,
            "retry_count": self.retry_count,
            "token_usage": self.token_usage,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
        }


class StageHandle:
    """在 with 块内让调用方补充输出摘要 / 显式状态。"""

    def __init__(self, record: StageRecord) -> None:
        self.record = record

    def output(self, summary: Any) -> None:
        self.record.output_summary = summarize(summary)

    def tokens(self, count: int | None) -> None:
        """记录该节点的 token 消耗（模型调用节点使用）。"""
        self.record.token_usage = int(count) if count is not None else None

    def skip(self, reason: str = "") -> None:
        self.record.status = "skipped"
        if reason:
            self.record.output_summary = summarize(reason)


class PipelineTrace:
    """一次 Agent 运行的状态机记录（内存态）。"""

    def __init__(self, question: str, trace_id: str | None = None) -> None:
        self.trace_id = trace_id or new_trace_id()
        self.question = question
        self.status = "running"
        self.started_at = datetime.now().isoformat(timespec="milliseconds")
        self.finished_at: str | None = None
        self.stages: list[StageRecord] = []

    @contextmanager
    def stage(
        self,
        node_name: str,
        *,
        input_summary: Any = "",
        retry_count: int = 0,
    ) -> Iterator[StageHandle]:
        record = StageRecord(
            node_name=node_name,
            input_summary=summarize(input_summary),
            retry_count=retry_count,
            started_at=datetime.now().isoformat(timespec="milliseconds"),
            step_index=len(self.stages),
        )
        handle = StageHandle(record)
        started = time.perf_counter()
        failed = False
        try:
            yield handle
        except Exception as exc:  # noqa: BLE001 - 记录后原样抛出，不改变控制流
            failed = True
            record.status = "failed"
            record.error_message = summarize(exc, 400)
            raise
        finally:
            if not failed:
                record.status = handle.record.status
            record.duration_ms = (time.perf_counter() - started) * 1000
            record.finished_at = datetime.now().isoformat(timespec="milliseconds")
            self.stages.append(record)

    def record_node(
        self,
        node_name: str,
        *,
        status: str = "success",
        input_summary: Any = "",
        output_summary: Any = "",
        error_message: str | None = None,
        retry_count: int = 0,
        duration_ms: float = 0.0,
        token_usage: int | None = None,
    ) -> StageRecord:
        """记录一个已经发生的事件（例如 LLM 的一次工具调用）。"""
        record = StageRecord(
            node_name=node_name,
            status=status,
            input_summary=summarize(input_summary),
            output_summary=summarize(output_summary),
            error_message=summarize(error_message, 400) if error_message else None,
            retry_count=retry_count,
            duration_ms=duration_ms,
            token_usage=token_usage,
            started_at=datetime.now().isoformat(timespec="milliseconds"),
            finished_at=datetime.now().isoformat(timespec="milliseconds"),
            step_index=len(self.stages),
        )
        self.stages.append(record)
        return record

    def finish(self, status: str | None = None) -> "PipelineTrace":
        if status:
            self.status = status
        elif self.failed_nodes:
            self.status = "failed"
        elif self.status == "running":
            self.status = "success"
        self.finished_at = datetime.now().isoformat(timespec="milliseconds")
        return self

    @property
    def failed_nodes(self) -> list[StageRecord]:
        return [s for s in self.stages if s.status == "failed"]

    @property
    def total_duration_ms(self) -> float:
        return sum(s.duration_ms for s in self.stages)

    def to_dict(self) -> dict[str, Any]:
        return {
            "trace_id": self.trace_id,
            "question": self.question,
            "status": self.status,
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "total_duration_ms": round(self.total_duration_ms, 2),
            "node_count": len(self.stages),
            "failed_node_count": len(self.failed_nodes),
            "stages": [s.to_dict() for s in self.stages],
        }
