"""M09a 整体大纲 API 路由。"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_db, get_current_user
from src.schemas.base import ApiResponse
from src.schemas.outline import (
    OutlineGenerateRequest,
    OutlineUpdateRequest,
    OutlineResponse,
    OutlineSnapshotRequest,
    OutlineSnapshotResponse,
)
from src.services.outline_service import OutlineService

router = APIRouter(prefix="/overall-outline", tags=["m09a"])


@router.post("/generate", response_model=ApiResponse[OutlineResponse])
async def generate_overall_outline(
    data: OutlineGenerateRequest,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    service = OutlineService(db)
    outline = await service.generate_outline(
        project_id=data.project_id,
        story_core=data.story_core,
        master_timeline=data.master_timeline,
        volume_plan=data.volume_plan,
    )
    return ApiResponse(
        data=OutlineResponse(
            id=outline.id,
            project_id=outline.project_id,
            version=outline.version,
            book_arcs=outline.book_arcs,
            volume_arcs=outline.volume_arcs,
            stage_nodes=outline.stage_nodes,
            foreshadowing_baseline=outline.foreshadowing_baseline,
        )
    )


@router.get("/{project_id}", response_model=ApiResponse[OutlineResponse])
async def get_overall_outline(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    service = OutlineService(db)
    outline = await service.get_latest_outline(project_id)
    if not outline:
        return ApiResponse(data=None)
    return ApiResponse(
        data=OutlineResponse(
            id=outline.id,
            project_id=outline.project_id,
            version=outline.version,
            book_arcs=outline.book_arcs,
            volume_arcs=outline.volume_arcs,
            stage_nodes=outline.stage_nodes,
            foreshadowing_baseline=outline.foreshadowing_baseline,
        )
    )


@router.put("/{project_id}", response_model=ApiResponse[OutlineResponse])
async def update_overall_outline(
    project_id: str,
    data: OutlineUpdateRequest,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    service = OutlineService(db)
    outline = await service.update_outline(project_id, data.model_dump(exclude_unset=True))
    return ApiResponse(
        data=OutlineResponse(
            id=outline.id,
            project_id=outline.project_id,
            version=outline.version,
            book_arcs=outline.book_arcs,
            volume_arcs=outline.volume_arcs,
            stage_nodes=outline.stage_nodes,
            foreshadowing_baseline=outline.foreshadowing_baseline,
        )
    )


@router.post("/{project_id}/snapshots", response_model=ApiResponse[OutlineSnapshotResponse])
async def create_outline_snapshot(
    project_id: str,
    data: OutlineSnapshotRequest,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    service = OutlineService(db)
    snapshot = await service.create_snapshot(
        project_id=project_id,
        chapter=data.chapter,
        summary=data.summary,
        world_state=data.world_state,
        character_state=data.character_state,
    )
    return ApiResponse(
        data=OutlineSnapshotResponse(
            id=snapshot.id,
            project_id=snapshot.project_id,
            chapter=snapshot.chapter,
            summary=snapshot.summary,
            world_state=snapshot.world_state,
            character_state=snapshot.character_state,
        )
    )
