"""伏笔模型。"""

from sqlalchemy import String, Integer, JSON, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base, TimestampMixin


class Foreshadowing(Base, TimestampMixin):
    __tablename__ = "foreshadowings"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    project_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    summary: Mapped[str] = mapped_column(String(500), nullable=False)
    status: Mapped[str] = mapped_column(String(20), nullable=False)
    related_chapters: Mapped[list[int] | None] = mapped_column(JSON)
    resolution_chapter: Mapped[int | None] = mapped_column(Integer)
    meta_data: Mapped[dict | None] = mapped_column(JSON)  # 元数据，用于存储状态历史等信息


class Faction(Base, TimestampMixin):
    """势力模型。"""

    __tablename__ = "factions"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    project_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    type: Mapped[str | None] = mapped_column(String(50))  # 势力类型：宗门、家族、国家等
    alignment: Mapped[str | None] = mapped_column(String(50))  # 阵营：正派、邪派、中立
    power_level: Mapped[str | None] = mapped_column(String(50))  # 实力等级
    territory: Mapped[dict | None] = mapped_column(JSON)  # 领地信息
    members: Mapped[list[dict] | None] = mapped_column(JSON)  # 成员列表
    resources: Mapped[dict | None] = mapped_column(JSON)  # 资源信息
    relationships: Mapped[dict | None] = mapped_column(JSON)  # 势力关系
