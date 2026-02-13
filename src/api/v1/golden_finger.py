"""M05 金手指 API 路由。"""

import logging

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_db, get_current_user
from src.schemas.base import ApiResponse
from src.schemas.foundation import (
    FoundationGenerateRequest,
    FoundationGenerateResponse,
    M05UpdateRequest,
    M05GoldenFingerResponse,
)
from src.services.foundation_service import FoundationService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/golden-finger", tags=["m05"])


@router.post("/generate", response_model=ApiResponse[FoundationGenerateResponse])
async def generate_golden_finger(
    data: FoundationGenerateRequest,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """生成金手指（M05）。"""
    service = FoundationService(db)
    result = await service.generate(
        project_id=data.project_id,
        engine_id="engine.golden-finger",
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


@router.get("/{project_id}", response_model=ApiResponse[M05GoldenFingerResponse])
async def get_golden_finger(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """获取金手指设定。"""
    service = FoundationService(db)
    project = await service.get_project(project_id)
    return ApiResponse(
        data=M05GoldenFingerResponse(
            project_id=project_id,
            golden_finger_type=project.golden_finger_type,
            golden_finger_description=project.golden_finger_description,
            golden_finger_origin=project.golden_finger_origin,
            golden_finger_abilities=project.golden_finger_abilities,
            golden_finger_growth_system=project.golden_finger_growth_system,
        )
    )


@router.put("/{project_id}", response_model=ApiResponse[M05GoldenFingerResponse])
async def update_golden_finger(
    project_id: str,
    data: M05UpdateRequest,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """更新金手指设定。"""
    service = FoundationService(db)
    project = await service.get_project(project_id)

    if data.golden_finger_type is not None:
        project.golden_finger_type = data.golden_finger_type
    if data.golden_finger_description is not None:
        project.golden_finger_description = data.golden_finger_description
    if data.golden_finger_origin is not None:
        project.golden_finger_origin = data.golden_finger_origin
    if data.golden_finger_abilities is not None:
        project.golden_finger_abilities = data.golden_finger_abilities
    if data.golden_finger_growth_system is not None:
        project.golden_finger_growth_system = data.golden_finger_growth_system

    await db.commit()
    await db.refresh(project)

    return ApiResponse(
        data=M05GoldenFingerResponse(
            project_id=project_id,
            golden_finger_type=project.golden_finger_type,
            golden_finger_description=project.golden_finger_description,
            golden_finger_origin=project.golden_finger_origin,
            golden_finger_abilities=project.golden_finger_abilities,
            golden_finger_growth_system=project.golden_finger_growth_system,
        )
    )
