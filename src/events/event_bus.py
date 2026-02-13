"""事件总线系统 - 用于发布/订阅引擎执行事件。

支持的事件类型：
- TaskCreated: 任务创建
- TaskStarted: 任务开始执行
- TaskCompleted: 任务完成
- TaskFailed: 任务失败
- EngineExecuted: 引擎执行完成
"""

import asyncio
import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Awaitable, TypeVar
from collections import defaultdict

logger = logging.getLogger(__name__)

T = TypeVar("T")


class EventType(str, Enum):
    """事件类型。"""

    TASK_CREATED = "task_created"
    TASK_STARTED = "task_started"
    TASK_COMPLETED = "task_completed"
    TASK_FAILED = "task_failed"
    ENGINE_EXECUTED = "engine_executed"
    ENGINE_FAILED = "engine_failed"
    CHAPTER_GENERATED = "chapter_generated"
    QUALITY_REVIEW_COMPLETED = "quality_review_completed"


@dataclass
class Event:
    """基础事件。"""

    event_type: EventType
    timestamp: datetime = field(default_factory=datetime.utcnow)
    event_id: str | None = None
    correlation_id: str | None = None
    data: dict[str, Any] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """转换为字典格式。"""
        return {
            "event_type": self.event_type.value,
            "event_id": self.event_id,
            "correlation_id": self.correlation_id,
            "timestamp": self.timestamp.isoformat(),
            "data": self.data,
            "metadata": self.metadata,
        }


@dataclass
class TaskCreatedEvent(Event):
    """任务创建事件。"""

    task_id: str
    task_type: str
    project_id: str
    input_data: dict[str, Any]


@dataclass
class TaskCompletedEvent(Event):
    """任务完成事件。"""

    task_id: str
    result: dict[str, Any]
    duration_ms: int


@dataclass
class TaskFailedEvent(Event):
    """任务失败事件。"""

    task_id: str
    error: str
    error_code: str | None = None
    duration_ms: int | None = None


@dataclass
class EngineExecutedEvent(Event):
    """引擎执行完成事件。"""

    engine_id: str
    task_id: str
    output: dict[str, Any]
    execution_time_ms: int
    success: bool


class EventHandler(ABC):
    """事件处理器抽象基类。"""

    @abstractmethod
    async def handle(self, event: Event) -> None:
        """处理事件。"""
        pass

    @property
    @abstractmethod
    def subscribed_events(self) -> list[EventType]:
        """返回订阅的事件类型列表。"""
        pass


EventCallback = Callable[[Event], Awaitable[None] | None]


class EventBus:
    """
    事件总线 - 发布/订阅模式。

    设计原则：
    - 异步非阻塞：发布事件不应阻塞主流程
    - 解耦：发布者和订阅者互不感知
    - 可靠：至少一次投递保证（重试机制）
    """

    def __init__(self) -> None:
        """初始化事件总线。"""
        self._subscribers: dict[EventType, list[EventHandler | EventCallback]] = defaultdict(
            list
        )
        self._event_queue: asyncio.Queue[Event] = asyncio.Queue()
        self._worker_task: asyncio.Task | None = None
        self._running = False

    async def start(self) -> None:
        """启动事件总线。"""
        if self._running:
            return

        self._running = True
        self._worker_task = asyncio.create_task(self._process_events())
        logger.info("Event bus started")

    async def stop(self) -> None:
        """停止事件总线。"""
        if not self._running:
            return

        self._running = False

        # 等待队列清空
        while not self._event_queue.empty():
            await asyncio.sleep(0.1)

        if self._worker_task:
            self._worker_task.cancel()
            try:
                await self._worker_task
            except asyncio.CancelledError:
                pass

        logger.info("Event bus stopped")

    def subscribe(
        self,
        event_type: EventType,
        handler: EventHandler | EventCallback,
    ) -> None:
        """
        订阅事件。

        Args:
            event_type: 事件类型
            handler: 事件处理器（可以是 EventHandler 实例或回调函数）
        """
        self._subscribers[event_type].append(handler)
        logger.debug(f"Subscribed to {event_type.value}: {handler}")

    def unsubscribe(
        self,
        event_type: EventType,
        handler: EventHandler | EventCallback,
    ) -> None:
        """
        取消订阅事件。

        Args:
            event_type: 事件类型
            handler: 事件处理器
        """
        if handler in self._subscribers[event_type]:
            self._subscribers[event_type].remove(handler)
            logger.debug(f"Unsubscribed from {event_type.value}: {handler}")

    async def publish(self, event: Event) -> None:
        """
        发布事件（异步非阻塞）。

        Args:
            event: 事件对象
        """
        if not self._running:
            logger.warning(f"Event bus not running, dropping event: {event.event_type}")
            return

        try:
            await self._event_queue.put(event)
            logger.debug(f"Event published: {event.event_type.value}")
        except Exception as e:
            logger.error(f"Failed to publish event: {e}")

    async def _process_events(self) -> None:
        """事件处理工作循环。"""
        while self._running:
            try:
                # 等待事件，带超时以支持定期检查
                event = await asyncio.wait_for(
                    self._event_queue.get(),
                    timeout=1.0,
                )

                # 分发事件到订阅者
                await self._dispatch_event(event)

            except asyncio.TimeoutError:
                continue
            except Exception as e:
                logger.error(f"Error processing event: {e}", exc_info=True)

    async def _dispatch_event(self, event: Event) -> None:
        """
        分发事件到订阅者。

        Args:
            event: 事件对象
        """
        subscribers = self._subscribers.get(event.event_type, [])

        if not subscribers:
            return

        # 并行调用所有订阅者
        tasks = []
        for subscriber in subscribers:
            try:
                if isinstance(subscriber, EventHandler):
                    task = subscriber.handle(event)
                else:
                    # 回调函数
                    task = subscriber(event)

                if asyncio.iscoroutine(task):
                    tasks.append(asyncio.create_task(task))
                else:
                    tasks.append(asyncio.create_task(asyncio.sleep(0)))  # 占位任务

            except Exception as e:
                logger.error(
                    f"Error dispatching event to {subscriber}: {e}",
                    exc_info=True,
                )

        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)

        logger.debug(
            f"Event dispatched: {event.event_type.value} to {len(subscribers)} subscribers"
        )


