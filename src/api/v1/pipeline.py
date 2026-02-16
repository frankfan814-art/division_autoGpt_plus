"""流水线 API 路由。"""

import logging
from typing import Any

from fastapi import APIRouter, Depends, BackgroundTasks, Query
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel

from src.api.dependencies import get_db, require_auth_any
from src.schemas.base import ApiResponse, PaginatedResponse
from src.schemas.pipeline import FullPipelineRequest, FullPipelineStatus, EngineProgress
from src.services.pipeline import (
    generate_chapter_pipeline,
    batch_generate_chapters,
    GenerationPipeline,
)
from src.core.exceptions import ErrorCode, EngineExecutionException, AppException, BadRequestException
from src.db.session import SessionLocal

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/pipeline", tags=["pipeline"])


class ChapterGenerationRequest(BaseModel):
    """单章节生成请求。"""

    chapter_number: int
    context: dict[str, Any] | None = None
    config: dict[str, Any] | None = None
    include_quality: bool | None = None


class BatchGenerationRequest(BaseModel):
    """批量生成请求。"""

    start_chapter: int
    end_chapter: int
    context: dict[str, Any] | None = None
    config: dict[str, Any] | None = None
    include_quality: bool | None = None


@router.post("/chapters/generate")
async def generate_chapter(
    data: ChapterGenerationRequest,
    project_id: str,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_auth_any),
):
    """
    生成单个章节（M12→M13→M14→M10 流水线）。

    Args:
        data: 生成请求
        project_id: 项目 ID
        background_tasks: 后台任务
        db: 数据库会话
        current_user: 当前用户

    Returns:
        生成结果
    """
    # 异步执行
    async def _execute():
        try:
            result = await generate_chapter_pipeline(
                db=db,
                project_id=project_id,
                chapter_number=data.chapter_number,
                context=data.context,
                config=data.config,
                include_quality=bool(data.include_quality) if data.include_quality is not None else True,
            )
            return result
        except EngineExecutionException as e:
            logger.error(f"引擎执行失败: {e.details}")
            # EngineExecutionException 已经是 AppException 的子类，直接重新抛出
            raise

    # 对于单章节，可以同步返回
    result = await _execute()
    return ApiResponse(data=result)


@router.post("/chapters/batch-generate")
async def batch_generate(
    data: BatchGenerationRequest,
    project_id: str,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_auth_any),
):
    """
    批量生成章节。

    Args:
        data: 批量生成请求
        project_id: 项目 ID
        background_tasks: 后台任务
        db: 数据库会话
        current_user: 当前用户

    Returns:
        批量生成任务信息
    """
    # 验证章节范围
    if data.end_chapter < data.start_chapter:
        raise BadRequestException(
            message="结束章节号不能小于起始章节号",
        )

    chapter_count = data.end_chapter - data.start_chapter + 1
    if chapter_count > 50:
        raise BadRequestException(
            message="单次批量生成不能超过50章",
        )

    # 后台执行
    task_id = f"batch_{project_id}_{data.start_chapter}_{data.end_chapter}"

    async def _execute():
        # 在后台任务中创建新的数据库会话
        # FastAPI 的 BackgroundTasks 在请求结束后执行，此时请求的 db 会话可能已关闭
        async with SessionLocal() as new_db:
            results = await batch_generate_chapters(
                db=new_db,
                project_id=project_id,
                start_chapter=data.start_chapter,
                end_chapter=data.end_chapter,
                context=data.context,
                config=data.config,
                include_quality=bool(data.include_quality) if data.include_quality is not None else True,
            )
            # 批量生成结果已在 batch_generate_chapters 函数中保存到数据库

    background_tasks.add_task(_execute)

    return ApiResponse(
        data={
            "task_id": task_id,
            "message": f"已提交批量生成任务: 第{data.start_chapter}-{data.end_chapter}章",
            "chapter_count": chapter_count,
            "status": "pending",
        }
    )


