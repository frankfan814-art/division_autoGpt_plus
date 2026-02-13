"""人物模型。"""

from enum import Enum
from sqlalchemy import ForeignKey, Integer, String, JSON
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, TimestampMixin, SoftDeleteMixin


class CharacterType(str, Enum):
    """人物类型枚举。"""

    PROTAGONIST = "protagonist"  # 主角
    ANTAGONIST = "antagonist"  # 反派
    SUPPORTING = "supporting"  # 配角
    MINOR = "minor"  # 次要角色
    HERO = "hero"  # 英雄
    VILLAIN = "villain"  # 恶棍
    MENTOR = "mentor"  # 导师
    ALLY = "ally"  # 盟友
    NEUTRAL = "neutral"  # 中立


class Character(Base, TimestampMixin, SoftDeleteMixin):
    """小说人物实体 - M10 人物管理引擎的核心数据模型。"""

    __tablename__ = "characters"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id"), nullable=False, index=True
    )

    # 基本信息
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(String(500))

    # 角色定位
    role: Mapped[str] = mapped_column(
        String(30), nullable=False, default="supporting"
    )  # protagonist/antagonist/supporting

    # 人物设定（M10 输出）
    personality: Mapped[dict | None] = mapped_column(JSON)  # 性格特征
    background: Mapped[str | None] = mapped_column(String(1000))  # 背景故事
    appearance: Mapped[str | None] = mapped_column(String(500))  # 外貌描述

    # 修炼体系相关（玄幻小说特有）
    cultivation_level: Mapped[str | None] = mapped_column(String(50))  # 修炼等级
    cultivation_path: Mapped[str | None] = mapped_column(String(100))  # 修炼道路

    # 关系网络（JSON 存储关系图）
    relationships: Mapped[dict | None] = mapped_column(JSON)

    # 首次登场
    first_appearance_chapter: Mapped[int | None] = mapped_column(Integer)

    # 引用关联（M10 引擎输出的 trace_id）
    created_from_trace: Mapped[str | None] = mapped_column(String(64))

    # 人物属性扩展字段
    attributes: Mapped[dict | None] = mapped_column(JSON)
