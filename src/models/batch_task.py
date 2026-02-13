"""批量生成任务模型 - 跟踪批量章节生成任务的状态和结果。"""

from datetime import datetime
from typing import TYPE_CHECKING
from sqlalchemy import String, Integer, JSON, DateTime, Text, Boolean, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base, TimestampMixin, SoftDeleteMixin

if TYPE_CHECKING:
    from src.models.project import Project


class BatchGenerationTask(Base, TimestampMixin, SoftDeleteMixin):
    """
    批量生成任务模型。

    跟踪批量章节生成任务的执行状态、进度和结果。
    """

    __tablename__ = "batch_task"

    # 主键（使用 UUID 字符串）
    id: Mapped[str] = mapped_column(String(36), primary_key=True)

    # 关联项目
    project_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("projects.id"),
        index=True,
        comment="关联的项目 ID",
    )

    # 任务信息
    task_id: Mapped[str] = mapped_column(
        String(100),
        unique=True,
        index=True,
        comment="任务唯一标识符",
    )
    task_name: Mapped[str | None] = mapped_column(
        String(255),
        comment="任务名称",
    )

    # 生成范围
    start_chapter: Mapped[int] = mapped_column(
        Integer,
        comment="起始章节号",
    )
    end_chapter: Mapped[int] = mapped_column(
        Integer,
        comment="结束章节号",
    )
    total_chapters: Mapped[int] = mapped_column(
        Integer,
        comment="总章节数",
    )

    # 任务状态
    status: Mapped[str] = mapped_column(
        String(20),
        default="pending",
        index=True,
        comment="任务状态: pending, running, completed, failed, cancelled, partial",
    )
    progress: Mapped[float] = mapped_column(
        Integer,
        default=0,
        comment="进度百分比 (0-100)",
    )
    completed_chapters: Mapped[int] = mapped_column(
        Integer,
        default=0,
        comment="已完成章节数",
    )
    failed_chapters: Mapped[int] = mapped_column(
        Integer,
        default=0,
        comment="失败章节数",
    )

    # 配置参数
    config: Mapped[dict | None] = mapped_column(
        JSON,
        comment="生成配置参数",
    )
    context: Mapped[dict | None] = mapped_column(
        JSON,
        comment="生成上下文",
    )
    include_quality: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        comment="是否包含质量审核",
    )

    # 执行信息
    started_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        comment="任务开始时间",
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        comment="任务完成时间",
    )
    error_message: Mapped[str | None] = mapped_column(
        Text,
        comment="错误信息",
    )

    # 统计信息
    total_words: Mapped[int | None] = mapped_column(
        Integer,
        comment="总字数",
    )
    average_quality_score: Mapped[float | None] = mapped_column(
        Integer,
        comment="平均质量分数",
    )
    total_cost: Mapped[float | None] = mapped_column(
        Integer,
        comment="总成本（分）",
    )

    # 结果详情
    results: Mapped[dict | None] = mapped_column(
        JSON,
        comment="生成结果详情列表",
    )
    summary: Mapped[str | None] = mapped_column(
        Text,
        comment="任务摘要",
    )

    # 关联
    project: Mapped["Project"] = relationship(
        "Project",
        back_populates="batch_tasks",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return (
            f"<BatchGenerationTask("
            f"id={self.id}, "
            f"task_id={self.task_id}, "
            f"status={self.status}, "
            f"progress={self.progress}%"
            f")>"
        )

    @property
    def duration_seconds(self) -> int | None:
        """获取任务执行时长（秒）。"""
        if self.started_at and self.completed_at:
            return int((self.completed_at - self.started_at).total_seconds())
        elif self.started_at:
            return int((datetime.now(self.started_at.tzinfo) - self.started_at).total_seconds())
        return None

    @property
    def success_rate(self) -> float | None:
        """获取成功率。"""
        if self.total_chapters and self.total_chapters > 0:
            return (self.completed_chapters / self.total_chapters) * 100
        return None

    @property
    def is_running(self) -> bool:
        """是否正在运行。"""
        return self.status == "running"

    @property
    def is_completed(self) -> bool:
        """是否已完成。"""
        return self.status in ("completed", "partial", "failed")

    @property
    def can_cancel(self) -> bool:
        """是否可以取消。"""
        return self.status in ("pending", "running")
