"""告警管理器 - 监控指标并触发告警。"""

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Callable

logger = logging.getLogger(__name__)


class AlertLevel(str, Enum):
    """告警级别。"""

    INFO = "info"  # 信息
    WARNING = "warning"  # 警告
    ERROR = "error"  # 错误
    CRITICAL = "critical"  # 严重


class AlertType(str, Enum):
    """告警类型。"""

    ENGINE_FAILURE = "engine_failure"  # 引擎执行失败
    HIGH_LATENCY = "high_latency"  # 高延迟
    HIGH_ERROR_RATE = "high_error_rate"  # 高错误率
    COST_BUDGET = "cost_budget"  # 成本预算
    QUEUE_DEPTH = "queue_depth"  # 队列深度
    QUALITY_DROP = "quality_drop"  # 质量下降
    CONSISTENCY_ISSUE = "consistency_issue"  # 一致性问题


@dataclass
class Alert:
    """告警记录。"""

    id: str
    type: AlertType
    level: AlertLevel
    title: str
    message: str
    metadata: dict[str, Any]
    timestamp: datetime
    resolved: bool = False
    resolved_at: datetime | None = None

    def to_dict(self) -> dict[str, Any]:
        """转换为字典。"""
        return {
            "id": self.id,
            "type": self.type.value,
            "level": self.level.value,
            "title": self.title,
            "message": self.message,
            "metadata": self.metadata,
            "timestamp": self.timestamp.isoformat(),
            "resolved": self.resolved,
            "resolved_at": self.resolved_at.isoformat() if self.resolved_at else None,
        }


class AlertRule:
    """告警规则。"""

    def __init__(
        self,
        name: str,
        condition: Callable[[dict[str, Any]], bool],
        level: AlertLevel,
        type: AlertType,
        message_template: str,
        cooldown_minutes: int = 60,
    ) -> None:
        """
        初始化告警规则。

        Args:
            name: 规则名称
            condition: 触发条件函数
            level: 告警级别
            type: 告警类型
            message_template: 消息模板
            cooldown_minutes: 冷却时间（分钟）
        """
        self.name = name
        self.condition = condition
        self.level = level
        self.type = type
        self.message_template = message_template
        self.cooldown = timedelta(minutes=cooldown_minutes)
        self.last_triggered: datetime | None = None

    def should_trigger(self, metrics: dict[str, Any]) -> bool:
        """检查是否应该触发告警。"""
        # 检查冷却时间
        if self.last_triggered:
            if datetime.now() - self.last_triggered < self.cooldown:
                return False

        # 检查条件
        return self.condition(metrics)

    def trigger(self, metrics: dict[str, Any]) -> Alert:
        """触发告警。"""
        import uuid

        self.last_triggered = datetime.now()

        # 格式化消息
        message = self.message_template.format(**metrics)

        return Alert(
            id=str(uuid.uuid4()),
            type=self.type,
            level=self.level,
            title=f"{self.type.value}: {self.name}",
            message=message,
            metadata=metrics.copy(),
            timestamp=datetime.now(),
        )


