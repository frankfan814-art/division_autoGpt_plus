"""Pydantic 基础响应模型。"""

from typing import Generic, TypeVar, Any

from pydantic import BaseModel, ConfigDict, Field

from src.utils.serialization import to_camel

T = TypeVar("T")


class BaseSchema(BaseModel):
    """基础 Schema - 支持 camelCase 输出。"""

    model_config = ConfigDict(
        alias_generator=to_camel,
        populate_by_name=True,
    )


class BaseResponse(BaseSchema):
    """基础响应模型 - 默认继承 BaseSchema。"""

    pass


class ApiResponse(BaseResponse, Generic[T]):
    """
    成功响应。

    ## 示例

    ```json
    {
      "success": true,
      "data": {
        "id": "proj_123",
        "name": "示例项目"
      },
      "requestId": "trace_abc123"
    }
    ```
    """

    success: bool = Field(default=True, description="请求是否成功")
    data: T | None = Field(default=None, alias="data", description="响应数据")
    request_id: str | None = Field(
        default=None,
        alias="requestId",
        description="请求 ID，用于链路追踪",
    )


class ValidationErrorItem(BaseSchema):
    """验证错误项。"""

    field: str = Field(description="错误字段路径", alias="field")
    message: str = Field(description="错误消息", alias="message")
    type: str = Field(description="错误类型", alias="type")


class ErrorDetailInfo(BaseSchema):
    """错误详情。"""

    code: str = Field(description="错误码", alias="code")
    message: str = Field(description="错误消息", alias="message")
    details: dict[str, Any] | None = Field(None, alias="details", description="错误详细信息")


class ErrorResponse(BaseResponse):
    """错误响应。"""

    success: bool = Field(default=False, alias="success", description="请求是否成功")
    error: ErrorDetailInfo = Field(description="错误详情", alias="error")
    request_id: str | None = Field(None, alias="requestId", description="请求 ID")


class PaginatedResponse(BaseResponse, Generic[T]):
    """分页响应。"""

    success: bool = Field(default=True, alias="success", description="请求是否成功")
    items: list[T] = Field(description="数据列表", alias="items")
    total: int = Field(description="总记录数", alias="total")
    page: int = Field(description="当前页码", alias="page")
    page_size: int = Field(description="每页记录数", alias="pageSize")
    request_id: str | None = Field(None, alias="requestId", description="请求 ID")
