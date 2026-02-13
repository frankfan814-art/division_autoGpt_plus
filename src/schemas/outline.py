"""M09a 整体大纲 Schema。"""

from typing import Any

from pydantic import Field

from src.schemas.base import BaseSchema


class OutlineGenerateRequest(BaseSchema):
    project_id: str = Field(..., description="项目 ID")
    story_core: dict[str, Any] | None = Field(default=None, description="故事核心（可选）")
    master_timeline: dict[str, Any] | None = Field(default=None, description="时间轴（可选）")
    volume_plan: dict[str, Any] | None = Field(default=None, description="分卷结构（可选）")


class OutlineUpdateRequest(BaseSchema):
    book_arcs: list[dict[str, Any]] | None = None
    volume_arcs: list[dict[str, Any]] | None = None
    stage_nodes: list[dict[str, Any]] | None = None
    foreshadowing_baseline: list[dict[str, Any]] | None = None


class OutlineResponse(BaseSchema):
    id: str
    project_id: str
    version: int
    book_arcs: list[dict[str, Any]] | None = None
    volume_arcs: list[dict[str, Any]] | None = None
    stage_nodes: list[dict[str, Any]] | None = None
    foreshadowing_baseline: list[dict[str, Any]] | None = None


class OutlineSnapshotRequest(BaseSchema):
    chapter: int
    summary: str
    world_state: str | None = None
    character_state: str | None = None


class OutlineSnapshotResponse(BaseSchema):
    id: str
    project_id: str
    chapter: int
    summary: str
    world_state: str | None = None
    character_state: str | None = None
