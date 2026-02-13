"""引擎相关 Pydantic 模型。"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field, ConfigDict, model_serializer

from src.schemas.base import BaseSchema, BaseResponse


class RetryPolicy(BaseSchema):
    """重试策略配置。"""

    max_retries: int = Field(default=3, ge=0, description="最大重试次数", alias="maxRetries")
    retry_delay: float = Field(default=1.0, ge=0, description="重试延迟（秒）", alias="retryDelay")
    backoff_multiplier: float = Field(default=2.0, ge=1.0, description="退避倍数", alias="backoffMultiplier")
    retry_on_timeout: bool = Field(default=True, description="是否在超时时重试", alias="retryOnTimeout")
    retry_on_error: bool = Field(default=False, description="是否在错误时重试", alias="retryOnError")


class EngineExecuteRequest(BaseSchema):
    """
    引擎执行请求。

    ## 示例

    ```json
    {
      "projectId": "proj_abc123",
      "taskId": "task_custom_id",
      "engineId": "engine.chapter-generation",
      "taskType": "generate",
      "dependencies": ["engine.chapter-spec"],
      "input": {
        "chapterNumber": 1,
        "targetWordCount": 3000
      },
      "modelConfig": {
        "model": "qwen-plus",
        "temperature": 0.7,
        "maxTokens": 4096
      },
      "retryPolicy": {
        "maxRetries": 3,
        "retryDelay": 1.0
      },
      "traceId": "trace_custom_id"
    }
    ```
    """

    # 必需字段
    project_id: str = Field(description="项目 ID", alias="projectId")

    # 可选字段 - 任务标识
    task_id: str | None = Field(default=None, description="任务 ID（可选，自定义标识）", alias="taskId")
    engine_id: str | None = Field(default=None, description="引擎 ID（可选，从路径获取时可不传）", alias="engineId")
    trace_id: str | None = Field(default=None, description="追踪 ID（可选，用于链路追踪）", alias="traceId")

    # 任务配置
    task_type: str = Field(default="default", description="任务类型", alias="taskType")
    dependencies: list[str] | None = Field(default=None, description="依赖的引擎 ID 列表")
    priority: int = Field(default=5, ge=1, le=10, description="任务优先级（1-10，数字越小优先级越高）")

    # 输入数据
    input: dict[str, Any] = Field(default_factory=dict, description="输入数据")

    # 模型配置
    # 使用 llm_params 避免 model_config 与 Pydantic 内置属性冲突
    llm_params: dict[str, Any] = Field(
        default_factory=dict,
        description="模型配置（model/temperature/max_tokens 等）",
        alias="modelConfig",
    )
    llm_config: dict[str, Any] = Field(
        default_factory=dict,
        description="兼容字段：同 modelConfig",
    )

    # 重试策略
    retry_policy: RetryPolicy | None = Field(default=None, description="重试策略配置", alias="retryPolicy")

    # 其他配置
    timeout: int | None = Field(default=None, ge=1, description="任务超时时间（秒）")
    metadata: dict[str, Any] | None = Field(default=None, description="额外元数据")


class EngineTraceResponse(BaseResponse):
    """引擎执行 Trace 响应。"""

    id: str
    project_id: str
    engine_id: str
    task_id: str
    status: str
    success: bool = Field(description="是否成功")
    error: dict[str, Any] | None = Field(default=None, description="错误信息")
    input_data: dict[str, Any] | None = None
    output_data: dict[str, Any] | None = None
    error_message: str | None = None
    llm_model: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    duration_ms: float | None = None
    raw_output: str | None = None
    created_at: str | None = None


class EngineMetadata(BaseSchema):
    """引擎元信息。"""

    engine_id: str
    engine_name: str
    engine_version: str
    engine_description: str
    dependencies: list[str]
    default_model: str
    default_temperature: float
    default_max_tokens: int


class EngineSummary(BaseSchema):
    """引擎状态摘要。"""

    engine_id: str
    status: str
    last_executed: str
    last_success: bool
    duration_ms: float | None
    total_tokens: int


class EnginesSummaryResponse(BaseSchema):
    """项目所有引擎状态摘要。"""

    project_id: str
    engines: list[EngineSummary]
    total_engines: int


class PromptTemplateRequest(BaseSchema):
    """Prompt 模板更新请求。"""

    template_name: str
    content: str


class PromptTemplateResponse(BaseSchema):
    """Prompt 模板响应。"""

    template_name: str
    content: str
    updated_at: str


class TaskLogEntry(BaseSchema):
    """任务日志条目。"""

    timestamp: str = Field(description="日志时间戳", alias="timestamp")
    level: str = Field(description="日志级别（INFO/WARNING/ERROR）", alias="level")
    message: str = Field(description="日志消息", alias="message")
    engine_id: str | None = Field(default=None, description="引擎 ID", alias="engineId")
    stage: str | None = Field(default=None, description="执行阶段", alias="stage")
    metadata: dict[str, Any] | None = Field(default=None, description="额外元数据", alias="metadata")


class TaskLogResponse(BaseResponse):
    """任务日志响应。"""

    task_id: str = Field(description="任务 ID", alias="taskId")
    logs: list[TaskLogEntry] = Field(description="日志条目列表", alias="logs")
    total: int = Field(description="日志总数", alias="total")


class TaskMetrics(BaseSchema):
    """任务执行指标。"""

    prompt_tokens: int = Field(description="输入 token 数", alias="promptTokens")
    completion_tokens: int = Field(description="输出 token 数", alias="completionTokens")
    total_tokens: int = Field(description="总 token 数", alias="totalTokens")
    duration_ms: float | None = Field(default=None, description="执行耗时（毫秒）", alias="durationMs")
    model: str = Field(description="使用的模型", alias="model")


class TaskDetailResponse(BaseResponse):
    """任务详情响应。"""

    task_id: str = Field(description="任务 ID", alias="taskId")
    project_id: str = Field(description="项目 ID", alias="projectId")
    engine_id: str = Field(description="引擎 ID", alias="engineId")
    status: str = Field(description="任务状态", alias="status")
    created_at: str = Field(description="创建时间", alias="createdAt")
    updated_at: str | None = Field(default=None, description="更新时间", alias="updatedAt")
    started_at: str | None = Field(default=None, description="开始时间", alias="startedAt")
    completed_at: str | None = Field(default=None, description="完成时间", alias="completedAt")
    duration_ms: float | None = Field(default=None, description="执行耗时（毫秒）", alias="durationMs")

    # 任务配置
    input: dict[str, Any] | None = Field(default=None, description="任务输入", alias="input")
    output: dict[str, Any] | None = Field(default=None, description="任务输出", alias="output")
    error: str | None = Field(default=None, description="错误信息", alias="error")
    metrics: TaskMetrics | None = Field(default=None, description="执行指标", alias="metrics")

    # 引擎信息
    engine_name: str | None = Field(default=None, description="引擎名称", alias="engineName")
    engine_category: str | None = Field(default=None, description="引擎分类", alias="engineCategory")

    # 重写/重试信息
    retry_count: int = Field(default=0, description="重试次数", alias="retryCount")
    parent_task_id: str | None = Field(default=None, description="父任务 ID（重试时）", alias="parentTaskId")
    rewrite_count: int = Field(default=0, description="重写次数", alias="rewriteCount")

    # 元数据
    trace_id: str | None = Field(default=None, description="追踪 ID", alias="traceId")
    metadata: dict[str, Any] | None = Field(default=None, description="额外元数据", alias="metadata")
