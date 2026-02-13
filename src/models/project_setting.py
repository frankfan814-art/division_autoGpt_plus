"""项目设定模型 - M01-M07 引擎输出存储。"""

from sqlalchemy import ForeignKey, Integer, String, JSON, Text, Float, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, TimestampMixin


class ProjectSetting(Base, TimestampMixin):
    """
    项目设定实体 - 存储所有 M01-M07 引擎的输出。

    每个项目每种设定类型只有一条记录（通过 project_id + setting_type 唯一）。
    """

    __tablename__ = "project_settings"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id"), nullable=False, index=True
    )

    # 设定类型（对应引擎）
    setting_type: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True
    )  # positioning/theme/world/cultivation/artifact/faction

    # 设定名称
    name: Mapped[str] = mapped_column(String(200))

    # 设定内容（JSON 格式存储引擎输出）
    content: Mapped[dict] = mapped_column(JSON, nullable=False)

    # 引擎执行的 trace_id（可追溯）
    trace_id: Mapped[str | None] = mapped_column(String(64))

    # 版本号（每次更新递增）
    version: Mapped[int] = mapped_column(Integer, default=1)

    # 是否已确认（用户确认后才能被后续引擎使用）
    is_confirmed: Mapped[bool] = mapped_column(Integer, default=False)

    # 备注
    notes: Mapped[str | None] = mapped_column(Text)

    __table_args__ = (
        # 确保每个项目的每种设定类型唯一
        UniqueConstraint("project_id", "setting_type", name="uq_project_setting"),
    )


class TargetAudience(Base, TimestampMixin):
    """受众画像模型 - M01 输出。"""

    __tablename__ = "target_audiences"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id"), nullable=False, index=True
    )

    # 基本信息
    age_range: Mapped[str] = mapped_column(String(50))  # "18-30"
    gender: Mapped[str] = mapped_column(String(20))  # "男性"/"女性"/"不限"

    # 兴趣偏好（JSON）
    interests: Mapped[dict | None] = mapped_column(JSON)

    # 阅读习惯
    reading_habits: Mapped[dict | None] = mapped_column(JSON)

    # 消费能力
    spending_power: Mapped[str | None] = mapped_column(String(50))  # "高"/"中"/"低"


class RestrictionZone(Base, TimestampMixin):
    """禁区模型 - M01 输出。"""

    __tablename__ = "restriction_zones"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id"), nullable=False, index=True
    )

    # 禁区类型
    zone_type: Mapped[str] = mapped_column(String(50))  # content/plot/character

    # 禁区描述
    description: Mapped[str] = mapped_column(Text)

    # 严重程度
    severity: Mapped[str] = mapped_column(String(20))  # "critical"/"high"/"medium"/"low"

    # 违规示例（JSON）
    examples: Mapped[list[str] | None] = mapped_column(JSON)


class StyleTemplate(Base, TimestampMixin):
    """风格模板模型。"""

    __tablename__ = "style_templates"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id"), nullable=False, index=True
    )

    # 模板名称
    name: Mapped[str] = mapped_column(String(100))

    # 模板类型
    template_type: Mapped[str] = mapped_column(String(50))  # narration/dialogue/description

    # 模板内容（JSON）
    content: Mapped[dict] = mapped_column(JSON, nullable=False)

    # 使用示例
    example: Mapped[str | None] = mapped_column(Text)


class QualityConstraint(Base, TimestampMixin):
    """质量约束模型。"""

    __tablename__ = "quality_constraints"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    project_id: Mapped[str] = mapped_column(
        ForeignKey("projects.id"), nullable=False, index=True
    )

    # 约束类型
    constraint_type: Mapped[str] = mapped_column(String(50))  # word_count/pacing/dialogue

    # 最小值
    min_value: Mapped[float | None] = mapped_column(Float)

    # 最大值
    max_value: Mapped[float | None] = mapped_column(Float)

    # 目标值
    target_value: Mapped[float | None] = mapped_column(Float)

    # 权重（用于综合评分）
    weight: Mapped[float] = mapped_column(Float, default=1.0)

    # 是否启用
    is_enabled: Mapped[bool] = mapped_column(Integer, default=True)
