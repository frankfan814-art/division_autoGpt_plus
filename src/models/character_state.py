"""角色状态模型。"""

from sqlalchemy import Integer, String, JSON, Float, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, TimestampMixin


class CharacterState(Base, TimestampMixin):
    __tablename__ = "character_states"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    project_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    character_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    realm: Mapped[str | None] = mapped_column(String(100))
    sub_realm: Mapped[str | None] = mapped_column(String(100))
    location: Mapped[str | None] = mapped_column(String(200))
    health_status: Mapped[str | None] = mapped_column(String(50))
    techniques: Mapped[list[str] | None] = mapped_column(JSON)
    inventory: Mapped[list[str] | None] = mapped_column(JSON)
    last_appeared_chapter: Mapped[int | None] = mapped_column(Integer)


class CharacterStateSnapshot(Base, TimestampMixin):
    """角色状态快照 - 用于历史查询与状态回溯。"""
    __tablename__ = "character_state_snapshots"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    project_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    character_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    character_name: Mapped[str] = mapped_column(String(100), nullable=False)
    chapter_number: Mapped[int] = mapped_column(Integer, nullable=False, index=True)

    # 状态字段
    realm: Mapped[str | None] = mapped_column(String(100))
    sub_realm: Mapped[str | None] = mapped_column(String(100))
    location: Mapped[str | None] = mapped_column(String(200))
    health_status: Mapped[str | None] = mapped_column(String(50))
    techniques: Mapped[list[str] | None] = mapped_column(JSON)
    inventory: Mapped[list[str] | None] = mapped_column(JSON)

    # 状态变化元数据
    changes: Mapped[dict | None] = mapped_column(JSON, comment="状态变化记录")
