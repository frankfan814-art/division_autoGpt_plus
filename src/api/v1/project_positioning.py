"""M01 项目定位 API 路由。"""

import logging

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_db, get_current_user
from src.schemas.base import ApiResponse
from src.schemas.foundation import (
    FoundationGenerateRequest,
    FoundationGenerateResponse,
    M01UpdateRequest,
    M01ConfigResponse,
)
from src.services.foundation_service import FoundationService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/project-positioning", tags=["m01"])


@router.post("/generate", response_model=ApiResponse[FoundationGenerateResponse])
async def generate_project_positioning(
    data: FoundationGenerateRequest,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """生成项目定位配置（M01）。"""
    service = FoundationService(db)
    result = await service.generate(
        project_id=data.project_id,
        engine_id="engine.project-positioning",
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


@router.get("/{project_id}", response_model=ApiResponse[M01ConfigResponse])
async def get_project_positioning(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """获取项目定位配置。"""
    service = FoundationService(db)
    project = await service.get_project(project_id)
    return ApiResponse(
        data=M01ConfigResponse(
            project_id=project_id,
            target_audience=project.target_audience,
            scale=project.scale_config,
            restrictions=project.restrictions,
            style=project.style_config,
            quality_constraints=project.quality_constraints,
        )
    )


@router.put("/{project_id}", response_model=ApiResponse[M01ConfigResponse])
async def update_project_positioning(
    project_id: str,
    data: M01UpdateRequest,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """更新项目定位配置。"""
    service = FoundationService(db)
    project = await service.get_project(project_id)

    if data.target_audience is not None:
        project.target_audience = data.target_audience
        project.audience_age_range = data.target_audience.get("age_range")
        project.audience_gender = data.target_audience.get("gender")
        project.audience_interests = {
            "interests": data.target_audience.get("interests", []),
            "reading_habits": data.target_audience.get("reading_habits"),
        }
    if data.scale is not None:
        project.scale_config = data.scale
    if data.restrictions is not None:
        project.restrictions = data.restrictions
    if data.style is not None:
        project.style_config = data.style
        project.narrative_style = data.style.get("narrative_style")
        project.dialogue_style = data.style.get("dialogue_style")
        project.description_style = data.style.get("description_style")
        project.pacing_preference = data.style.get("pacing_preference")
    if data.quality_constraints is not None:
        project.quality_constraints = data.quality_constraints

    await db.commit()
    await db.refresh(project)

    return ApiResponse(
        data=M01ConfigResponse(
            project_id=project_id,
            target_audience=project.target_audience,
            scale=project.scale_config,
            restrictions=project.restrictions,
            style=project.style_config,
            quality_constraints=project.quality_constraints,
        )
    )
