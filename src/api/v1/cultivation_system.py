"""M04 修炼体系 API 路由。"""

import logging

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_db, get_current_user
from src.schemas.base import ApiResponse
from src.schemas.foundation import (
    FoundationGenerateRequest,
    FoundationGenerateResponse,
    M04UpdateRequest,
    M04CultivationResponse,
)
from src.services.foundation_service import FoundationService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/cultivation-system", tags=["m04"])


@router.post("/generate", response_model=ApiResponse[FoundationGenerateResponse])
async def generate_cultivation_system(
    data: FoundationGenerateRequest,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """生成修炼体系（M04）。"""
    service = FoundationService(db)
    result = await service.generate(
        project_id=data.project_id,
        engine_id="engine.cultivation-system",
        input_data=data.input or {},
    )
    return ApiResponse(
        data=FoundationGenerateResponse(
            project_id=data.project_id,
            engine_id=result["engine_id"],
            trace_id=result["trace_id"],
            output=result["output"],
        )
    )


@router.get("/{project_id}", response_model=ApiResponse[M04CultivationResponse])
async def get_cultivation_system(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """获取修炼体系。"""
    service = FoundationService(db)
    project = await service.get_project(project_id)
    return ApiResponse(
        data=M04CultivationResponse(
            project_id=project_id,
            cultivation_levels=project.cultivation_levels,
            cultivation_methods=project.cultivation_methods,
            cultivation_resources=project.cultivation_resources,
        )
    )


@router.put("/{project_id}", response_model=ApiResponse[M04CultivationResponse])
async def update_cultivation_system(
    project_id: str,
    data: M04UpdateRequest,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """更新修炼体系。"""
    service = FoundationService(db)
    project = await service.get_project(project_id)

    if data.cultivation_levels is not None:
        project.cultivation_levels = data.cultivation_levels
    if data.cultivation_methods is not None:
        project.cultivation_methods = data.cultivation_methods
    if data.cultivation_resources is not None:
        project.cultivation_resources = data.cultivation_resources

    await db.commit()
    await db.refresh(project)

    return ApiResponse(
        data=M04CultivationResponse(
            project_id=project_id,
            cultivation_levels=project.cultivation_levels,
            cultivation_methods=project.cultivation_methods,
            cultivation_resources=project.cultivation_resources,
        )
    )
