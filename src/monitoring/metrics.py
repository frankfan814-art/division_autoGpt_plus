"""指标收集器 - 收集和报告系统指标。"""

import logging
import time
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable

logger = logging.getLogger(__name__)


class MetricsType(str, Enum):
    """指标类型。"""

    COUNTER = "counter"  # 计数器（只增不减）
    GAUGE = "gauge"  # 仪表盘（可增可减）
    HISTOGRAM = "histogram"  # 直方图（分布统计）


@dataclass
class MetricValue:
    """指标值。"""

    name: str
    type: MetricsType
    value: float | int
    labels: dict[str, str] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> dict[str, Any]:
        """转换为字典。"""
        return {
            "name": self.name,
            "type": self.type.value,
            "value": self.value,
            "labels": self.labels,
            "timestamp": self.timestamp.isoformat(),
        }


class MetricsCollector:
    """
    指标收集器。

    功能：
    - 收集系统运行指标
    - 聚合统计数据
    - 支持导出 Prometheus 格式
    """

    def __init__(self) -> None:
        """初始化指标收集器。"""
        self._metrics: dict[str, list[MetricValue]] = defaultdict(list)
        self._histograms: dict[str, list[float]] = defaultdict(list)

        # 指标保留时间（24小时）
        self._retention_hours = 24

    def increment(
        self,
        name: str,
        value: float = 1.0,
        labels: dict[str, str] | None = None,
    ) -> None:
        """
        增加计数器。

        Args:
            name: 指标名称
            value: 增量值
            labels: 标签
        """
        metric = MetricValue(
            name=name,
            type=MetricsType.COUNTER,
            value=value,
            labels=labels or {},
        )
        self._add_metric(name, metric)

    def set(
        self,
        name: str,
        value: float | int,
        labels: dict[str, str] | None = None,
    ) -> None:
        """
        设置仪表盘值。

        Args:
            name: 指标名称
            value: 设置值
            labels: 标签
        """
        metric = MetricValue(
            name=name,
            type=MetricsType.GAUGE,
            value=value,
            labels=labels or {},
        )
        self._add_metric(name, metric)

    def observe(
        self,
        name: str,
        value: float,
        labels: dict[str, str] | None = None,
    ) -> None:
        """
        观察直方图值。

        Args:
            name: 指标名称
            value: 观察值
            labels: 标签
        """
        # 存储原始值用于计算分位数
        self._histograms[name].append(value)

        metric = MetricValue(
            name=name,
            type=MetricsType.HISTOGRAM,
            value=value,
            labels=labels or {},
        )
        self._add_metric(name, metric)

    def _add_metric(self, name: str, metric: MetricValue) -> None:
        """添加指标并清理过期数据。"""
        self._metrics[name].append(metric)

        # 清理过期数据
        cutoff = datetime.now() - timedelta(hours=self._retention_hours)
        self._metrics[name] = [
            m for m in self._metrics[name] if m.timestamp > cutoff
        ]

    def get_metric(
        self,
        name: str,
        labels: dict[str, str] | None = None,
    ) -> MetricValue | None:
        """
        获取最新指标值。

        Args:
            name: 指标名称
            labels: 标签过滤

        Returns:
            最新指标值
        """
        metrics = self._metrics.get(name, [])
        if not metrics:
            return None

        # 过滤标签
        if labels:
            for key, value in labels.items():
                metrics = [m for m in metrics if m.labels.get(key) == value]

        return metrics[-1] if metrics else None

    def get_histogram_stats(
        self,
        name: str,
    ) -> dict[str, float] | None:
        """
        获取直方图统计。

        Args:
            name: 指标名称

        Returns:
            统计信息（count, sum, avg, p50, p95, p99）
        """
        values = self._histograms.get(name)
        if not values:
            return None

        import statistics

        sorted_values = sorted(values)
        count = len(sorted_values)
        total = sum(sorted_values)

        return {
            "count": count,
            "sum": total,
            "avg": total / count if count > 0 else 0,
            "min": sorted_values[0] if count > 0 else 0,
            "max": sorted_values[-1] if count > 0 else 0,
            "p50": sorted_values[int(count * 0.5)] if count > 0 else 0,
            "p95": sorted_values[int(count * 0.95)] if count > 0 else 0,
            "p99": sorted_values[int(count * 0.99)] if count > 0 else 0,
        }

    def get_all_metrics(self) -> list[dict[str, Any]]:
        """获取所有指标的最新值。"""
        result = []
        for name, metrics in self._metrics.items():
            if metrics:
                latest = metrics[-1]
                result.append(latest.to_dict())
        return result

    def export_prometheus(self) -> str:
        """
        导出 Prometheus 格式的指标。

        Returns:
            Prometheus 文本格式
        """
        lines = []

        for name, metrics in self._metrics.items():
            if not metrics:
                continue

            latest = metrics[-1]

            # HELP 和 TYPE
            lines.append(f"# HELP {name} {name}")
            lines.append(f"# TYPE {name} {latest.type.value}")

            # VALUE
            label_str = ""
            if latest.labels:
                label_pairs = [f'{k}="{v}"' for k, v in latest.labels.items()]
                label_str = "{" + ",".join(label_pairs) + "}"

            lines.append(f"{name}{label_str} {latest.value}")

            # 直方图统计
            if latest.type == MetricsType.HISTOGRAM:
                stats = self.get_histogram_stats(name)
                if stats:
                    lines.append(f"{name}_count{label_str} {stats['count']}")
                    lines.append(f"{name}_sum{label_str} {stats['sum']}")
                    lines.append(f"{name}_avg{label_str} {stats['avg']}")
                    lines.append(f"{name}_p95{label_str} {stats['p95']}")

        return "\n".join(lines)

    def reset(self) -> None:
        """重置所有指标。"""
        self._metrics.clear()
        self._histograms.clear()


# 全局指标收集器实例
_metrics_collector: MetricsCollector | None = None


def get_metrics_collector() -> MetricsCollector:
    """获取全局指标收集器实例。"""
    global _metrics_collector
    if _metrics_collector is None:
        _metrics_collector = MetricsCollector()
    return _metrics_collector


class Timer:
    """
    上下文管理器 - 用于测量代码执行时间。

    用法：
        with Timer("operation_name"):
            # 执行操作
    """

    def __init__(
        self,
        name: str,
        labels: dict[str, str] | None = None,
        collector: MetricsCollector | None = None,
    ) -> None:
        """
        初始化计时器。

        Args:
            name: 指标名称
            labels: 标签
            collector: 指标收集器
        """
        self.name = name
        self.labels = labels or {}
        self.collector = collector or get_metrics_collector()
        self.start_time: float | None = None

    def __enter__(self) -> "Timer":
        """进入上下文。"""
        self.start_time = time.time()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """退出上下文。"""
        if self.start_time is not None:
            duration = time.time() - self.start_time
            self.collector.observe(
                f"{self.name}_duration_seconds",
                duration,
                self.labels,
            )


def timed(
    name: str | None = None,
    labels: dict[str, str] | None = None,
) -> Callable:
    """
    装饰器 - 测量函数执行时间。

    Args:
        name: 指标名称（默认为函数名）
        labels: 标签

    用法：
        @timed("database_query")
        def query_data():
            ...
    """

    def decorator(func: Callable) -> Callable:
        import functools

        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            collector = get_metrics_collector()
            metric_name = name or func.__name__

            start = time.time()
            try:
                result = func(*args, **kwargs)
                return result
            finally:
                duration = time.time() - start
                collector.observe(
                    f"{metric_name}_duration_seconds",
                    duration,
                    labels,
                )

        return wrapper

    return decorator