@router.get("/projects/{project_id}/status")
async def get_pipeline_status(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_auth_any),
):
    """
    获取项目流水线状态。

    Args:
        project_id: 项目 ID
        db: 数据库会话
        current_user: 当前用户

    Returns:
        流水线状态
    """
    from src.models.project import Project
    from sqlalchemy import select

    result = await db.execute(
        select(Project).where(Project.id == project_id)
    )
    project = await result.scalar_one_or_none()

    if not project:
        raise AppException(
            code=ErrorCode.PROJECT_NOT_FOUND,
            message="项目不存在",
        )

    # 获取引擎状态
    engine_status = project.engine_status or {}

    # 统计各引擎完成情况
    completed_engines = [
        engine_id
        for engine_id, status in engine_status.items()
        if status.get("status") == "completed"
    ]

    return ApiResponse(
        data={
            "project_id": project_id,
            "project_status": project.status,
            "completion_percentage": project.completion_percentage,
            "actual_chapters": project.actual_chapters,
            "actual_words": project.actual_words,
            "engine_status": engine_status,
            "completed_engines": completed_engines,
            "total_engines": len(engine_status),
        }
    )


@router.get("/batch/{task_id}", response_model=ApiResponse[dict])
async def get_batch_task_status(
    task_id: str,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_auth_any),
):
    """
    获取批量生成任务状态。

    Args:
        task_id: 批量任务 ID
        db: 数据库会话
        current_user: 当前用户

    Returns:
        批量任务状态和进度
    """
    from src.models.batch_task import BatchGenerationTask
    from src.models.chapter import Chapter
    from sqlalchemy import select, func

    result = await db.execute(
        select(BatchGenerationTask).where(BatchGenerationTask.id == task_id)
    )
    batch_task = await result.scalar_one_or_none()

    if not batch_task:
        raise AppException(
            code=ErrorCode.NOT_FOUND,
            message="批量任务不存在",
        )

    # 获取该任务的章节生成进度
    chapters_result = await db.execute(
        select(func.count(Chapter.id)).where(
            Chapter.project_id == batch_task.project_id,
            Chapter.chapter_number >= batch_task.start_chapter,
            Chapter.chapter_number <= batch_task.end_chapter,
        )
    )
    completed_chapters = await chapters_result.scalar_one() or 0
    total_chapters = batch_task.end_chapter - batch_task.start_chapter + 1
    progress_percentage = (completed_chapters / total_chapters) * 100 if total_chapters > 0 else 0

    return ApiResponse(
        data={
            "taskId": batch_task.id,
            "projectId": batch_task.project_id,
            "status": batch_task.status,
            "startChapter": batch_task.start_chapter,
            "endChapter": batch_task.end_chapter,
            "totalChapters": total_chapters,
            "completedChapters": completed_chapters,
            "progressPercentage": round(progress_percentage, 2),
            "createdAt": batch_task.created_at.isoformat() if batch_task.created_at else None,
            "updatedAt": batch_task.updated_at.isoformat() if batch_task.updated_at else None,
            "error": batch_task.error_message,
        }
    )


@router.get("/projects/{project_id}/batch-tasks", response_model=PaginatedResponse[dict])
async def list_batch_tasks(
    project_id: str,
    status: str | None = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_auth_any),
):
    """
    获取项目的批量生成任务列表。

    Args:
        project_id: 项目 ID
        status: 状态过滤（可选）
        page: 页码
        page_size: 每页数量
        db: 数据库会话
        current_user: 当前用户

    Returns:
        批量任务列表
    """
    from src.models.batch_task import BatchGenerationTask
    from sqlalchemy import select, func

    # 构建查询
    query = select(BatchGenerationTask).where(BatchGenerationTask.project_id == project_id)
    if status:
        query = query.where(BatchGenerationTask.status == status)

    # 获取总数
    count_result = await db.execute(
        select(func.count()).select_from(query.subquery())
    )
    total = await count_result.scalar_one() or 0

    # 获取分页数据
    skip = (page - 1) * page_size
    query = query.order_by(BatchGenerationTask.created_at.desc()).offset(skip).limit(page_size)
    result = await db.execute(query)
    scalars_result = await result.scalars()

    batch_tasks = await scalars_result.all()

    items = [
        {
            "id": task.id,
            "projectId": task.project_id,
            "status": task.status,
            "startChapter": task.start_chapter,
            "endChapter": task.end_chapter,
            "totalChapters": task.end_chapter - task.start_chapter + 1,
            "createdAt": task.created_at.isoformat() if task.created_at else None,
            "updatedAt": task.updated_at.isoformat() if task.updated_at else None,
            "errorMessage": task.error_message,
        }
        for task in batch_tasks
    ]

    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
    )


# ============================================================================
# 一键生成 API
# ============================================================================

