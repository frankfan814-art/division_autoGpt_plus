"""追踪器 - 记录引擎执行过程。"""

import contextvars
import logging
import time
import uuid
from contextlib import asynccontextmanager
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, AsyncGenerator

from src.monitoring.metrics import Timer, get_metrics_collector

logger = logging.getLogger(__name__)

# 上下文变量用于跨函数传递 trace_id
_trace_id_var = contextvars.ContextVar("trace_id", default=None)
_span_id_var = contextvars.ContextVar("span_id", default=None)


@dataclass
class Span:
    """追踪 span。"""

    trace_id: str
    span_id: str
    parent_span_id: str | None
    name: str
    start_time: float
    end_time: float | None = None
    status: str = "running"  # running, success, error
    tags: dict[str, Any] = field(default_factory=dict)
    logs: list[dict[str, Any]] = field(default_factory=list)

    @property
    def duration(self) -> float | None:
        """获取持续时间（秒）。"""
        if self.end_time is None:
            return None
        return self.end_time - self.start_time

    def to_dict(self) -> dict[str, Any]:
        """转换为字典。"""
        return {
            "trace_id": self.trace_id,
            "span_id": self.span_id,
            "parent_span_id": self.parent_span_id,
            "name": self.name,
            "start_time": self.start_time,
            "end_time": self.end_time,
            "duration": self.duration,
            "status": self.status,
            "tags": self.tags,
            "logs": self.logs,
        }


class Tracer:
    """
    分布式追踪器。

    功能：
    - 记录引擎执行流程
    - 收集性能指标
    - 关联父子调用
    """

    def __init__(self) -> None:
        """初始化追踪器。"""
        self._spans: dict[str, Span] = {}
        self._metrics = get_metrics_collector()

    def start_span(
        self,
        name: str,
        parent_span_id: str | None = None,
        tags: dict[str, Any] | None = None,
    ) -> Span:
        """
        开始一个 span。

        Args:
            name: Span 名称
            parent_span_id: 父 span ID
            tags: 标签

        Returns:
            创建的 Span
        """
        trace_id = _trace_id_var.get() or str(uuid.uuid4())
        span_id = str(uuid.uuid4())

        span = Span(
            trace_id=trace_id,
            span_id=span_id,
            parent_span_id=parent_span_id,
            name=name,
            start_time=time.time(),
            tags=tags or {},
        )

        self._spans[span_id] = span

        # 设置上下文变量
        _trace_id_var.set(trace_id)
        _span_id_var.set(span_id)

        return span

    def finish_span(
        self,
        span_id: str,
        status: str = "success",
        error: str | None = None,
    ) -> Span | None:
        """
        结束一个 span。

        Args:
            span_id: Span ID
            status: 状态
            error: 错误信息

        Returns:
            结束的 Span
        """
        span = self._spans.get(span_id)
        if not span:
            return None

        span.end_time = time.time()
        span.status = status

        if error:
            span.logs.append({
                "timestamp": datetime.now().isoformat(),
                "level": "error",
                "message": error,
            })

        # 记录指标
        if span.duration is not None:
            labels = {"span_name": span.name}
            self._metrics.observe(
                "span_duration_seconds",
                span.duration,
                labels,
            )

            # 按状态计数
            self._metrics.increment(
                f"span_status_total",
                labels={"status": status, "span_name": span.name},
            )

        return span

    def get_span(self, span_id: str) -> Span | None:
        """获取 span。"""
        return self._spans.get(span_id)

    def get_trace_spans(self, trace_id: str) -> list[Span]:
        """获取 trace 下的所有 span。"""
        return [
            span for span in self._spans.values()
            if span.trace_id == trace_id
        ]

    def get_current_span_id(self) -> str | None:
        """获取当前 span ID。"""
        return _span_id_var.get()


# 全局追踪器实例
_tracer: Tracer | None = None


