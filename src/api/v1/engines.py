"""引擎相关 API 路由。"""

import logging

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_db, get_current_user
from src.core.exceptions import NotFoundException, AppException, ErrorCode
from src.engines import get_registry
from src.schemas.base import ApiResponse
from src.schemas.engine import EngineExecuteRequest, EnginesSummaryResponse
from src.services.engine_service import EngineService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/engines", tags=["engines"])


@router.get(
    "",
    response_model=ApiResponse[list],
    summary="获取所有可用引擎",
    description="""
获取系统中所有可用引擎的列表。

## 引擎分类

| 分类 | 引擎 ID | 描述 |
|------|---------|------|
| 基础设定 | engine.project-positioning | M01 项目定位与约束定义 |
| 基础设定 | engine.story-theme | M02 故事母题与冲突 |
| 基础设定 | engine.world-rules | M03 世界观底层规则 |
| 基础设定 | engine.cultivation-system | M04 修炼体系 |
| 基础设定 | engine.golden-finger | M05 金手指系统 |
| 基础设定 | engine.artifacts | M06 功法与法宝 |
| 基础设定 | engine.faction | M07 势力结构 |
| 规划 | engine.timeline | M08 主线时间轴 |
| 规划 | engine.volume-structure | M09 分卷结构 |
| 规划 | engine.character-state | M10 人物状态机 |
| 规划 | engine.foreshadowing | M11 伏笔系统 |
| 规划 | engine.chapter-spec | M12 章节规格 |
| 生成 | engine.chapter-generation | M13 章节内容生成 |
| 生成 | engine.quality-review | M14 质量审核 |

## 响应示例

```json
{
  "success": true,
  "data": [
    {
      "engineId": "engine.chapter-generation",
      "engineName": "M13 章节生成引擎",
      "category": "generation",
      "version": "1.0.0",
      "description": "基于章节规格生成完整章节内容"
    }
  ],
  "requestId": "trace_xyz789"
}
```
    """,
)
async def list_engines():
    """获取所有可用引擎列表。"""
    registry = get_registry()
    engines = registry.list_engines()

    # 转换元数据格式以匹配 API 响应
    formatted_engines = []
    for engine in engines:
        formatted_engines.append({
            "id": engine.get("engine_id"),
            "name": engine.get("engine_name"),
            "version": engine.get("engine_version"),
            "description": engine.get("engine_description"),
            "category": engine.get("category"),
            "dependencies": engine.get("dependencies", []),
            "defaultModel": engine.get("default_model"),
            "defaultTemperature": engine.get("default_temperature"),
            "defaultMaxTokens": engine.get("default_max_tokens"),
        })

    return ApiResponse(data=formatted_engines)


@router.get(
    "/{engine_id}",
    response_model=ApiResponse[dict],
    summary="获取引擎详细信息",
    description="""
获取指定引擎的详细元信息。

## 路径参数

| 参数 | 类型 | 描述 |
|------|------|------|
| engine_id | string | 引擎 ID，如 `engine.chapter-generation` |

## 响应示例

```json
{
  "success": true,
  "data": {
    "engineId": "engine.chapter-generation",
    "engineName": "M13 章节生成引擎",
    "engineVersion": "1.0.0",
    "engineDescription": "基于章节规格生成完整章节内容",
    "category": "generation",
    "dependencies": ["engine.chapter-spec", "engine.character-state"],
    "defaultModel": "qwen-plus",
    "defaultTemperature": 0.7,
    "defaultMaxTokens": 4096
  },
  "requestId": "trace_xyz789"
}
```

## 错误响应

- `404`: 引擎不存在
    """,
    responses={
        200: {"description": "成功获取引擎信息"},
        404: {"description": "引擎不存在"},
    },
)
async def get_engine_info(engine_id: str):
    """获取引擎详细信息。"""
    registry = get_registry()
    info = registry.get_metadata(engine_id)
    if not info:
        raise AppException(
            code=ErrorCode.ENGINE_NOT_FOUND,
            message=f"引擎不存在: {engine_id}",
        )
    return ApiResponse(data=info)


