"""结构规划（M08-M12）Schema。"""

from typing import Any

from pydantic import Field

from src.schemas.base import BaseSchema

# 从 engine_output 导入 M08-M14 输出 Schema（向后兼容别名）
from src.schemas.engine_output import (
    TimelineOutput as M08TimelineOutput,
    VolumeStructureOutput as M09VolumeStructureOutput,
    CharacterStatesOutput as M10CharacterStateOutput,
    ForeshadowingSystemOutput as M11ForeshadowingOutput,
    ChapterSpecOutput as M12ChapterSpecOutput,
)


class PlanningGenerateRequest(BaseSchema):
    project_id: str = Field(..., description="项目 ID")
    input: dict[str, Any] | None = Field(default=None, description="引擎输入")


class PlanningGenerateResponse(BaseSchema):
    project_id: str
    engine_id: str
    trace_id: str
    output: dict[str, Any]


class ForeshadowingPlanRequest(BaseSchema):
    """伏笔计划生成请求。"""

    project_id: str = Field(..., description="项目 ID", alias="projectId")
    volume_plan: dict[str, Any] | None = Field(default=None, description="分卷计划", alias="volumePlan")
    master_timeline: dict[str, Any] | None = Field(default=None, description="主线时间轴", alias="masterTimeline")
    story_core: dict[str, Any] | None = Field(default=None, description="故事核心设定", alias="storyCore")
    constraints: dict[str, Any] | None = Field(default=None, description="约束条件")


class ForeshadowingStatistics(BaseSchema):
    """伏笔统计信息。"""

    total_count: int = Field(..., description="伏笔总数")
    by_status: dict[str, int] = Field(default_factory=dict, description="按状态分组统计")
    by_type: dict[str, int] = Field(default_factory=dict, description="按类型分组统计")
    resolution_rate: float = Field(..., description="回收率")
    pending_resolution: int = Field(..., description="待回收数量")


class ForeshadowingPlanResponse(BaseSchema):
    """伏笔计划生成响应。"""

    plan_id: str = Field(..., description="计划 ID", alias="planId")
    project_id: str = Field(..., description="项目 ID", alias="projectId")
    foreshadowings: list[dict[str, Any]] = Field(default_factory=list, description="伏笔列表")
    statistics: ForeshadowingStatistics = Field(..., description="统计信息")
    created_at: str | None = Field(None, description="创建时间", alias="createdAt")


class TimelineResponse(BaseSchema):
    project_id: str
    events: list[dict[str, Any]] | None = None


class VolumeResponse(BaseSchema):
    project_id: str
    volumes: list[dict[str, Any]] | None = None


class CharacterStateResponse(BaseSchema):
    project_id: str
    characters: list[dict[str, Any]] | None = None


class ForeshadowingResponse(BaseSchema):
    project_id: str
    foreshadowings: list[dict[str, Any]] | None = None


class ChapterSpecResponse(BaseSchema):
    project_id: str
    output: dict[str, Any] | None = None


class ChapterSpecDetail(BaseSchema):
    """章节规格详情 - 符合文档要求的完整结构。"""

    spec_id: str | None = None
    project_id: str
    chapter_number: int
    title: str
    title_suggestion: str | None = None

    # 核心规格字段
    plot_goals: list[str] = []
    main_conflict: str = ""
    expected_outcome: str = ""
    content_requirements: dict = {}
    foreshadowing_instructions: list[dict] = []
    constraints: dict = {}

    # 元数据与审核门控
    metadata: dict = {}
    previous_chapter_summary: dict | None = None

    version: int = 1
    status: str = "draft"
    created_at: str | None = None
    updated_at: str | None = None


class ChapterSpecUpdate(BaseSchema):
    """章节规格更新请求。"""

    title: str | None = None
    title_suggestion: str | None = None
    plot_goals: list[str] | None = None
    main_conflict: str | None = None
    expected_outcome: str | None = None
    content_requirements: dict | None = None
    foreshadowing_instructions: list[dict] | None = None
    constraints: dict | None = None
    metadata: dict | None = None
    previous_chapter_summary: dict | None = None
    status: str | None = None
