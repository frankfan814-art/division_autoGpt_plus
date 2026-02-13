"""M07 势力结构 API 路由。"""

import logging

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_db, get_current_user
from src.schemas.base import ApiResponse
from src.schemas.foundation import (
    FoundationGenerateRequest,
    FoundationGenerateResponse,
    M07UpdateRequest,
    M07FactionsResponse,
)
from src.services.foundation_service import FoundationService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/factions", tags=["m07"])


@router.post("/generate", response_model=ApiResponse[FoundationGenerateResponse])
async def generate_factions(
    data: FoundationGenerateRequest,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """生成势力结构（M07）。"""
    service = FoundationService(db)
    result = await service.generate(
        project_id=data.project_id,
        engine_id="engine.faction",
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


@router.get("/{project_id}", response_model=ApiResponse[M07FactionsResponse])
async def get_factions(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """获取势力结构设定。"""
    service = FoundationService(db)
    project = await service.get_project(project_id)
    return ApiResponse(
        data=M07FactionsResponse(
            project_id=project_id,
            factions=project.factions,
            power_structure=project.power_structure,
        )
    )


@router.put("/{project_id}", response_model=ApiResponse[M07FactionsResponse])
async def update_factions(
    project_id: str,
    data: M07UpdateRequest,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """更新势力结构设定。"""
    service = FoundationService(db)
    project = await service.get_project(project_id)

    if data.factions is not None:
        project.factions = data.factions
    if data.power_structure is not None:
        project.power_structure = data.power_structure

    await db.commit()
    await db.refresh(project)

    return ApiResponse(
        data=M07FactionsResponse(
            project_id=project_id,
            factions=project.factions,
            power_structure=project.power_structure,
        )
    )
