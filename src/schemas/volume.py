"""卷册 Pydantic 模型。"""

from pydantic import BaseModel, Field

from src.schemas.base import BaseSchema, BaseResponse


class VolumeCreate(BaseSchema):
    """卷册创建请求。"""

    volume_number: int = Field(..., ge=1, description="卷号")
    title: str = Field(..., min_length=1, max_length=200, description="标题")
    description: str | None = Field(None, max_length=1000, description="描述")
    start_chapter: int = Field(..., ge=1, description="起始章节")
    end_chapter: int = Field(..., ge=1, description="结束章节")
    plot_summary: str | None = Field(None, max_length=2000, description="情节概要")
    main_conflict: str | None = Field(None, max_length=500, description="主要冲突")
    resolution: str | None = Field(None, max_length=500, description="结局概要")
    key_characters: list[str] | None = Field(None, description="关键角色")
    key_locations: list[str] | None = Field(None, description="关键地点")
    key_events: list[str] | None = Field(None, description="关键事件")
    foreshadowing: list[str] | None = Field(None, description="伏笔")
    estimated_words: int | None = Field(None, ge=0, description="预估字数")
    attributes: dict | None = None


class VolumeDetail(BaseResponse):
    """卷册详情响应。"""

    id: str
    project_id: str
    volume_number: int
    title: str
    description: str | None = None
    start_chapter: int
    end_chapter: int
    plot_summary: str | None = None
    main_conflict: str | None = None
    resolution: str | None = None
    key_characters: list[str] | None = None
    key_locations: list[str] | None = None
    key_events: list[str] | None = None
    foreshadowing: list[str] | None = None
    estimated_words: int | None = None
    actual_chapters: int | None = None
    actual_words: int | None = None
    created_from_trace: str | None = None
    attributes: dict | None = None
    created_at: str | None = None
    updated_at: str | None = None


class VolumeUpdate(BaseSchema):
    """卷册更新请求。"""

    title: str | None = Field(None, min_length=1, max_length=200, description="标题")
    description: str | None = Field(None, max_length=1000, description="描述")
    plot_summary: str | None = Field(None, max_length=2000, description="情节概要")
    main_conflict: str | None = Field(None, max_length=500, description="主要冲突")
    resolution: str | None = Field(None, max_length=500, description="结局概要")
    key_characters: list[str] | None = Field(None, description="关键角色")
    key_locations: list[str] | None = Field(None, description="关键地点")
    key_events: list[str] | None = Field(None, description="关键事件")
    foreshadowing: list[str] | None = Field(None, description="伏笔")
    estimated_words: int | None = Field(None, ge=0, description="预估字数")
    actual_chapters: int | None = Field(None, ge=0, description="实际章节数")
    actual_words: int | None = Field(None, ge=0, description="实际字数")
    attributes: dict | None = None
