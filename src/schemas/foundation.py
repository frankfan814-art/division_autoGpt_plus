"""基础设定（M01-M03）Schema。"""

from typing import Any

from pydantic import Field

from src.schemas.base import BaseSchema


class FoundationGenerateRequest(BaseSchema):
    project_id: str = Field(..., description="项目 ID")
    input: dict[str, Any] | None = Field(default=None, description="引擎输入")


class FoundationGenerateResponse(BaseSchema):
    project_id: str = Field(..., description="项目 ID")
    engine_id: str = Field(..., description="引擎 ID")
    trace_id: str = Field(..., description="执行 Trace ID")
    output: dict[str, Any] = Field(..., description="引擎输出")


class M01UpdateRequest(BaseSchema):
    target_audience: dict[str, Any] | None = Field(default=None, description="受众画像")
    scale: dict[str, Any] | None = Field(default=None, description="规模配置")
    restrictions: list[dict[str, Any]] | dict[str, Any] | None = Field(default=None, description="创作约束")
    style: dict[str, Any] | None = Field(default=None, description="风格模板")
    quality_constraints: dict[str, Any] | None = Field(default=None, description="质量约束")


class M01ConfigResponse(BaseSchema):
    project_id: str
    target_audience: dict[str, Any] | None = None
    scale: dict[str, Any] | None = None
    restrictions: list[dict[str, Any]] | dict[str, Any] | None = None
    style: dict[str, Any] | None = None
    quality_constraints: dict[str, Any] | None = None


class M02UpdateRequest(BaseSchema):
    theme_main: str | None = None
    theme_sub: list[str] | None = None
    core_conflict: str | None = None
    story_tone: str | None = None
    thematic_elements: list[str] | None = None


class M02StoryThemeResponse(BaseSchema):
    project_id: str
    theme_main: str | None = None
    theme_sub: list[str] | None = None
    core_conflict: str | None = None
    story_tone: str | None = None
    thematic_elements: list[str] | None = None


class M03UpdateRequest(BaseSchema):
    world_overview: str | None = None
    world_rules: list[dict[str, Any]] | dict[str, Any] | None = None
    geography: list[dict[str, Any]] | dict[str, Any] | None = None
    power_system: dict[str, Any] | None = None


class M03WorldRulesResponse(BaseSchema):
    project_id: str
    world_overview: str | None = None
    world_rules: list[dict[str, Any]] | dict[str, Any] | None = None
    geography: list[dict[str, Any]] | dict[str, Any] | None = None
    power_system: dict[str, Any] | None = None


class M04UpdateRequest(BaseSchema):
    cultivation_levels: list[dict[str, Any]] | None = None
    cultivation_methods: dict[str, Any] | None = None
    cultivation_resources: dict[str, Any] | None = None


class M04CultivationResponse(BaseSchema):
    project_id: str
    cultivation_levels: list[dict[str, Any]] | None = None
    cultivation_methods: dict[str, Any] | None = None
    cultivation_resources: dict[str, Any] | None = None


class M05UpdateRequest(BaseSchema):
    golden_finger_type: str | None = None
    golden_finger_description: str | None = None
    golden_finger_origin: str | None = None
    golden_finger_abilities: list[dict[str, Any]] | None = None
    golden_finger_growth_system: dict[str, Any] | None = None


class M05GoldenFingerResponse(BaseSchema):
    project_id: str
    golden_finger_type: str | None = None
    golden_finger_description: str | None = None
    golden_finger_origin: str | None = None
    golden_finger_abilities: list[dict[str, Any]] | None = None
    golden_finger_growth_system: dict[str, Any] | None = None


class M06UpdateRequest(BaseSchema):
    artifacts: list[dict[str, Any]] | None = None
    artifact_categories: dict[str, Any] | None = None


class M06ArtifactsResponse(BaseSchema):
    project_id: str
    artifacts: list[dict[str, Any]] | None = None
    artifact_categories: dict[str, Any] | None = None


class M07UpdateRequest(BaseSchema):
    factions: list[dict[str, Any]] | None = None
    power_structure: dict[str, Any] | None = None


class M07FactionsResponse(BaseSchema):
    project_id: str
    factions: list[dict[str, Any]] | None = None
    power_structure: dict[str, Any] | None = None
