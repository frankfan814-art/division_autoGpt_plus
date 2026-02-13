"""向量块模型 - 用于 pgvector 存储和检索。"""

from sqlalchemy import ForeignKey, Integer, String, JSON, Text, Float, Index
from sqlalchemy.orm import Mapped, mapped_column
from pgvector.sqlalchemy import Vector

from src.config import settings

from src.models.base import Base, TimestampMixin


class VectorChunk(Base, TimestampMixin):
    """
    向量块实体 - 存储 L2/L3 级别的文本块和向量。

    用于 pgvector 进行语义检索。
    """

    __tablename__ = "vector_chunks"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id"), nullable=False, index=True
    )

    # 文本内容
    content: Mapped[str] = mapped_column(Text, nullable=False)
    chunk_type: Mapped[str] = mapped_column(
        String(30), nullable=False, index=True
    )  # setting/fact/chapter/foreshadowing

    # 向量（使用 pgvector）
    embedding: Mapped[list[float]] = mapped_column(
        Vector(settings.EMBEDDING_DIMENSIONS), nullable=False
    )  # 与配置中的 embedding 维度对齐

    # 元数据
    extra_metadata: Mapped[dict | None] = mapped_column(JSON)

    # 章节关联
    chapter_number: Mapped[int | None] = mapped_column(Integer, index=True)
    source_type: Mapped[str | None] = mapped_column(String(50))  # 具体的设定类型

    # 记忆级别
    memory_level: Mapped[str] = mapped_column(String(10), nullable=False)  # l2/l3

    # 全文搜索
    __table_args__ = (
        Index("ix_vector_chunks_project_type", "project_id", "chunk_type"),
        Index("ix_vector_chunks_project_chapter", "project_id", "chapter_number"),
    )
