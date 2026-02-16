"""流水线相关 Pydantic Schema。"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

from src.schemas.base import BaseSchema


class EngineProgress(BaseSchema):
    """单个引擎进度."""

    engine_id: str = Field(description="引擎 ID", alias="engineId")
    engine_name: str | None = Field(default=None, description="引擎名称", alias="engineName")
    status: str = Field(description="状态: pending, running, completed, failed")
    started_at: datetime | None = Field(default=None, description="开始时间", alias="startedAt")
    completed_at: datetime | None = Field(default=None, description="完成时间", alias="completedAt")
    error: str | None = Field(default=None, description="错误信息")


class FullPipelineStatus(BaseSchema):
    """完整流水线状态."""

    project_id: str = Field(description="项目 ID", alias="projectId")
    status: str = Field(description="状态: idle, running, completed, failed, cancelled")
    current_phase: str = Field(default="", description="当前阶段: foundation, planning, generation, quality", alias="currentPhase")
    current_engine: str | None = Field(default=None, description="当前执行的引擎", alias="currentEngine")
    engines: list[EngineProgress] = Field(default_factory=list, description="引擎进度列表")
    chapters_total: int = Field(default=0, description="目标章节总数", alias="chaptersTotal")
    chapters_completed: int = Field(default=0, description="已完成章节数", alias="chaptersCompleted")
    started_at: datetime | None = Field(default=None, description="开始时间", alias="startedAt")
    completed_at: datetime | None = Field(default=None, description="完成时间", alias="completedAt")
    error: str | None = Field(default=None, description="错误信息")


class FullPipelineRequest(BaseSchema):
    """完整流水线执行请求."""

    start_from_engine: str | None = Field(
        default=None,
        description="从哪个引擎开始，默认 M01",
        alias="startFromEngine"
    )
    target_chapters: int | None = Field(
        default=None,
        description="目标章节数，默认使用项目配置",
        alias="targetChapters"
    )
    config: dict[str, Any] | None = Field(
        default=None,
        description="额外配置"
    )