@router.post("/projects/{project_id}/full", response_model=ApiResponse[dict])
async def start_full_pipeline(
    project_id: str,
    data: FullPipelineRequest | None = None,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_auth_any),
):
    """
    启动完整流水线 (M01→M14)。

    一键执行所有引擎，生成全部目标章节。

    Args:
        project_id: 项目 ID
        data: 请求参数（可选）
        db: 数据库会话
        current_user: 当前用户

    Returns:
        任务信息
    """
    import json
    from src.models.project import Project
    from src.db.redis import get_redis
    from sqlalchemy import select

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

    # 检查是否已有流水线在运行（直接从 Redis 查询）
    redis = await get_redis()
    key = f"pipeline:status:{project_id}"
    status_json = await redis.get(key)

    if status_json:
        current_status = json.loads(status_json)
        if current_status.get("status") == "running":
            raise BadRequestException(
                message="已有生成任务在运行中，请等待完成或取消后再试",
            )

    # 启动 Celery 任务
    from src.tasks.celery_app import run_full_pipeline

    task = run_full_pipeline.delay(
        project_id=project_id,
        start_from_engine=data.start_from_engine if data else None,
        target_chapters=data.target_chapters if data else None,
    )

    return ApiResponse(
        data={
            "taskId": task.id,
            "projectId": project_id,
            "status": "started",
            "message": "已启动完整流水线生成任务",
        }
    )


@router.get("/projects/{project_id}/full/status", response_model=ApiResponse[FullPipelineStatus])
async def get_full_pipeline_status(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_auth_any),
):
    """
    获取完整流水线状态。

    Args:
        project_id: 项目 ID
        db: 数据库会话
        current_user: 当前用户

    Returns:
        流水线状态
    """
    import json
    from src.models.project import Project
    from src.db.redis import get_redis
    from sqlalchemy import select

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

    # 直接从 Redis 获取状态
    redis = await get_redis()
    key = f"pipeline:status:{project_id}"
    status_json = await redis.get(key)

    if not status_json:
        # 返回空闲状态
        return ApiResponse(
            data=FullPipelineStatus(
                projectId=project_id,
                status="idle",
                currentPhase="",
                currentEngine=None,
                engines=[],
                chaptersTotal=project.target_chapters or 0,
                chaptersCompleted=project.actual_chapters or 0,
            )
        )

    status_data = json.loads(status_json)

    # 转换为 Pydantic 模型
    engines = [
        EngineProgress(
            engineId=e.get("engineId", ""),
            engineName=e.get("engineName"),
            status=e.get("status", "pending"),
            startedAt=e.get("startedAt"),
            completedAt=e.get("completedAt"),
            error=e.get("error"),
        )
        for e in status_data.get("engines", [])
    ]

    return ApiResponse(
        data=FullPipelineStatus(
            projectId=status_data.get("projectId", project_id),
            status=status_data.get("status", "idle"),
            currentPhase=status_data.get("currentPhase", ""),
            currentEngine=status_data.get("currentEngine"),
            engines=engines,
            chaptersTotal=status_data.get("chaptersTotal", project.target_chapters or 0),
            chaptersCompleted=status_data.get("chaptersCompleted", project.actual_chapters or 0),
            startedAt=status_data.get("startedAt"),
            completedAt=status_data.get("completedAt"),
            error=status_data.get("error"),
        )
    )


@router.post("/projects/{project_id}/full/cancel", response_model=ApiResponse[dict])
async def cancel_full_pipeline(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_auth_any),
):
    """
    取消完整流水线。

    Args:
        project_id: 项目 ID
        db: 数据库会话
        current_user: 当前用户

    Returns:
        取消结果
    """
    from src.models.project import Project
    from sqlalchemy import select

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

    # 直接更新 Redis 状态为 cancelled
    import json
    from datetime import datetime
    from src.db.redis import get_redis

    redis = await get_redis()
    key = f"pipeline:status:{project_id}"

    status_data = {
        "projectId": project_id,
        "status": "cancelled",
        "currentPhase": "",
        "currentEngine": None,
        "engines": [],
        "chaptersTotal": project.target_chapters or 0,
        "chaptersCompleted": project.actual_chapters or 0,
        "completedAt": datetime.now().isoformat(),
        "error": "用户取消",
    }

    await redis.set(key, json.dumps(status_data, ensure_ascii=False))
    await redis.expire(key, 7 * 24 * 60 * 60)

    return ApiResponse(
        data={
            "projectId": project_id,
            "status": "cancelled",
            "message": "已取消生成任务",
        }
    )
