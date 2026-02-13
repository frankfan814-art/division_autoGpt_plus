"""事实库模型。"""

from datetime import datetime
from sqlalchemy import String, Integer, Boolean, JSON, Float, Text, ForeignKey, DateTime
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, TimestampMixin


class Fact(Base, TimestampMixin):
    __tablename__ = "facts"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    project_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    chapter: Mapped[int] = mapped_column(Integer, nullable=False)
    fact_type: Mapped[str] = mapped_column(String(50), nullable=False)
    entities: Mapped[list[str] | None] = mapped_column(JSON)
    content: Mapped[str] = mapped_column(String(2000), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    # 扩展字段（支持 FactDecay 和 FactMerger）
    importance: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)  # 重要性权重
    superseded_by: Mapped[str | None] = mapped_column(String(64), ForeignKey("facts.id"))  # 被哪个事实取代
    superseded_at: Mapped[datetime | None] = mapped_column(DateTime)  # 被取代的时间戳
    content_hash: Mapped[str | None] = mapped_column(String(64))  # 内容哈希（用于去重和合并）
    embedding: Mapped[list[float] | None] = mapped_column(JSON)  # 向量嵌入（用于语义检索）
    confidence: Mapped[float | None] = mapped_column(Float)  # 置信度（0-1）
    source_type: Mapped[str | None] = mapped_column(String(50))  # 来源类型（user_input/llm_generated/inferred）
    decay_factor: Mapped[float | None] = mapped_column(Float)  # 衰减因子
    last_accessed_at: Mapped[datetime | None] = mapped_column(DateTime)  # 最后访问时间
    access_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)  # 访问次数
    related_facts: Mapped[list[str] | None] = mapped_column(JSON)  # 相关事实 ID 列表
