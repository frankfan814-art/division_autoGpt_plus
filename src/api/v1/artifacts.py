"""M06 功法法宝 API 路由。"""

import logging

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_db, get_current_user
from src.schemas.base import ApiResponse
from src.schemas.foundation import (
    FoundationGenerateRequest,
    FoundationGenerateResponse,
    M06UpdateRequest,
    M06ArtifactsResponse,
)
from src.services.foundation_service import FoundationService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/artifacts", tags=["m06"])


@router.post("/generate", response_model=ApiResponse[FoundationGenerateResponse])
async def generate_artifacts(
    data: FoundationGenerateRequest,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """生成功法法宝（M06）。"""
    service = FoundationService(db)
    result = await service.generate(
        project_id=data.project_id,
        engine_id="engine.artifacts",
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


@router.get("/{project_id}", response_model=ApiResponse[M06ArtifactsResponse])
async def get_artifacts(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """获取功法法宝设定。"""
    service = FoundationService(db)
    project = await service.get_project(project_id)
    return ApiResponse(
        data=M06ArtifactsResponse(
            project_id=project_id,
            artifacts=project.artifacts,
            artifact_categories=project.artifact_categories,
        )
    )


@router.put("/{project_id}", response_model=ApiResponse[M06ArtifactsResponse])
async def update_artifacts(
    project_id: str,
    data: M06UpdateRequest,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """更新功法法宝设定。"""
    service = FoundationService(db)
    project = await service.get_project(project_id)

    if data.artifacts is not None:
        project.artifacts = data.artifacts
    if data.artifact_categories is not None:
        project.artifact_categories = data.artifact_categories

    await db.commit()
    await db.refresh(project)

    return ApiResponse(
        data=M06ArtifactsResponse(
            project_id=project_id,
            artifacts=project.artifacts,
            artifact_categories=project.artifact_categories,
        )
    )
