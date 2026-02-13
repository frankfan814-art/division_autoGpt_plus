"""章节相关 Schema。"""

from pydantic import BaseModel, Field

from src.schemas.base import BaseSchema, BaseResponse


class ChapterCreate(BaseSchema):
    """章节创建请求。"""

    chapter_number: int = Field(..., ge=1, description="章节号")
    title: str = Field(..., min_length=1, max_length=200, description="标题")
    content: str = Field(..., min_length=1, description="内容")
    status: str = Field(default="draft", description="状态")
    word_count: int | None = Field(None, ge=0, description="字数")
    metadata: dict | None = Field(None, description="元数据")


class ChapterUpdate(BaseSchema):
    """章节更新请求。"""

    title: str | None = Field(None, min_length=1, max_length=200, description="标题")
    content: str | None = Field(None, min_length=1, description="内容")
    change_notes: str | None = Field(None, description="变更说明")
    status: str | None = Field(None, description="状态")
    word_count: int | None = Field(None, ge=0, description="字数")
    metadata: dict | None = Field(None, description="元数据")


class ChapterDetail(BaseResponse):
    """章节详情响应。"""

    id: str
    project_id: str
    chapter_number: int
    title: str
    content: str | None = None
    word_count: int
    status: str
    metadata: dict | None = None
    citations: list[str] | None = None
    version: int | None = None
    edit_history: list[dict] | None = None
    created_at: str | None = None
    updated_at: str | None = None


class ChapterSpec(BaseSchema):
    """章节规格（内部使用）。"""

    id: str
    project_id: str
    chapter_number: int
    title: str
    title_suggestion: str | None = None

    plot_goals: list[str] = []
    main_conflict: str
    expected_outcome: str

    content_requirements: dict
    foreshadowing_instructions: list[dict] = []
    constraints: dict
    metadata: dict
    previous_chapter_summary: dict | None = None

    version: int = 1
    status: str = "draft"
    created_at: str | None = None
    updated_at: str | None = None


class ChapterContent(BaseSchema):
    """章节内容（内部使用）。"""

    id: str
    project_id: str
    chapter_number: int
    title: str
    content: str
    metadata: dict
    citations: list[str] = []
    version: int = 1
    status: str = "draft"
    created_at: str | None = None
    edit_history: list[dict] | None = None
