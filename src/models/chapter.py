"""章节模型。"""

from enum import Enum
from sqlalchemy import Integer, String, JSON, Float, DateTime, Index, Boolean
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime

from src.models.base import Base, TimestampMixin


class ChapterStatus(str, Enum):
    """章节状态枚举。"""

    PENDING = "pending"  # 待生成
    IN_PROGRESS = "in_progress"  # 生成中
    COMPLETED = "completed"  # 已完成
    FAILED = "failed"  # 生成失败
    SKIPPED = "skipped"  # 已跳过
    DRAFT = "draft"  # 草稿
    REVIEWING = "reviewing"  # 审核中
    APPROVED = "approved"  # 已通过
    REJECTED = "rejected"  # 已拒绝


class Chapter(Base, TimestampMixin):
    __tablename__ = "chapters"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    project_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    chapter_number: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    title: Mapped[str | None] = mapped_column(String(200))
    content: Mapped[str | None] = mapped_column(String)
    word_count: Mapped[int | None] = mapped_column(Integer)
    skeleton: Mapped[dict | None] = mapped_column(JSON)  # M12 章节规格数据
    meta: Mapped[dict | None] = mapped_column(JSON)
    citations: Mapped[list[str] | None] = mapped_column(JSON)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    status: Mapped[str | None] = mapped_column(String(50))
    edit_history: Mapped[list[dict] | None] = mapped_column(JSON)

    # 重写相关字段（支持 M12→M13→M14→M10 重写循环）
    rewrite_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    spec_id: Mapped[str | None] = mapped_column(String(64))  # M12 章节规格 ID（规格数据存储在 skeleton 字段）
    trace_id: Mapped[str | None] = mapped_column(String(64))  # 关联最新的引擎执行追踪
    extra_metadata: Mapped[dict | None] = mapped_column(JSON)  # 扩展元数据（质量评分、生成时间等）

    # 质量相关字段
    quality_score: Mapped[float | None] = mapped_column(Float)  # 最新质量评分
    quality_passed: Mapped[bool | None] = mapped_column(Boolean, default=True)  # 是否通过质量检查
    needs_manual_review: Mapped[bool | None] = mapped_column(Boolean, default=False)  # 是否需要人工复核

    # 软删除字段
    deleted_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True, index=True)

    # 复合索引：优化按项目和章节号查询
    __table_args__ = (
        Index("ix_chapters_project_chapter_number", "project_id", "chapter_number"),
    )