def get_tracer() -> Tracer:
    """获取全局追踪器实例。"""
    global _tracer
    if _tracer is None:
        _tracer = Tracer()
    return _tracer


@asynccontextmanager
async def trace_engine_execution(
    engine_id: str,
    task_id: str,
    tags: dict[str, Any] | None = None,
) -> AsyncGenerator[Span, None]:
    """
    追踪引擎执行。

    用法：
        async with trace_engine_execution("engine.xxx", "task_123") as span:
            # 执行引擎
    """
    tracer = get_tracer()

    # 开始 span
    span = tracer.start_span(
        name=f"engine.{engine_id}",
        tags={"task_id": task_id, **(tags or {})},
    )

    logger.info(f"开始执行引擎: {engine_id}, trace_id={span.trace_id}")

    try:
        yield span

        # 成功结束
        tracer.finish_span(span.span_id, status="success")
        logger.info(
            f"引擎执行成功: {engine_id}, duration={span.duration:.2f}s"
        )

    except Exception as e:
        # 错误结束
        tracer.finish_span(span.span_id, status="error", error=str(e))
        logger.error(
            f"引擎执行失败: {engine_id}, error={e}, duration={span.duration:.2f}s"
        )
        raise


@asynccontextmanager
async def trace_llm_call(
    model: str,
    tokens: dict[str, int],
) -> AsyncGenerator[Span, None]:
    """
    追踪 LLM 调用。

    Args:
        model: 模型名称
        tokens: Token 数量 {"prompt": x, "completion": y}

    Yields:
        Span
    """
    tracer = get_tracer()
    parent_span_id = tracer.get_current_span_id()

    # 开始 span
    span = tracer.start_span(
        name="llm.call",
        parent_span_id=parent_span_id,
        tags={
            "model": model,
            "prompt_tokens": tokens.get("prompt", 0),
            "completion_tokens": tokens.get("completion", 0),
        },
    )

    try:
        yield span
        tracer.finish_span(span.span_id, status="success")

        # 记录 LLM 调用指标
        tracer._metrics.increment("llm_calls_total", labels={"model": model})
        tracer._metrics.increment("llm_tokens_total", tokens.get("prompt", 0), labels={"type": "prompt", "model": model})
        tracer._metrics.increment("llm_tokens_total", tokens.get("completion", 0), labels={"type": "completion", "model": model})

    except Exception as e:
        tracer.finish_span(span.span_id, status="error", error=str(e))
        tracer._metrics.increment("llm_errors_total", labels={"model": model})
        raise


class TraceContext:
    """
    Trace 上下文管理器。

    用于在代码块中自动管理 trace 的开始和结束。
    """

    def __init__(
        self,
        name: str,
        tags: dict[str, Any] | None = None,
    ) -> None:
        """初始化上下文。"""
        self.name = name
        self.tags = tags or {}
        self.span: Span | None = None

    async def __aenter__(self) -> "TraceContext":
        """进入上下文。"""
        tracer = get_tracer()
        self.span = tracer.start_span(self.name, tags=self.tags)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        """退出上下文。"""
        if self.span:
            status = "error" if exc_type else "success"
            error = str(exc_val) if exc_val else None
            get_tracer().finish_span(self.span.span_id, status=status, error=error)


# 装饰器
def traced(name: str | None = None):
    """
    装饰器 - 自动追踪函数执行。

    Args:
        name: Span 名称（默认为函数名）

    用法：
        @traced("database_query")
        async def query_data():
            ...
    """
    import functools

    def decorator(func):
        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            tracer = get_tracer()
            span_name = name or func.__name__

            span = tracer.start_span(span_name, tags={"function": func.__name__})

            try:
                result = await func(*args, **kwargs)
                tracer.finish_span(span.span_id, status="success")
                return result
            except Exception as e:
                tracer.finish_span(span.span_id, status="error", error=str(e))
                raise

        return wrapper

    return decorator
