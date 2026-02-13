"""M01-M07 基础设定引擎输出 Schema。"""

from typing import Any
from pydantic import BaseModel, Field


# ============ M01 项目定位引擎输出 ============

class TargetAudienceOutput(BaseModel):
    """目标受众画像。"""
    age_range: str = Field(..., description="年龄范围")
    gender: str = Field(..., description="性别偏好")
    interests: list[str] = Field(default_factory=list, description="兴趣标签")
    reading_habits: dict[str, Any] | None = Field(None, description="阅读习惯")


class RestrictionZoneOutput(BaseModel):
    """内容禁区。"""
    type: str = Field(..., description="禁区类型")
    description: str = Field(..., description="描述")
    severity: str = Field(..., pattern=r"^(forbidden|cautionary)$", description="严重程度")


class StyleTemplateOutput(BaseModel):
    """风格模板。"""
    narrative_style: str | None = Field(None, description="叙事风格")
    dialogue_style: str | None = Field(None, description="对话风格")
    description_style: str | None = Field(None, description="描写风格")
    pacing_preference: str | None = Field(None, description="节奏偏好")


class M01ProjectPositioningOutput(BaseModel):
    """M01 项目定位引擎输出。"""
    target_audience: TargetAudienceOutput
    restrictions: list[RestrictionZoneOutput]
    style_template: StyleTemplateOutput
    quality_constraints: dict[str, Any]


# ============ M02 故事主题引擎输出 ============

class M02StoryThemeOutput(BaseModel):
    """M02 故事主题引擎输出。"""
    theme_main: str = Field(..., description="主主题")
    theme_sub: list[str] = Field(default_factory=list, description="副主题")
    core_conflict: str = Field(..., description="核心冲突")
    story_tone: str = Field(..., description="故事基调")
    thematic_elements: list[str] = Field(default_factory=list, description="主题元素")


# ============ M03 世界观引擎输出 ============

class WorldRuleOutput(BaseModel):
    """世界规则。"""
    name: str = Field(..., description="规则名称")
    description: str = Field(..., description="规则描述")
    constraints: list[str] = Field(default_factory=list, description="约束条件")


class GeographyOutput(BaseModel):
    """地理设定。"""
    name: str = Field(..., description="地点名称")
    type: str = Field(..., description="地点类型")
    description: str | None = Field(None, description="描述")
    features: list[str] = Field(default_factory=list, description="特征")


class PowerSystemOutput(BaseModel):
    """力量体系。"""
    name: str = Field(..., description="体系名称")
    levels: list[str] = Field(default_factory=list, description="等级划分")
    source: str | None = Field(None, description="力量来源")
    limitations: list[str] = Field(default_factory=list, description="限制条件")


class M03WorldViewOutput(BaseModel):
    """M03 世界观引擎输出。"""
    world_overview: str = Field(..., description="世界概览")
    world_rules: list[WorldRuleOutput]
    geography: list[GeographyOutput]
    power_system: PowerSystemOutput


# ============ M04 修炼体系引擎输出 ============

class CultivationLevelOutput(BaseModel):
    """修炼等级。"""
    level: str = Field(..., description="等级名称")
    rank: int = Field(..., ge=1, description="等级排名")
    characteristics: str | None = Field(None, description="等级特征")
    breakthrough_requirements: list[str] = Field(default_factory=list, description="突破要求")


class CultivationMethodOutput(BaseModel):
    """修炼功法。"""
    name: str = Field(..., description="功法名称")
    type: str = Field(..., description="功法类型")
    description: str | None = Field(None, description="描述")
    requirements: list[str] = Field(default_factory=list, description="修炼要求")


class M04CultivationSystemOutput(BaseModel):
    """M04 修炼体系引擎输出。"""
    cultivation_levels: list[CultivationLevelOutput]
    cultivation_methods: dict[str, CultivationMethodOutput]
    cultivation_resources: dict[str, Any]


# ============ M05 金手指引擎输出 ============

class GoldenFingerAbilityOutput(BaseModel):
    """金手指能力。"""
    name: str = Field(..., description="能力名称")
    description: str = Field(..., description="能力描述")
    unlock_condition: str | None = Field(None, description="解锁条件")
    power_level: str | None = Field(None, description="能力等级")


class M05GoldenFingerOutput(BaseModel):
    """M05 金手指引擎输出。"""
    type: str = Field(..., description="金手指类型")
    description: str = Field(..., description="金手指描述")
    origin: str | None = Field(None, description="来源")
    abilities: list[GoldenFingerAbilityOutput]
    growth_system: dict[str, Any] | None = Field(None, description="成长体系")


# ============ M06 法宝引擎输出 ============

class ArtifactOutput(BaseModel):
    """法宝。"""
    name: str = Field(..., description="法宝名称")
    type: str = Field(..., description="法宝类型")
    rank: str | None = Field(None, description="法宝等级")
    description: str | None = Field(None, description="描述")
    abilities: list[str] = Field(default_factory=list, description="能力")
    owner: str | None = Field(None, description="持有者")


class M06ArtifactsOutput(BaseModel):
    """M06 法宝引擎输出。"""
    artifacts: list[ArtifactOutput]
    artifact_categories: dict[str, list[str]] | None = Field(None, description="法宝分类")


# ============ M07 势力引擎输出 ============

class FactionOutput(BaseModel):
    """势力。"""
    name: str = Field(..., description="势力名称")
    type: str = Field(..., description="势力类型")
    description: str | None = Field(None, description="描述")
    strength_level: str | None = Field(None, description="实力等级")
    territory: list[str] = Field(default_factory=list, description="领土范围")
    key_members: list[str] = Field(default_factory=list, description="关键成员")
    relationships: dict[str, str] | None = Field(None, description="势力关系")


class PowerStructureOutput(BaseModel):
    """权力结构。"""
    hierarchy: list[dict[str, Any]] = Field(..., description="等级体系")
    authority_distribution: dict[str, Any] | None = Field(None, description="权力分配")


class M07FactionsOutput(BaseModel):
    """M07 势力引擎输出。"""
    factions: list[FactionOutput]
    power_structure: PowerStructureOutput
