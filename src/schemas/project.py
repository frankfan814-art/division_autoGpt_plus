"""Project Pydantic 模型。"""

from pydantic import BaseModel, Field, field_validator
from datetime import datetime

from src.schemas.base import BaseSchema, BaseResponse


class ProjectCreate(BaseSchema):
    """项目创建请求。"""

    name: str = Field(..., min_length=1, max_length=200, description="项目名称")
    description: str | None = Field(None, max_length=2000, description="项目描述")
    genre: str = Field(default="xuanhuan", description="类型")
    target_chapters: int = Field(default=2000, ge=1, le=10000, description="目标章节数")
    target_words_per_chapter: int = Field(default=3000, ge=100, le=50000, description="目标每章字数")
    restricted_zones: list[str] | None = Field(None, description="禁区清单")

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        """验证项目名称。"""
        v = v.strip()
        if not v:
            raise ValueError("项目名称不能为空")
        if len(v) > 200:
            raise ValueError("项目名称不能超过200个字符")
        return v

    @field_validator("target_chapters")
    @classmethod
    def validate_target_chapters(cls, v: int) -> int:
        """验证目标章节数。"""
        if v < 1:
            raise ValueError("目标章节数必须大于0")
        if v > 10000:
            raise ValueError("目标章节数不能超过10000")
        return v

    @field_validator("target_words_per_chapter")
    @classmethod
    def validate_target_words_per_chapter(cls, v: int) -> int:
        """验证目标每章字数。"""
        if v < 100:
            raise ValueError("目标每章字数不能少于100")
        if v > 50000:
            raise ValueError("目标每章字数不能超过50000")
        return v


class ProjectDetail(BaseResponse):
    """项目详情响应。"""

    id: str
    name: str
    description: str | None = None
    genre: str
    target_chapters: int
    target_words_per_chapter: int
    status: str | None = None
    owner_id: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    # M01-M07 扩展字段
    audience_age_range: str | None = None
    audience_gender: str | None = None
    target_audience: dict | None = None
    scale: dict | None = None
    restrictions: dict | None = None
    style: dict | None = None
    theme_main: str | None = None
    world_overview: str | None = None
    golden_finger_type: str | None = None
    # 统计字段
    actual_chapters: int = 0
    actual_words: int = 0
    completion_percentage: float = 0.0
    # 引擎状态
    engine_status: dict | None = None


class ProjectUpdate(BaseSchema):
    """项目更新请求。"""

    name: str | None = Field(None, description="项目名称")
    description: str | None = Field(None, description="项目描述")
    genre: str | None = Field(None, description="类型")
    target_chapters: int | None = Field(None, description="目标章节数")
    target_words_per_chapter: int | None = Field(None, description="目标每章字数")
    status: str | None = Field(None, description="状态")
