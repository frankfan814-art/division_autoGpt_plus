"""M10 人物状态 API 路由。"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Any

from src.api.dependencies import get_db, get_current_user
from src.schemas.base import ApiResponse, PaginatedResponse
from src.schemas.planning import PlanningGenerateRequest, PlanningGenerateResponse
from src.services.planning_service import PlanningService
from src.services.character_state_service import CharacterStateSnapshotService
from src.models.character_state import CharacterState

router = APIRouter(prefix="/character-states", tags=["m10"])


@router.post("/generate", response_model=ApiResponse[PlanningGenerateResponse])
async def generate_character_states(
    data: PlanningGenerateRequest,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    service = PlanningService(db)
    result = await service.generate(
        project_id=data.project_id,
        engine_id="engine.character-state",
        input_data=data.input or {},
    )
    return ApiResponse(
        data=PlanningGenerateResponse(
            project_id=data.project_id,
            engine_id=result["engine_id"],
            trace_id=result["trace_id"],
            output=result["output"],
        )
    )


@router.get("/{project_id}", response_model=PaginatedResponse[dict])
async def get_character_states(
    project_id: str,
    page: int = 1,
    page_size: int = 50,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    offset = (page - 1) * page_size
    result = await db.execute(
        select(CharacterState)
        .where(CharacterState.project_id == project_id)
        .offset(offset)
        .limit(page_size)
    )
    scalars_result = await result.scalars()

    states = await scalars_result.all()
    items = [
        {
            "id": s.id,
            "character_id": s.character_id,
            "name": s.name,
            "realm": s.realm,
            "sub_realm": s.sub_realm,
            "location": s.location,
            "health_status": s.health_status,
            "techniques": s.techniques,
            "inventory": s.inventory,
            "last_appeared_chapter": s.last_appeared_chapter,
        }
        for s in states
    ]
    return PaginatedResponse(items=items, total=len(items), page=page, page_size=page_size)


@router.put("/{project_id}", response_model=ApiResponse[dict])
async def update_character_state(
    project_id: str,
    data: dict,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    state_id = data.get("id")
    if not state_id:
        return ApiResponse(success=False, data=None)

    result = await db.execute(select(CharacterState).where(CharacterState.id == state_id))
    state = await result.scalar_one_or_none()
    if state:
        for field in [
            "realm",
            "sub_realm",
            "location",
            "health_status",
            "techniques",
            "inventory",
            "last_appeared_chapter",
        ]:
            if field in data:
                setattr(state, field, data.get(field))
        await db.commit()
        await db.refresh(state)

    return ApiResponse(data={"updated": state_id})


# ==================== 新增接口：状态快照、关系图、按角色/章节查询 ====================

@router.get("/{project_id}/character/{character_id}/chapter/{chapter_number}", response_model=ApiResponse[dict])
async def get_character_state_at_chapter(
    project_id: str,
    character_id: str,
    chapter_number: int,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """
    按角色/章节查询接口 - 获取角色在指定章节的状态。

    返回最接近目标章节的历史状态快照。
    """
    service = CharacterStateSnapshotService()
    state = await service.get_state_at_chapter(
        project_id=project_id,
        character_name=character_id,  # 使用 character_id 作为 character_name 查询
        chapter_number=chapter_number,
    )

    if not state:
        return ApiResponse(
            success=False,
            data=None,
            errors=[{"message": f"未找到角色 {character_id} 在章节 {chapter_number} 的状态"}]
        )

    return ApiResponse(data=state)


@router.get("/{project_id}/relationship-graph", response_model=ApiResponse[dict])
async def get_relationship_graph(
    project_id: str,
    chapter_number: int | None = None,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """
    关系图查询接口 - 返回角色关系图 nodes/edges。

    可选参数 chapter_number 用于获取历史关系图。
    """
    service = CharacterStateSnapshotService()
    graph = await service.get_relationship_graph(
        project_id=project_id,
        chapter_number=chapter_number,
    )

    return ApiResponse(data=graph)


@router.get("/{project_id}/character/{character_id}/snapshots", response_model=ApiResponse[list])
async def get_character_snapshots(
    project_id: str,
    character_id: str,
    limit: int = Query(default=50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """
    获取角色的历史快照列表。

    按章节号降序返回，包含状态变化信息。
    """
    service = CharacterStateSnapshotService()
    snapshots = await service.get_character_snapshots(
        project_id=project_id,
        character_id=character_id,
        limit=limit,
    )

    return ApiResponse(data=snapshots)


@router.get("/{project_id}/character/{character_id}/trajectory", response_model=ApiResponse[list])
async def get_state_trajectory(
    project_id: str,
    character_id: str,
    start_chapter: int | None = None,
    end_chapter: int | None = None,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """
    获取角色状态变化轨迹。

    返回指定章节范围内的状态变化序列。
    """
    service = CharacterStateSnapshotService()
    trajectory = await service.get_state_trajectory(
        project_id=project_id,
        character_name=character_id,
        start_chapter=start_chapter,
        end_chapter=end_chapter,
    )

    return ApiResponse(data=trajectory)
