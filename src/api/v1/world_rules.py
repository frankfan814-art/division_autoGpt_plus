"""M03 世界观规则 API 路由。"""

import logging

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_db, get_current_user
from src.schemas.base import ApiResponse
from src.schemas.foundation import (
    FoundationGenerateRequest,
    FoundationGenerateResponse,
    M03UpdateRequest,
    M03WorldRulesResponse,
)
from src.services.foundation_service import FoundationService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/world-rules", tags=["m03"])


@router.post("/generate", response_model=ApiResponse[FoundationGenerateResponse])
async def generate_world_rules(
    data: FoundationGenerateRequest,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """生成世界观规则（M03）。"""
    service = FoundationService(db)
    result = await service.generate(
        project_id=data.project_id,
        engine_id="engine.world-rules",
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


@router.get("/{project_id}", response_model=ApiResponse[M03WorldRulesResponse])
async def get_world_rules(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """获取世界观规则。"""
    service = FoundationService(db)
    project = await service.get_project(project_id)
    return ApiResponse(
        data=M03WorldRulesResponse(
            project_id=project_id,
            world_overview=project.world_overview,
            world_rules=project.world_rules,
            geography=project.geography,
            power_system=project.power_system,
        )
    )


@router.put("/{project_id}", response_model=ApiResponse[M03WorldRulesResponse])
async def update_world_rules(
    project_id: str,
    data: M03UpdateRequest,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """更新世界观规则。"""
    service = FoundationService(db)
    project = await service.get_project(project_id)

    if data.world_overview is not None:
        project.world_overview = data.world_overview
    if data.world_rules is not None:
        project.world_rules = data.world_rules
    if data.geography is not None:
        project.geography = data.geography
    if data.power_system is not None:
        project.power_system = data.power_system

    await db.commit()
    await db.refresh(project)

    return ApiResponse(
        data=M03WorldRulesResponse(
            project_id=project_id,
            world_overview=project.world_overview,
            world_rules=project.world_rules,
            geography=project.geography,
            power_system=project.power_system,
        )
    )
