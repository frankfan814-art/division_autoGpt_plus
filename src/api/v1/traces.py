"""执行追踪相关 API 路由。"""

import logging
from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_db
from src.schemas.base import ApiResponse, PaginatedResponse
from src.schemas.engine import EngineTraceResponse
from src.services.engine_service import EngineService
from src.core.exceptions import ErrorCode, AppException

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/traces", tags=["traces"])


@router.get("/{trace_id}", response_model=ApiResponse[EngineTraceResponse])
async def get_trace(
    trace_id: str,
    db: AsyncSession = Depends(get_db),
):
    """获取单个执行 Trace 详情。"""
    service = EngineService(db)
    trace = await service.get_trace(trace_id)
    if not trace:
        raise AppException(
            code=ErrorCode.NOT_FOUND,
            message="执行记录不存在",
        )

    trace_payload = {
        "id": str(trace.id),
        "project_id": str(trace.project_id),
        "engine_id": trace.engine_id,
        "task_id": trace.task_id,
        "status": trace.status,
        "success": trace.status == "success",
        "error": {"message": trace.error_message} if trace.error_message else None,
        "input_data": trace.input_data,
        "output_data": trace.output_data,
        "error_message": trace.error_message,
        "llm_model": trace.llm_model,
        "prompt_tokens": trace.prompt_tokens,
        "completion_tokens": trace.completion_tokens,
        "total_tokens": trace.total_tokens,
        "duration_ms": trace.duration_ms,
        "raw_output": trace.raw_output,
        "created_at": trace.created_at,
    }

    return ApiResponse(
        data=EngineTraceResponse.model_validate(trace_payload)
    )


@router.get("/projects/{project_id}", response_model=PaginatedResponse[EngineTraceResponse])
async def list_project_traces(
    project_id: str,
    engine_id: str | None = None,
    page: int = 1,
    page_size: int = 50,
    db: AsyncSession = Depends(get_db),
):
    """获取项目的执行 Trace 列表。"""
    service = EngineService(db)
    skip = (page - 1) * page_size
    traces = await service.list_traces(project_id, engine_id, skip=skip, limit=page_size)
    total = await service.count_traces(project_id, engine_id)

    items = []
    for t in traces:
        items.append(
            EngineTraceResponse.model_validate(
                {
                    "id": str(t.id),
                    "project_id": str(t.project_id),
                    "engine_id": t.engine_id,
                    "task_id": t.task_id,
                    "status": t.status,
                    "success": t.status == "success",
                    "error": {"message": t.error_message} if t.error_message else None,
                    "input_data": t.input_data,
                    "output_data": t.output_data,
                    "error_message": t.error_message,
                    "llm_model": t.llm_model,
                    "prompt_tokens": t.prompt_tokens,
                    "completion_tokens": t.completion_tokens,
                    "total_tokens": t.total_tokens,
                    "duration_ms": t.duration_ms,
                    "raw_output": t.raw_output,
                    "created_at": t.created_at.isoformat() if t.created_at else None,
                }
            )
        )

    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/projects/{project_id}/summary")
async def get_execution_summary(
    project_id: str,
    db: AsyncSession = Depends(get_db),
):
    """获取项目执行统计摘要。"""
    service = EngineService(db)
    summary = await service.get_summary(project_id)
    return ApiResponse(data=summary)
