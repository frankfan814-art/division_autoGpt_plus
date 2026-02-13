"""整体大纲模型（M09a）。"""

from sqlalchemy import Integer, String, JSON
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, TimestampMixin


class OverallOutline(Base, TimestampMixin):
    __tablename__ = "overall_outlines"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    project_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

    book_arcs: Mapped[list[dict] | None] = mapped_column(JSON)
    volume_arcs: Mapped[list[dict] | None] = mapped_column(JSON)
    stage_nodes: Mapped[list[dict] | None] = mapped_column(JSON)
    foreshadowing_baseline: Mapped[list[dict] | None] = mapped_column(JSON)


class OutlineSnapshot(Base, TimestampMixin):
    __tablename__ = "outline_snapshots"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    project_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    chapter: Mapped[int] = mapped_column(Integer, nullable=False)
    summary: Mapped[str] = mapped_column(String(2000), nullable=False)
    world_state: Mapped[str | None] = mapped_column(String(2000))
    character_state: Mapped[str | None] = mapped_column(String(2000))