class AlertManager:
    """
    告警管理器。

    功能：
    - 管理告警规则
    - 评估指标并触发告警
    - 记录告警历史
    - 支持告警通知
    """

    def __init__(self) -> None:
        """初始化告警管理器。"""
        self._rules: list[AlertRule] = []
        self._alerts: list[Alert] = []
        self._notifiers: list[Callable[[Alert], None]] = []

        # 注册默认规则
        self._register_default_rules()

    def _register_default_rules(self) -> None:
        """注册默认告警规则。"""

        # 引擎失败率告警
        self.add_rule(
            AlertRule(
                name="high_engine_error_rate",
                condition=lambda m: m.get("engine_error_rate", 0) > 0.1,  # 10%
                level=AlertLevel.WARNING,
                type=AlertType.HIGH_ERROR_RATE,
                message_template="引擎错误率过高: {engine_error_rate:.2%}",
                cooldown_minutes=30,
            )
        )

        # 引擎延迟告警
        self.add_rule(
            AlertRule(
                name="high_engine_latency",
                condition=lambda m: m.get("engine_latency_p95", 0) > 300,  # 5 分钟
                level=AlertLevel.WARNING,
                type=AlertType.HIGH_LATENCY,
                message_template="引擎延迟过高: P95 = {engine_latency_p95:.1f}秒",
                cooldown_minutes=15,
            )
        )

        # 成本预算告警
        self.add_rule(
            AlertRule(
                name="daily_cost_budget",
                condition=lambda m: m.get("daily_cost_ratio", 0) > 0.9,  # 90%
                level=AlertLevel.WARNING,
                type=AlertType.COST_BUDGET,
                message_template="日成本预算使用: {daily_cost_ratio:.1%}",
                cooldown_minutes=60,
            )
        )

        # 队列深度告警
        self.add_rule(
            AlertRule(
                name="high_queue_depth",
                condition=lambda m: m.get("queue_depth", 0) > 100,
                level=AlertLevel.ERROR,
                type=AlertType.QUEUE_DEPTH,
                message_template="任务队列积压: {queue_depth} 个任务",
                cooldown_minutes=10,
            )
        )

        # 质量下降告警
        self.add_rule(
            AlertRule(
                name="quality_drop",
                condition=lambda m: m.get("avg_quality_score", 1) < 0.6,
                level=AlertLevel.WARNING,
                type=AlertType.QUALITY_DROP,
                message_template="章节质量下降: 平均分 {avg_quality_score:.2f}",
                cooldown_minutes=30,
            )
        )

    def add_rule(self, rule: AlertRule) -> None:
        """添加告警规则。"""
        self._rules.append(rule)
        logger.info(f"添加告警规则: {rule.name}")

    def add_notifier(self, notifier: Callable[[Alert], None]) -> None:
        """添加告警通知器。"""
        self._notifiers.append(notifier)

    def evaluate(self, metrics: dict[str, Any]) -> list[Alert]:
        """
        评估指标并触发告警。

        Args:
            metrics: 指标数据

        Returns:
            触发的告警列表
        """
        triggered_alerts = []

        for rule in self._rules:
            if rule.should_trigger(metrics):
                alert = rule.trigger(metrics)
                triggered_alerts.append(alert)
                self._alerts.append(alert)

                # 发送通知
                for notifier in self._notifiers:
                    try:
                        notifier(alert)
                    except Exception as e:
                        logger.error(f"告警通知失败: {e}")

                logger.warning(
                    f"告警触发: {alert.title} - {alert.message}"
                )

        return triggered_alerts

    def get_active_alerts(
        self,
        level: AlertLevel | None = None,
        type: AlertType | None = None,
    ) -> list[Alert]:
        """
        获取活跃告警。

        Args:
            level: 过滤级别
            type: 过滤类型

        Returns:
            活跃告警列表
        """
        alerts = [a for a in self._alerts if not a.resolved]

        if level:
            alerts = [a for a in alerts if a.level == level]
        if type:
            alerts = [a for a in alerts if a.type == type]

        return sorted(alerts, key=lambda a: a.timestamp, reverse=True)

    def resolve_alert(self, alert_id: str) -> bool:
        """
        解决告警。

        Args:
            alert_id: 告警 ID

        Returns:
            是否成功
        """
        for alert in self._alerts:
            if alert.id == alert_id and not alert.resolved:
                alert.resolved = True
                alert.resolved_at = datetime.now()
                logger.info(f"告警已解决: {alert.title}")
                return True
        return False

    def get_alert_stats(self) -> dict[str, Any]:
        """获取告警统计。"""
        total = len(self._alerts)
        active = len([a for a in self._alerts if not a.resolved])
        resolved = total - active

        # 按级别统计
        by_level = {}
        for level in AlertLevel:
            count = len([a for a in self._alerts if a.level == level and not a.resolved])
            by_level[level.value] = count

        # 按类型统计
        by_type = {}
        for alert_type in AlertType:
            count = len([a for a in self._alerts if a.type == alert_type and not a.resolved])
            by_type[alert_type.value] = count

        return {
            "total": total,
            "active": active,
            "resolved": resolved,
            "by_level": by_level,
            "by_type": by_type,
        }


# 全局告警管理器实例
_alert_manager: AlertManager | None = None


def get_alert_manager() -> AlertManager:
    """获取全局告警管理器实例。"""
    global _alert_manager
    if _alert_manager is None:
        _alert_manager = AlertManager()
    return _alert_manager


# 默认告警通知器
def log_notifier(alert: Alert) -> None:
    """日志通知器 - 将告警记录到日志。"""
    log_level = {
        AlertLevel.INFO: logger.info,
        AlertLevel.WARNING: logger.warning,
        AlertLevel.ERROR: logger.error,
        AlertLevel.CRITICAL: logger.critical,
    }.get(alert.level, logger.warning)

    log_level(
        f"[{alert.type.value.upper()}] {alert.title}: {alert.message}"
    )
