"""Project 模型。"""

from typing import TYPE_CHECKING
from enum import Enum
from sqlalchemy import String, Integer, JSON, Text, Float, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base import Base, TimestampMixin, SoftDeleteMixin

if TYPE_CHECKING:
    from src.models.batch_task import BatchGenerationTask


class ProjectStatus(str, Enum):
    """项目状态枚举。"""

    PLANNING = "planning"  # 规划中
    WRITING = "writing"  # 写作中
    COMPLETED = "completed"  # 已完成
    PAUSED = "paused"  # 已暂停
    DRAFT = "draft"  # 草稿
    CREATED = "created"  # 已创建
    IN_PROGRESS = "in_progress"  # 进行中
    ARCHIVED = "archived"  # 已归档


class Project(Base, TimestampMixin, SoftDeleteMixin):
    """项目实体 - 小说创作的核心对象。"""

    __tablename__ = "projects"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str | None] = mapped_column(String(500))
    genre: Mapped[str] = mapped_column(String(50), nullable=False)  # 东方玄幻/西方奇幻/都市等
    sub_genre: Mapped[str | None] = mapped_column(String(50))  # 子类型

    # 目标规模
    target_chapters: Mapped[int] = mapped_column(Integer, nullable=False, default=2000)
    target_words_per_chapter: Mapped[int] = mapped_column(Integer, nullable=False, default=3000)
    target_total_words: Mapped[int | None] = mapped_column(Integer)  # 600万字

    # M01 配置快照
    target_audience: Mapped[dict | None] = mapped_column(JSON)
    scale_config: Mapped[dict | None] = mapped_column(JSON)
    style_config: Mapped[dict | None] = mapped_column(JSON)

    # 受众画像（M01 输出）
    audience_age_range: Mapped[str | None] = mapped_column(String(50))  # "18-30"
    audience_gender: Mapped[str | None] = mapped_column(String(20))  # "男性"/"女性"/"不限"
    audience_interests: Mapped[dict | None] = mapped_column(JSON)  # 兴趣偏好

    # 创作约束（M01 输出）
    restrictions: Mapped[dict | None] = mapped_column(JSON)  # 内容禁区、情节禁忌等
    quality_constraints: Mapped[dict | None] = mapped_column(JSON)  # 质量约束条件

    # 风格模板（M01 输出）
    narrative_style: Mapped[str | None] = mapped_column(String(100))  # 叙事风格
    dialogue_style: Mapped[str | None] = mapped_column(String(100))  # 对话风格
    description_style: Mapped[str | None] = mapped_column(String(100))  # 描写风格
    pacing_preference: Mapped[str | None] = mapped_column(String(50))  # 节奏偏好

    # 故事主题（M02 输出）
    theme_main: Mapped[str | None] = mapped_column(Text)  # 主主题
    theme_sub: Mapped[list[str] | None] = mapped_column(JSON)  # 副主题
    core_conflict: Mapped[str | None] = mapped_column(Text)  # 核心冲突
    story_tone: Mapped[str | None] = mapped_column(String(50))  # 故事基调
    thematic_elements: Mapped[list[str] | None] = mapped_column(JSON)  # 主题元素

    # 世界观设定（M03 输出）
    world_overview: Mapped[str | None] = mapped_column(Text)  # 世界概览
    world_rules: Mapped[dict | None] = mapped_column(JSON)  # 世界规则
    geography: Mapped[dict | None] = mapped_column(JSON)  # 地理设定
    power_system: Mapped[dict | None] = mapped_column(JSON)  # 力量体系

    # 修炼体系（M04 输出）
    cultivation_levels: Mapped[list[dict] | None] = mapped_column(JSON)  # 修炼等级
    cultivation_methods: Mapped[dict | None] = mapped_column(JSON)  # 修炼功法
    cultivation_resources: Mapped[dict | None] = mapped_column(JSON)  # 修炼资源

    # 金手指设定（M05 输出）
    golden_finger_type: Mapped[str | None] = mapped_column(String(100))  # 金手指类型
    golden_finger_description: Mapped[str | None] = mapped_column(Text)  # 金手指描述
    golden_finger_origin: Mapped[str | None] = mapped_column(Text)  # 金手指来源
    golden_finger_abilities: Mapped[list[dict] | None] = mapped_column(JSON)  # 能力列表
    golden_finger_growth_system: Mapped[dict | None] = mapped_column(JSON)  # 成长体系

    # 法宝/神器设定（M06 输出）
    artifacts: Mapped[list[dict] | None] = mapped_column(JSON)  # 法宝列表
    artifact_categories: Mapped[dict | None] = mapped_column(JSON)  # 法宝分类

    # 势力设定（M07 输出）
    factions: Mapped[list[dict] | None] = mapped_column(JSON)  # 势力列表
    power_structure: Mapped[dict | None] = mapped_column(JSON)  # 权力结构

    # 规划数据（M08-M12 输出汇总）
    timeline_summary: Mapped[dict | None] = mapped_column(JSON)  # 时间线概要
    volumes: Mapped[list[dict] | None] = mapped_column(JSON)  # 卷册规划
    character_profiles: Mapped[dict | None] = mapped_column(JSON)  # 人物档案

    # 统计信息
    actual_chapters: Mapped[int] = mapped_column(Integer, default=0)  # 已完成章节数
    actual_words: Mapped[int] = mapped_column(Integer, default=0)  # 已完成字数
    completion_percentage: Mapped[float] = mapped_column(Float, default=0.0)  # 完成百分比

    # 状态
    status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="planning"
    )  # planning/writing/completed/paused

    # 用户关联
    owner_id: Mapped[str | None] = mapped_column(
        String(64), ForeignKey("users.id"), nullable=True
    )

    # 引擎执行状态追踪
    engine_status: Mapped[dict | None] = mapped_column(JSON)  # 各引擎执行状态

    # 关联
    batch_tasks: Mapped[list["BatchGenerationTask"]] = relationship(
        "BatchGenerationTask",
        back_populates="project",
        lazy="selectin",
        cascade="all, delete-orphan",
    )