@router.post(
    "/projects/{project_id}/engines/{engine_id}/execute",
    summary="执行引擎（项目路由）",
    description="""
执行指定引擎进行内容生成（项目路由版本）。

## 路径参数

| 参数 | 类型 | 描述 |
|------|------|------|
| project_id | string | 项目 ID |
| engine_id | string | 引擎 ID |

## 请求示例

```json
{
  "taskType": "generate",
  "input": {
    "chapterNumber": 1,
    "targetWordCount": 3000,
    "plotRequirements": ["主角登场", "冲突引入"]
  },
  "modelConfig": {
    "model": "qwen-plus",
    "temperature": 0.7,
    "maxTokens": 4096
  }
}
```

## 响应示例

```json
{
  "success": true,
  "data": {
    "taskId": "task_abc123",
    "engineId": "engine.chapter-generation",
    "status": "submitted"
  },
  "requestId": "trace_xyz789"
}
```

## 错误响应

- `400`: 依赖引擎未执行
- `404`: 项目或引擎不存在
    """,
    responses={
        200: {"description": "引擎任务已提交"},
        400: {"description": "依赖条件不满足"},
        401: {"description": "未授权"},
        404: {"description": "项目或引擎不存在"},
    },
)
async def execute_engine_project(
    project_id: str,
    engine_id: str,
    request: EngineExecuteRequest,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """执行引擎（项目路由版本）。"""
    import uuid
    from datetime import datetime

    service = EngineService(db)
    task_id = await service.execute(project_id, engine_id, request)

    # 使用统一的响应结构（camelCase）
    trace_id = request.trace_id or task_id
    return ApiResponse(
        data={
            "taskId": task_id,
            "engineId": engine_id,
            "status": "submitted",
            "traceId": trace_id,
            "submittedAt": datetime.utcnow().isoformat(),
        },
        request_id=trace_id,
    )


@router.post(
    "/{engine_id}/execute",
    response_model=ApiResponse[dict],
    summary="执行引擎（统一接口）",
    description="""
执行指定引擎进行内容生成（统一接口，符合 API 规范）。

## 路径参数

| 参数 | 类型 | 描述 |
|------|------|------|
| engine_id | string | 引擎 ID |

## 请求体参数

| 参数 | 类型 | 必需 | 描述 |
|------|------|------|------|
| projectId | string | 是 | 项目 ID |
| taskType | string | 否 | 任务类型 |
| input | object | 否 | 输入数据 |
| modelConfig | object | 否 | 模型配置 |

## 请求示例

```json
{
  "projectId": "proj_abc123",
  "taskType": "generate",
  "input": {
    "chapterNumber": 1,
    "targetWordCount": 3000,
    "plotRequirements": ["主角登场", "冲突引入"]
  },
  "modelConfig": {
    "model": "qwen-plus",
    "temperature": 0.7,
    "maxTokens": 4096
  }
}
```

## 响应结构（符合统一规范）

```json
{
  "success": true,
  "data": {
    "taskId": "task_abc123",
    "engineId": "engine.chapter-generation",
    "status": "submitted",
    "traceId": "trace_xyz789",
    "submittedAt": "2024-01-15T10:30:00Z"
  },
  "requestId": "trace_xyz789"
}
```

## 错误响应

- `400`: 依赖引擎未执行或请求参数无效
- `404`: 项目或引擎不存在
    """,
    responses={
        200: {"description": "引擎任务已提交"},
        400: {"description": "依赖条件不满足或参数无效"},
        401: {"description": "未授权"},
        404: {"description": "项目或引擎不存在"},
    },
)
async def execute_engine(
    engine_id: str,
    request: EngineExecuteRequest,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """执行引擎（统一接口版本）。"""
    # 从请求体顶层获取 project_id（符合统一API规范）
    project_id = request.project_id
    if not project_id:
        raise AppException(
            code=ErrorCode.ENGINE_INVALID_INPUT,
            message="请求中缺少 projectId 参数",
        )

    # 使用请求中的 taskId（如果提供），否则生成新的
    import uuid
    task_id = request.task_id or str(uuid.uuid4())

    # 使用请求中的 traceId（如果提供）
    trace_id = request.trace_id or task_id

    service = EngineService(db)

    # 将请求参数传递给服务层（包括重试策略、优先级等）
    # 注意：实际执行时服务层需要处理这些额外参数
    await service.execute(project_id, engine_id, request)

    # 返回符合统一规范的响应结构：ApiResponse
    from datetime import datetime
    return ApiResponse(
        data={
            "taskId": task_id,
            "engineId": engine_id,
            "status": "submitted",
            "traceId": trace_id,
            "submittedAt": datetime.utcnow().isoformat(),
        },
        request_id=trace_id,
    )


@router.get(
    "/projects/{project_id}/summary",
    response_model=ApiResponse[EnginesSummaryResponse],
    summary="获取项目引擎状态摘要",
    description="""
获取项目中所有引擎的最新执行状态。

## 路径参数

| 参数 | 类型 | 描述 |
|------|------|------|
| project_id | string | 项目 ID |

## 响应示例

```json
{
  "success": true,
  "data": {
    "projectId": "proj_abc123",
    "totalEngines": 14,
    "engines": [
      {
        "engineId": "engine.chapter-generation",
        "status": "success",
        "lastExecuted": "2024-01-15T10:30:00Z",
        "lastSuccess": true,
        "durationMs": 45230,
        "totalTokens": 8500
      }
    ]
  },
  "requestId": "trace_xyz789"
}
```
    """,
)
async def get_engines_summary(
    project_id: str,
    db: AsyncSession = Depends(get_db),
):
    """获取项目所有引擎的最新状态。"""
    service = EngineService(db)
    summary = await service.get_summary(project_id)
    return ApiResponse(data=summary)


@router.get(
    "/{engine_id}/stream",
    summary="流式执行引擎（SSE）",
    description="""
流式执行指定引擎并实时推送进度（Server-Sent Events）。

## 路径参数

| 参数 | 类型 | 描述 |
|------|------|------|
| engine_id | string | 引擎 ID |

## 查询参数

| 参数 | 类型 | 必需 | 描述 |
|------|------|------|------|
| projectId | string | 是 | 项目 ID |
| taskType | string | 否 | 任务类型 |

## SSE 事件格式

```
event: progress
data: {"stage": "prompt_building", "progress": 25}

event: progress
data: {"stage": "llm_generating", "progress": 50}

event: progress
data: {"stage": "parsing_output", "progress": 75}

event: complete
data: {"taskId": "task_abc123", "status": "success", "output": {...}}
```
    """,
)
async def stream_engine(
    engine_id: str,
    project_id: str,
    task_type: str = "generate",
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """流式执行引擎（SSE 接口）。"""
    from fastapi.responses import StreamingResponse
    import json
    import asyncio
    import uuid

    async def event_generator():
        """生成 SSE 事件流，并执行真实引擎。"""
        from src.services.engine_service import EngineService
        from src.schemas.engine import EngineExecuteRequest
        from src.models.engine_trace import EngineTrace
        from sqlalchemy import select

        task_id = str(uuid.uuid4())
        trace_id = str(uuid.uuid4())

        # 发送开始事件
        yield f"event: start\ndata: {json.dumps({'taskId': task_id, 'engineId': engine_id, 'traceId': trace_id})}\n\n"

        # 创建执行请求
        request = EngineExecuteRequest(
            project_id=project_id,
            task_id=task_id,
            engine_id=engine_id,
            task_type=task_type,
            input={},
            trace_id=trace_id,
        )

        # 发送进度事件 - 提交中
        yield f"event: progress\ndata: {json.dumps({'stage': 'submitting', 'progress': 10, 'message': '正在提交任务'})}\n\n"

        service = EngineService(db)

        # 提交任务
        await service.execute(project_id, engine_id, request)

        # 发送进度事件 - 已提交
        yield f"event: progress\ndata: {json.dumps({'stage': 'submitted', 'progress': 20, 'message': '任务已提交'})}\n\n"

        # 轮询任务状态
        max_wait = 300  # 最多等待 5 分钟
        poll_interval = 0.5  # 轮询间隔
        elapsed = 0

        while elapsed < max_wait:
            # 查询任务状态
            result = await db.execute(
                select(EngineTrace).where(EngineTrace.task_id == task_id)
            )
            trace = await result.scalar_one_or_none()

            if not trace:
                yield f"event: error\ndata: {json.dumps({'message': '任务未找到'})}\n\n"
                return

            # 根据状态发送进度
            if trace.status == "running":
                progress = min(20 + int((elapsed / 60) * 50), 70)  # 20-70%
                yield f"event: progress\ndata: {json.dumps({'stage': 'executing', 'progress': progress, 'message': '引擎执行中'})}\n\n"
            elif trace.status == "success":
                yield f"event: progress\ndata: {json.dumps({'stage': 'completed', 'progress': 90, 'message': '执行完成'})}\n\n"
                # 发送完成事件
                yield f"event: complete\ndata: {json.dumps({'taskId': task_id, 'status': 'success', 'traceId': trace_id, 'output': trace.output_data, 'progress': 100})}\n\n"
                return
            elif trace.status == "error":
                yield f"event: error\ndata: {json.dumps({'taskId': task_id, 'status': 'error', 'message': trace.error_message or '执行失败'})}\n\n"
                return
            elif trace.status == "cancelled":
                yield f"event: error\ndata: {json.dumps({'taskId': task_id, 'status': 'cancelled', 'message': '任务已取消'})}\n\n"
                return

            await asyncio.sleep(poll_interval)
            elapsed += poll_interval

        # 超时
        yield f"event: error\ndata: {json.dumps({'message': '执行超时'})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",  # 禁用 Nginx 缓冲
        },
    )


@router.get(
    "/projects/{project_id}/engines/{engine_id}/stream",
    summary="流式执行引擎（SSE，项目路由）",
    description="""
流式执行指定引擎并实时推送进度（Server-Sent Events，项目路由版本）。

## 路径参数

| 参数 | 类型 | 描述 |
|------|------|------|
| project_id | string | 项目 ID |
| engine_id | string | 引擎 ID |

## SSE 事件格式

```
event: progress
data: {"stage": "prompt_building", "progress": 25, "message": "正在构建提示词"}

event: complete
data: {"taskId": "task_abc123", "status": "success", "output": {...}}
```
    """,
)
async def stream_engine_project(
    project_id: str,
    engine_id: str,
    task_type: str = "generate",
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """流式执行引擎（SSE 接口，项目路由版本）。"""
    # 复用流式逻辑
    return await stream_engine(
        engine_id=engine_id,
        project_id=project_id,
        task_type=task_type,
        db=db,
        user=user,
    )


# ============================================================================
# Prompt 获取 API（用于一键生成预览功能）
# ============================================================================

@router.get(
    "/projects/{project_id}/engines/{engine_id}/prompt",
    response_model=ApiResponse[dict],
    summary="获取引擎 Prompt 预览",
    description="""
获取指定引擎的 Prompt 模板和填充后的内容。

用于在预览面板中显示引擎将要使用的 Prompt。

## 路径参数

| 参数 | 类型 | 描述 |
|------|------|------|
| project_id | string | 项目 ID |
| engine_id | string | 引擎 ID |

## 响应示例

```json
{
  "success": true,
  "data": {
    "engineId": "engine.chapter-generation",
    "engineName": "M13 章节生成引擎",
    "templateName": "generation/m13_chapter_generation.jinja2",
    "templateContent": "...",
    "systemPrompt": "...",
    "contextPrompt": "...",
    "taskPrompt": "...",
    "variables": {
      "chapter_number": 1,
      "target_word_count": 3000
    }
  }
}
```
    """,
)
async def get_engine_prompt(
    project_id: str,
    engine_id: str,
    chapter_number: int | None = None,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """获取引擎 Prompt 预览。"""
    from src.models.project import Project
    from src.models.engine_trace import EngineTrace
    from src.prompts import get_prompt_builder
    from src.engines import get_registry
    from sqlalchemy import select
    from pathlib import Path

    # 验证项目存在
    result = await db.execute(
        select(Project).where(Project.id == project_id)
    )
    project = await result.scalar_one_or_none()

    if not project:
        raise AppException(
            code=ErrorCode.PROJECT_NOT_FOUND,
            message="项目不存在",
        )

    # 获取引擎
    registry = get_registry()
    engine_class = registry.get_engine_class(engine_id)

    if not engine_class:
        raise AppException(
            code=ErrorCode.ENGINE_NOT_FOUND,
            message=f"引擎不存在: {engine_id}",
        )

    # 获取引擎元信息
    engine_metadata = registry.get_metadata(engine_id)

    # 获取模板名称
    template_name = getattr(engine_class, "template_name", None)
    if not template_name:
        # 尝试从元信息获取
        template_name = engine_metadata.get("template_name") if engine_metadata else None

    # 获取模板内容
    template_content = None
    prompt_builder = get_prompt_builder()

    if template_name:
        try:
            template_path = Path(prompt_builder.template_dir) / template_name
            if template_path.exists():
                template_content = template_path.read_text(encoding="utf-8")
        except Exception as e:
            logger.warning(f"读取模板文件失败: {e}")

    # 获取最近一次执行的 trace（包含实际使用的 Prompt）
    trace_result = await db.execute(
        select(EngineTrace)
        .where(
            EngineTrace.project_id == project_id,
            EngineTrace.engine_id == engine_id,
        )
        .order_by(EngineTrace.created_at.desc())
        .limit(1)
    )
    last_trace = await trace_result.scalar_one_or_none()

    # 构建变量预览
    variables = {
        "project_name": project.name,
        "project_id": project_id,
    }

    if chapter_number:
        variables["chapter_number"] = chapter_number

    # 如果有历史执行记录，添加更多上下文
    if last_trace and last_trace.input_data:
        variables.update(last_trace.input_data)

    return ApiResponse(
        data={
            "engineId": engine_id,
            "engineName": engine_metadata.get("engine_name") if engine_metadata else engine_id,
            "templateName": template_name,
            "templateContent": template_content,
            "lastExecutedAt": last_trace.created_at.isoformat() if last_trace else None,
            "variables": variables,
            "lastInputData": last_trace.input_data if last_trace else None,
            "lastOutputData": last_trace.output_data if last_trace else None,
        }
    )
