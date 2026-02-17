"""任务管理相关 API 路由。

提供任务的查询、重试、取消和日志功能。
"""

import logging
from datetime import datetime, timedelta
from typing import Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from src.api.dependencies import get_db, get_current_user
from src.schemas.base import ApiResponse, PaginatedResponse
from src.schemas.engine import TaskDetailResponse, TaskLogResponse
from src.core.exceptions import AppException, ErrorCode, NotFoundException
from src.models.engine_trace import EngineTrace
from src.config import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/tasks", tags=["tasks"])

# 导出队列路由供主路由使用
__all__ = ["router", "queue_router"]


@router.get(
    "/{task_id}",
    response_model=ApiResponse[dict],
    summary="查询任务状态",
    description="""
查询指定任务的执行状态和结果。

## 路径参数

| 参数 | 类型 | 描述 |
|------|------|------|
| task_id | string | 任务 ID |

## 响应示例

```json
{
  "success": true,
  "data": {
    "taskId": "task_abc123",
    "status": "success",
    "engineId": "engine.chapter-generation",
    "projectId": "proj_xyz789",
    "createdAt": "2024-01-15T10:30:00Z",
    "updatedAt": "2024-01-15T10:31:00Z",
    "durationMs": 45230,
    "output": {
      "chapter": {
        "title": "初入仙门",
        "content": "..."
      }
    },
    "metrics": {
      "promptTokens": 3500,
      "completionTokens": 5000,
      "totalTokens": 8500
    }
  },
  "requestId": "trace_xyz789"
}
```

## 错误响应

- `404`: 任务不存在
    """,
    responses={
        200: {"description": "成功获取任务状态"},
        404: {"description": "任务不存在"},
    },
)
async def get_task(
    task_id: str,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """查询任务状态。"""
    result = await db.execute(
        select(EngineTrace)
        .where(EngineTrace.task_id == task_id)
        .order_by(EngineTrace.created_at.desc())
    )
    trace = await result.scalar_one_or_none()

    if not trace:
        raise NotFoundException(resource="任务")

    return ApiResponse(
        data={
            "taskId": trace.task_id,
            "status": trace.status,
            "engineId": trace.engine_id,
            "projectId": trace.project_id,
            "createdAt": trace.created_at.isoformat() if trace.created_at else None,
            "updatedAt": trace.updated_at.isoformat() if trace.updated_at else None,
            "durationMs": trace.duration_ms,
            "output": trace.output_data,
            "error": trace.error_message,
            "metrics": {
                "promptTokens": trace.prompt_tokens,
                "completionTokens": trace.completion_tokens,
                "totalTokens": trace.total_tokens,
                "model": trace.llm_model,
            },
        }
    )


@router.post(
    "/{task_id}/retry",
    response_model=ApiResponse[dict],
    summary="重试任务",
    description="""
重新执行失败的任务。

## 路径参数

| 参数 | 类型 | 描述 |
|------|------|------|
| task_id | string | 原 任务 ID |

## 响应示例

```json
{
  "success": true,
  "data": {
    "taskId": "task_def456",
    "originalTaskId": "task_abc123",
    "status": "submitted",
    "retriedAt": "2024-01-15T10:32:00Z"
  },
  "requestId": "trace_xyz789"
}
```

## 错误响应

- `404`: 原任务不存在
- `400`: 任务状态不允许重试（只有失败的任务可以重试）
    """,
    responses={
        200: {"description": "任务已重新提交"},
        400: {"description": "任务状态不允许重试"},
        404: {"description": "原任务不存在"},
    },
)
async def retry_task(
    task_id: str,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """重试失败的任务。"""
    result = await db.execute(
        select(EngineTrace).where(EngineTrace.task_id == task_id)
    )
    original_trace = await result.scalar_one_or_none()

    if not original_trace:
        raise NotFoundException(resource="任务")

    if original_trace.status != "error":
        raise AppException(
            code=ErrorCode.INVALID_STATE,
            message=f"任务状态为 {original_trace.status}，只有失败的任务可以重试",
        )

    # 使用 EngineService 重新执行任务
    from src.services.engine_service import EngineService
    from src.schemas.engine import EngineExecuteRequest
    import uuid
    from datetime import datetime

    service = EngineService(db)

    # 创建新的执行请求（复用原始输入）
    new_task_id = f"{task_id}_retry_{uuid.uuid4().hex[:8]}"
    request = EngineExecuteRequest(
        project_id=original_trace.project_id,
        task_id=new_task_id,
        engine_id=original_trace.engine_id,
        task_type="retry",
        input=original_trace.input_data or {},
        trace_id=str(uuid.uuid4()),  # 新的 trace ID
    )

    # 执行重试
    await service.execute(original_trace.project_id, original_trace.engine_id, request)

    logger.info(f"重试任务: original_task_id={task_id}, new_task_id={new_task_id}")

    return ApiResponse(
        data={
            "taskId": new_task_id,
            "originalTaskId": task_id,
            "status": "submitted",
            "retriedAt": datetime.utcnow().isoformat(),
        }
    )


@router.post(
    "/{task_id}/cancel",
    response_model=ApiResponse[dict],
    summary="取消任务",
    description="""
取消正在执行或等待中的任务。

## 路径参数

| 参数 | 类型 | 描述 |
|------|------|------|
| task_id | string | 任务 ID |

## 响应示例

```json
{
  "success": true,
  "data": {
    "taskId": "task_abc123",
    "status": "cancelled",
    "cancelledAt": "2024-01-15T10:33:00Z"
  },
  "requestId": "trace_xyz789"
}
```

## 错误响应

- `404`: 任务不存在
- `400`: 任务状态不允许取消（已完成或失败的任务不能取消）
    """,
    responses={
        200: {"description": "任务已取消"},
        400: {"description": "任务状态不允许取消"},
        404: {"description": "任务不存在"},
    },
)
async def cancel_task(
    task_id: str,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """取消正在执行或等待中的任务。"""
    result = await db.execute(
        select(EngineTrace).where(EngineTrace.task_id == task_id)
    )
    trace = await result.scalar_one_or_none()

    if not trace:
        raise NotFoundException(resource="任务")

    if trace.status in ("success", "error", "cancelled"):
        raise AppException(
            code=ErrorCode.INVALID_STATE,
            message=f"任务状态为 {trace.status}，不能取消",
        )

    # 更新任务状态为已取消
    from datetime import datetime

    trace.status = "cancelled"
    trace.updated_at = datetime.utcnow()

    # 联动 Celery 取消任务
    try:
        from src.tasks.celery_app import celery_app
        # 撤销 Celery 任务（terminate=True 强制终止正在运行的任务）
        celery_app.control.revoke(task_id, terminate=True, signal="SIGTERM")
        logger.info(f"已通知 Celery 终止任务: task_id={task_id}")
    except Exception as e:
        logger.warning(f"通知 Celery 取消任务失败（任务可能已完成或不存在）: {e}")

    await db.commit()

    return ApiResponse(
        data={
            "taskId": task_id,
            "status": "cancelled",
            "cancelledAt": datetime.utcnow().isoformat(),
        }
    )


@router.get(
    "/{task_id}/logs",
    response_model=ApiResponse[list],
    summary="获取任务日志",
    description="""
获取任务执行过程中的日志信息。

## 路径参数

| 参数 | 类型 | 描述 |
|------|------|------|
| task_id | string | 任务 ID |

## 查询参数

| 参数 | 类型 | 必填 | 默认值 | 描述 |
|------|------|------|--------|------|
| level | string | 否 | - | 日志级别过滤 |
| limit | integer | 否 | 100 | 返回日志数量限制 |

## 响应示例

```json
{
  "success": true,
  "data": [
    {
      "timestamp": "2024-01-15T10:30:00Z",
      "level": "INFO",
      "message": "开始执行引擎",
      "engineId": "engine.chapter-generation"
    },
    {
      "timestamp": "2024-01-15T10:30:05Z",
      "level": "INFO",
      "message": "Prompt 构建完成",
      "engineId": "engine.chapter-generation"
    }
  ],
  "requestId": "trace_xyz789"
}
```

## 错误响应

- `404`: 任务不存在
    """,
    responses={
        200: {"description": "成功获取任务日志"},
        404: {"description": "任务不存在"},
    },
)
async def get_task_logs(
    task_id: str,
    level: str | None = None,
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """获取任务执行日志。"""
    result = await db.execute(
        select(EngineTrace).where(EngineTrace.task_id == task_id)
    )
    trace = await result.scalar_one_or_none()

    if not trace:
        raise NotFoundException(resource="任务")

    # 构建基于真实 Trace 数据的日志列表
    logs = []
    current_timestamp = trace.created_at

    # 1. 任务创建日志
    logs.append({
        "timestamp": current_timestamp.isoformat() if current_timestamp else None,
        "level": "INFO",
        "message": f"任务提交: engineId={trace.engine_id}, taskId={trace.task_id}",
        "engineId": trace.engine_id,
        "stage": "task_submitted",
        "metadata": {
            "inputSize": len(str(trace.input_data)) if trace.input_data else 0,
        },
    })

    # 2. Prompt 构建日志（如果有 Prompt 三层数据）
    if trace.prompt_system or trace.prompt_context or trace.prompt_task:
        current_timestamp = _add_seconds(current_timestamp, 0.1)
        prompt_size = sum([
            len(trace.prompt_system) if trace.prompt_system else 0,
            len(trace.prompt_context) if trace.prompt_context else 0,
            len(trace.prompt_task) if trace.prompt_task else 0,
        ])
        logs.append({
            "timestamp": current_timestamp.isoformat() if current_timestamp else None,
            "level": "INFO",
            "message": f"Prompt 构建完成: template={trace.template_name or 'default'}, size={prompt_size} chars",
            "engineId": trace.engine_id,
            "stage": "prompt_built",
            "metadata": {
                "templateName": trace.template_name,
                "promptSize": prompt_size,
                "hasSystemLayer": bool(trace.prompt_system),
                "hasContextLayer": bool(trace.prompt_context),
                "hasTaskLayer": bool(trace.prompt_task),
            },
        })

    # 3. 模型调用日志
    current_timestamp = _add_seconds(current_timestamp, 0.2)
    logs.append({
        "timestamp": current_timestamp.isoformat() if current_timestamp else None,
        "level": "INFO",
        "message": f"LLM 调用: model={trace.llm_model}",
        "engineId": trace.engine_id,
        "stage": "llm_call",
        "metadata": {
            "model": trace.llm_model,
            "modelConfig": trace.model_config,
        },
    })

    # 4. 根据状态生成最终日志
    if trace.status == "running":
        current_timestamp = trace.updated_at or current_timestamp
        logs.append({
            "timestamp": current_timestamp.isoformat() if current_timestamp else None,
            "level": "INFO",
            "message": "任务执行中",
            "engineId": trace.engine_id,
            "stage": "executing",
        })
    elif trace.status == "success":
        current_timestamp = trace.updated_at or current_timestamp
        logs.append({
            "timestamp": current_timestamp.isoformat() if current_timestamp else None,
            "level": "INFO",
            "message": f"任务执行成功 - tokens: {trace.total_tokens}, duration: {trace.duration_ms}ms",
            "engineId": trace.engine_id,
            "stage": "completed",
            "metadata": {
                "promptTokens": trace.prompt_tokens,
                "completionTokens": trace.completion_tokens,
                "totalTokens": trace.total_tokens,
                "durationMs": trace.duration_ms,
            },
        })
    elif trace.status == "error":
        current_timestamp = trace.updated_at or current_timestamp
        logs.append({
            "timestamp": current_timestamp.isoformat() if current_timestamp else None,
            "level": "ERROR",
            "message": f"任务执行失败: {trace.error_message or '未知错误'}",
            "engineId": trace.engine_id,
            "stage": "failed",
            "metadata": {
                "errorMessage": trace.error_message,
            },
        })
    elif trace.status == "cancelled":
        current_timestamp = trace.updated_at or current_timestamp
        logs.append({
            "timestamp": current_timestamp.isoformat() if current_timestamp else None,
            "level": "WARNING",
            "message": "任务已取消",
            "engineId": trace.engine_id,
            "stage": "cancelled",
        })

    # 5. 如果有重写次数，添加日志
    if trace.rewrite_count and trace.rewrite_count > 0:
        logs.append({
            "timestamp": (trace.updated_at or current_timestamp).isoformat(),
            "level": "INFO",
            "message": f"内容重写次数: {trace.rewrite_count}",
            "engineId": trace.engine_id,
            "stage": "rewrite",
        })

    # 6. 如果有父追踪 ID，添加日志（重试时）
    if trace.parent_trace_id:
        logs.append({
            "timestamp": trace.created_at.isoformat() if trace.created_at else None,
            "level": "INFO",
            "message": f"重试任务 - 父追踪ID: {trace.parent_trace_id}",
            "engineId": trace.engine_id,
            "stage": "retry",
        })

    # 按级别过滤
    if level:
        logs = [log for log in logs if log["level"] == level.upper()]

    return ApiResponse(data=logs[:limit])


def _add_seconds(dt: datetime, seconds: float) -> datetime:
    """为时间添加秒数（辅助函数）。"""
    if dt is None:
        return None
    return dt + timedelta(seconds=seconds)


@router.get(
    "",
    response_model=PaginatedResponse[dict],
    summary="获取任务列表",
    description="""
获取当前用户的任务列表，支持分页和过滤。

## 查询参数

| 参数 | 类型 | 必填 | 默认值 | 描述 |
|------|------|------|--------|------|
| project_id | string | 否 | - | 项目 ID 过滤 |
| engine_id | string | 否 | - | 引擎 ID 过滤 |
| status | string | 否 | - | 状态过滤 |
| skip | integer | 否 | 0 | 跳过的记录数 |
| limit | integer | 否 | 50 | 返回的记录数（最大 100）|

## 响应示例

```json
{
  "success": true,
  "items": [
    {
      "taskId": "task_abc123",
      "engineId": "engine.chapter-generation",
      "status": "success",
      "createdAt": "2024-01-15T10:30:00Z",
      "durationMs": 45230
    }
  ],
  "total": 1,
  "page": 1,
  "pageSize": 50
}
```
    """,
)
async def list_tasks(
    project_id: str | None = None,
    engine_id: str | None = None,
    status: str | None = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """获取任务列表。"""
    # 构建查询
    query = select(EngineTrace)

    if project_id:
        query = query.where(EngineTrace.project_id == project_id)
    if engine_id:
        query = query.where(EngineTrace.engine_id == engine_id)
    if status:
        query = query.where(EngineTrace.status == status)

    # 获取总数
    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = await total_result.scalar_one() or 0

    # 获取分页数据
    query = query.order_by(EngineTrace.created_at.desc()).offset(skip).limit(limit)
    result = await db.execute(query)
    scalars_result = await result.scalars()

    traces = await scalars_result.all()

    # 转换为响应格式
    items = [
        {
            "taskId": trace.task_id,
            "engineId": trace.engine_id,
            "status": trace.status,
            "createdAt": trace.created_at.isoformat() if trace.created_at else None,
            "durationMs": trace.duration_ms,
            "totalTokens": trace.total_tokens,
        }
        for trace in traces
    ]

    return PaginatedResponse(
        items=items,
        total=total,
        page=skip // limit + 1,
        page_size=limit,
    )


# 队列状态路由（单独路由，避免与任务列表冲突）
queue_router = APIRouter(prefix="/queue", tags=["queue"])


@queue_router.get(
    "",
    response_model=ApiResponse[dict],
    summary="获取队列状态",
    description="""
获取任务队列的当前状态。

## 响应示例

```json
{
  "success": true,
  "data": {
    "pending": 5,
    "running": 2,
    "completed": 100,
    "failed": 3,
    "cancelled": 1,
    "workers": {
      "active": 2,
      "total": 4
    },
    "queues": {
      "default": {
        "pending": 3,
        "running": 1
      },
      "priority": {
        "pending": 2,
        "running": 1
      }
    },
    "updatedAt": "2024-01-15T10:30:00Z"
  },
  "requestId": "trace_xyz789"
}
```
    """,
)
async def get_queue_status(
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """获取队列状态。"""
    from datetime import datetime

    # 从数据库获取任务状态统计
    pending_result = await db.execute(
        select(func.count(EngineTrace.id)).where(EngineTrace.status == "pending")
    )
    pending_count = await pending_result.scalar_one() or 0

    running_result = await db.execute(
        select(func.count(EngineTrace.id)).where(EngineTrace.status == "running")
    )
    running_count = await running_result.scalar_one() or 0

    success_result = await db.execute(
        select(func.count(EngineTrace.id)).where(EngineTrace.status == "success")
    )
    success_count = await success_result.scalar_one() or 0

    failed_result = await db.execute(
        select(func.count(EngineTrace.id)).where(EngineTrace.status == "error")
    )
    failed_count = await failed_result.scalar_one() or 0

    cancelled_result = await db.execute(
        select(func.count(EngineTrace.id)).where(EngineTrace.status == "cancelled")
    )
    cancelled_count = await cancelled_result.scalar_one() or 0

    # 尝试从 Redis 获取 Celery 队列信息
    queue_info = {"default": {"pending": 0, "running": 0}}
    try:
        from src.db.redis import get_redis_client

        redis_client = await get_redis_client()
        try:
            default_pending = await redis_client.llen("celery")
            queue_info["default"]["pending"] = default_pending or 0
        except Exception:
            pass
    except Exception:
        pass

    # 从 Celery 获取 worker 数量
    worker_count = settings.CELERY_WORKER_DEFAULT_COUNT
    try:
        from src.tasks.celery_app import celery_app

        # 使用 Celery inspect 获取活跃 worker
        inspect = celery_app.control.inspect(timeout=settings.CELERY_INSPECT_TIMEOUT)
        active_workers = inspect.active()
        if active_workers:
            worker_count = len(active_workers)
    except Exception as e:
        logger.debug(f"无法从 Celery 获取 worker 数量: {e}")
        # 使用默认值

    return ApiResponse(
        data={
            "pending": pending_count,
            "running": running_count,
            "completed": success_count,
            "failed": failed_count,
            "cancelled": cancelled_count,
            "workers": {
                "active": running_count,  # 简化：使用运行中的任务数
                "total": worker_count,  # 从 Celery 动态获取
            },
            "queues": queue_info,
            "updatedAt": datetime.utcnow().isoformat(),
        }
    )