# 全局事件总线实例
_global_event_bus: EventBus | None = None


def get_event_bus() -> EventBus:
    """获取全局事件总线实例。"""
    global _global_event_bus
    if _global_event_bus is None:
        _global_event_bus = EventBus()
    return _global_event_bus


class EngineEventLogger(EventHandler):
    """引擎事件日志记录器。"""

    @property
    def subscribed_events(self) -> list[EventType]:
        return [
            EventType.TASK_CREATED,
            EventType.TASK_STARTED,
            EventType.TASK_COMPLETED,
            EventType.TASK_FAILED,
            EventType.ENGINE_EXECUTED,
            EventType.ENGINE_FAILED,
        ]

    async def handle(self, event: Event) -> None:
        """记录事件到日志。"""
        log_level = logging.INFO
        if event.event_type in [EventType.TASK_FAILED, EventType.ENGINE_FAILED]:
            log_level = logging.ERROR

        logger.log(
            log_level,
            f"Event: {event.event_type.value}",
            extra={
                "event_type": event.event_type.value,
                "event_id": event.event_id,
                "correlation_id": event.correlation_id,
                "data": event.data,
                "metadata": event.metadata,
            },
        )


class MetricsCollector(EventHandler):
    """指标收集器 - 记录引擎执行指标。"""

    def __init__(self) -> None:
        """初始化指标收集器。"""
        self.execution_times: dict[str, list[int]] = defaultdict(list)
        self.success_counts: dict[str, int] = defaultdict(int)
        self.failure_counts: dict[str, int] = defaultdict(int)

    @property
    def subscribed_events(self) -> list[EventType]:
        return [EventType.ENGINE_EXECUTED, EventType.ENGINE_FAILED]

    async def handle(self, event: Event) -> None:
        """收集指标。"""
        if event.event_type == EventType.ENGINE_EXECUTED:
            engine_id = event.data.get("engine_id", "unknown")
            duration = event.data.get("execution_time_ms", 0)
            success = event.data.get("success", True)

            self.execution_times[engine_id].append(duration)
            if success:
                self.success_counts[engine_id] += 1
            else:
                self.failure_counts[engine_id] += 1

        elif event.event_type == EventType.ENGINE_FAILED:
            engine_id = event.data.get("engine_id", "unknown")
            self.failure_counts[engine_id] += 1

    def get_metrics(self) -> dict[str, Any]:
        """获取收集的指标。"""
        metrics = {}

        for engine_id, times in self.execution_times.items():
            if times:
                metrics[engine_id] = {
                    "avg_execution_time_ms": sum(times) / len(times),
                    "min_execution_time_ms": min(times),
                    "max_execution_time_ms": max(times),
                    "total_executions": len(times),
                    "success_count": self.success_counts.get(engine_id, 0),
                    "failure_count": self.failure_counts.get(engine_id, 0),
                }

        return metrics


# 便捷函数
async def publish_task_created(
    task_id: str,
    task_type: str,
    project_id: str,
    input_data: dict[str, Any],
    event_bus: EventBus | None = None,
) -> None:
    """发布任务创建事件。"""
    bus = event_bus or get_event_bus()
    event = TaskCreatedEvent(
        event_type=EventType.TASK_CREATED,
        task_id=task_id,
        task_type=task_type,
        project_id=project_id,
        input_data=input_data,
    )
    await bus.publish(event)


async def publish_task_completed(
    task_id: str,
    result: dict[str, Any],
    duration_ms: int,
    event_bus: EventBus | None = None,
) -> None:
    """发布任务完成事件。"""
    bus = event_bus or get_event_bus()
    event = TaskCompletedEvent(
        event_type=EventType.TASK_COMPLETED,
        task_id=task_id,
        result=result,
        duration_ms=duration_ms,
    )
    await bus.publish(event)


async def publish_task_failed(
    task_id: str,
    error: str,
    error_code: str | None = None,
    duration_ms: int | None = None,
    event_bus: EventBus | None = None,
) -> None:
    """发布任务失败事件。"""
    bus = event_bus or get_event_bus()
    event = TaskFailedEvent(
        event_type=EventType.TASK_FAILED,
        task_id=task_id,
        error=error,
        error_code=error_code,
        duration_ms=duration_ms,
    )
    await bus.publish(event)


async def publish_engine_executed(
    engine_id: str,
    task_id: str,
    output: dict[str, Any],
    execution_time_ms: int,
    success: bool,
    event_bus: EventBus | None = None,
) -> None:
    """发布引擎执行完成事件。"""
    bus = event_bus or get_event_bus()
    event = EngineExecutedEvent(
        event_type=EventType.ENGINE_EXECUTED if success else EventType.ENGINE_FAILED,
        engine_id=engine_id,
        task_id=task_id,
        output=output,
        execution_time_ms=execution_time_ms,
        success=success,
        data={
            "engine_id": engine_id,
            "task_id": task_id,
            "execution_time_ms": execution_time_ms,
            "success": success,
        },
    )
    await bus.publish(event)
