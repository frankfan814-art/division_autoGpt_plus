"""人物 Pydantic 模型。"""

from pydantic import BaseModel, Field

from src.schemas.base import BaseSchema, BaseResponse


class CharacterCreate(BaseSchema):
    """人物创建请求。"""

    name: str = Field(..., min_length=1, max_length=100, description="姓名")
    description: str | None = Field(None, max_length=500, description="描述")
    role: str = Field(default="supporting", pattern="^(protagonist|antagonist|supporting)$", description="角色定位")
    personality: dict | None = None
    background: str | None = Field(None, max_length=1000, description="背景")
    appearance: str | None = Field(None, max_length=500, description="外貌")
    cultivation_level: str | None = Field(None, max_length=50, description="修炼等级")
    cultivation_path: str | None = Field(None, max_length=100, description="修炼道路")
    relationships: dict | None = None
    attributes: dict | None = None


class CharacterDetail(BaseResponse):
    """人物详情响应。"""

    id: str
    project_id: str
    name: str
    description: str | None = None
    role: str
    personality: dict | None = None
    background: str | None = None
    appearance: str | None = None
    cultivation_level: str | None = None
    cultivation_path: str | None = None
    relationships: dict | None = None
    first_appearance_chapter: int | None = None
    created_from_trace: str | None = None
    attributes: dict | None = None
    created_at: str | None = None
    updated_at: str | None = None


class CharacterUpdate(BaseSchema):
    """人物更新请求。"""

    name: str | None = Field(None, min_length=1, max_length=100, description="姓名")
    description: str | None = Field(None, max_length=500, description="描述")
    role: str | None = Field(None, pattern="^(protagonist|antagonist|supporting)$", description="角色定位")
    personality: dict | None = None
    background: str | None = Field(None, max_length=1000, description="背景")
    appearance: str | None = Field(None, max_length=500, description="外貌")
    cultivation_level: str | None = Field(None, max_length=50, description="修炼等级")
    cultivation_path: str | None = Field(None, max_length=100, description="修炼道路")
    relationships: dict | None = None
    attributes: dict | None = None


class CharacterState(BaseResponse):
    """人物状态响应（M10 引擎输出）。"""

    character_id: str
    name: str
    realm: str | None = None
    sub_realm: str | None = None
    location: str | None = None
    health_status: str | None = None
    techniques: list[str] | None = None
    inventory: list[str] | None = None
    last_appeared_chapter: int | None = None
