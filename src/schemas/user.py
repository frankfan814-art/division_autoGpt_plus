"""用户 Pydantic 模型。"""

from pydantic import BaseModel, EmailStr, Field

from src.schemas.base import BaseSchema, BaseResponse


class UserCreate(BaseSchema):
    """用户创建请求。"""

    username: str = Field(..., min_length=3, max_length=50, description="用户名")
    email: EmailStr = Field(..., description="邮箱")
    password: str = Field(..., min_length=8, max_length=100, description="密码")
    full_name: str | None = Field(None, max_length=100, description="全名")


class UserLogin(BaseSchema):
    """用户登录请求。"""

    username: str = Field(..., description="用户名")
    password: str = Field(..., description="密码")


class UserDetail(BaseResponse):
    """用户详情响应。"""

    id: str
    username: str
    email: str
    full_name: str | None = None
    is_active: bool
    is_superuser: bool
    created_at: str | None = None
    updated_at: str | None = None


class UserUpdate(BaseSchema):
    """用户更新请求。"""

    email: EmailStr | None = Field(None, description="邮箱")
    full_name: str | None = Field(None, max_length=100, description="全名")
    password: str | None = Field(None, min_length=8, max_length=100, description="密码")


class Token(BaseSchema):
    """JWT Token 响应。"""

    access_token: str = Field(..., description="访问令牌")
    token_type: str = Field(default="bearer", description="令牌类型")
    user: UserDetail = Field(..., description="用户信息")


class TokenData(BaseModel):
    """Token 数据解析（内部使用）。"""

    username: str | None = None
    user_id: str | None = None


class APIKeyCreate(BaseSchema):
    """API Key 创建请求。"""

    name: str = Field(..., min_length=1, max_length=100, description="Key 名称")
    expires_in_days: int | None = Field(None, ge=1, le=365, description="过期天数")


class APIKeyDetail(BaseResponse):
    """API Key 详情。"""

    id: str
    name: str
    prefix: str
    is_active: bool
    expires_at: str | None = None
    last_used_at: str | None = None
    created_at: str | None = None


class APIKeyResponse(BaseSchema):
    """API Key 创建响应。"""

    api_key: str = Field(..., description="API Key（仅显示一次）")
    detail: APIKeyDetail = Field(..., description="Key 详情")
