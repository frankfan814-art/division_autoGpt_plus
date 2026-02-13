"""卷册模型。"""

from sqlalchemy import ForeignKey, Integer, String, JSON
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, TimestampMixin, SoftDeleteMixin


class Volume(Base, TimestampMixin, SoftDeleteMixin):
    """卷册实体 - 用于组织章节，对应 M09 卷纲规划引擎的输出。"""

    __tablename__ = "volumes"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id"), nullable=False, index=True
    )

    # 基本信息
    volume_number: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(String(1000))

    # 章节范围
    start_chapter: Mapped[int] = mapped_column(Integer, nullable=False)
    end_chapter: Mapped[int] = mapped_column(Integer, nullable=False)

    # 卷册元数据（M09 引擎输出）
    plot_summary: Mapped[str | None] = mapped_column(String(2000))  # 情节概要
    main_conflict: Mapped[str | None] = mapped_column(String(500))  # 主要冲突
    resolution: Mapped[str | None] = mapped_column(String(500))  # 结局概要

    # 关键人物（本卷主要出场角色）
    key_characters: Mapped[list[str] | None] = mapped_column(JSON)

    # 关键地点
    key_locations: Mapped[list[str] | None] = mapped_column(JSON)

    # 重要事件/伏笔
    key_events: Mapped[list[str] | None] = mapped_column(JSON)
    foreshadowing: Mapped[list[str] | None] = mapped_column(JSON)

    # 预估字数
    estimated_words: Mapped[int | None] = mapped_column(Integer)

    # 实际统计
    actual_chapters: Mapped[int | None] = mapped_column(Integer)  # 实际章节数
    actual_words: Mapped[int | None] = mapped_column(Integer)  # 实际字数

    # 引用关联（M09 引擎输出的 trace_id）
    created_from_trace: Mapped[str | None] = mapped_column(String(64))

    # 扩展属性
    attributes: Mapped[dict | None] = mapped_column(JSON)
