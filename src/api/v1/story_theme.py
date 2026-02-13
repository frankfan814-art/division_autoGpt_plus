"""M02 故事母题 API 路由。"""

import logging

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_db, get_current_user
from src.schemas.base import ApiResponse
from src.schemas.foundation import (
    FoundationGenerateRequest,
    FoundationGenerateResponse,
    M02UpdateRequest,
    M02StoryThemeResponse,
)
from src.services.foundation_service import FoundationService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/story-theme", tags=["m02"])


@router.post("/generate", response_model=ApiResponse[FoundationGenerateResponse])
async def generate_story_theme(
    data: FoundationGenerateRequest,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """生成故事母题（M02）。"""
    service = FoundationService(db)
    result = await service.generate(
        project_id=data.project_id,
        engine_id="engine.story-theme",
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


@router.get("/{project_id}", response_model=ApiResponse[M02StoryThemeResponse])
async def get_story_theme(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """获取故事母题。"""
    service = FoundationService(db)
    project = await service.get_project(project_id)
    return ApiResponse(
        data=M02StoryThemeResponse(
            project_id=project_id,
            theme_main=project.theme_main,
            theme_sub=project.theme_sub,
            core_conflict=project.core_conflict,
            story_tone=project.story_tone,
            thematic_elements=getattr(project, "thematic_elements", None),
        )
    )


@router.put("/{project_id}", response_model=ApiResponse[M02StoryThemeResponse])
async def update_story_theme(
    project_id: str,
    data: M02UpdateRequest,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """更新故事母题。"""
    service = FoundationService(db)
    project = await service.get_project(project_id)

    if data.theme_main is not None:
        project.theme_main = data.theme_main
    if data.theme_sub is not None:
        project.theme_sub = data.theme_sub
    if data.core_conflict is not None:
        project.core_conflict = data.core_conflict
    if data.story_tone is not None:
        project.story_tone = data.story_tone
    if data.thematic_elements is not None:
        project.thematic_elements = data.thematic_elements

    await db.commit()
    await db.refresh(project)

    return ApiResponse(
        data=M02StoryThemeResponse(
            project_id=project_id,
            theme_main=project.theme_main,
            theme_sub=project.theme_sub,
            core_conflict=project.core_conflict,
            story_tone=project.story_tone,
            thematic_elements=getattr(project, "thematic_elements", None),
        )
    )
