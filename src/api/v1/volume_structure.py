"""M09 分卷结构 API 路由。"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from src.api.dependencies import get_db, get_current_user
from src.schemas.base import ApiResponse, PaginatedResponse
from src.schemas.planning import PlanningGenerateRequest, PlanningGenerateResponse
from src.services.planning_service import PlanningService
from src.models.volume import Volume

router = APIRouter(prefix="/volume-structure", tags=["m09"])


@router.post("/generate", response_model=ApiResponse[PlanningGenerateResponse])
async def generate_volume_structure(
    data: PlanningGenerateRequest,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    service = PlanningService(db)
    result = await service.generate(
        project_id=data.project_id,
        engine_id="engine.volume-structure",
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
async def get_volume_structure(
    project_id: str,
    page: int = 1,
    page_size: int = 20,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    offset = (page - 1) * page_size
    result = await db.execute(
        select(Volume)
        .where(Volume.project_id == project_id)
        .where(Volume.deleted_at.is_(None))
        .order_by(Volume.volume_number)
        .offset(offset)
        .limit(page_size)
    )
    scalars_result = await result.scalars()

    volumes = await scalars_result.all()
    items = [
        {
            "id": v.id,
            "volume_number": v.volume_number,
            "title": v.title,
            "description": v.description,
            "start_chapter": v.start_chapter,
            "end_chapter": v.end_chapter,
            "plot_summary": v.plot_summary,
            "main_conflict": v.main_conflict,
            "resolution": v.resolution,
            "key_characters": v.key_characters,
            "key_locations": v.key_locations,
            "key_events": v.key_events,
            "foreshadowing": v.foreshadowing,
            "estimated_words": v.estimated_words,
            "actual_chapters": v.actual_chapters,
            "actual_words": v.actual_words,
        }
        for v in volumes
    ]
    return PaginatedResponse(items=items, total=len(items), page=page, page_size=page_size)


@router.post("/{project_id}", response_model=ApiResponse[dict])
async def create_volume(
    project_id: str,
    data: dict,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """创建卷结构条目。"""
    import uuid

    title = data.get("title") or "未命名卷"
    volume_number = data.get("volume_number") or 1
    start_chapter = data.get("start_chapter") or 1
    end_chapter = data.get("end_chapter") or start_chapter

    volume = Volume(
        id=str(uuid.uuid4()),
        project_id=project_id,
        volume_number=volume_number,
        title=title,
        description=data.get("description"),
        start_chapter=start_chapter,
        end_chapter=end_chapter,
        plot_summary=data.get("plot_summary"),
        main_conflict=data.get("main_conflict"),
        resolution=data.get("resolution"),
        key_characters=data.get("key_characters") or [],
        key_locations=data.get("key_locations") or [],
        key_events=data.get("key_events") or [],
        foreshadowing=data.get("foreshadowing") or [],
        estimated_words=data.get("estimated_words"),
    )
    db.add(volume)
    await db.commit()
    await db.refresh(volume)

    return ApiResponse(
        data={
            "id": volume.id,
            "volume_number": volume.volume_number,
            "title": volume.title,
            "description": volume.description,
            "start_chapter": volume.start_chapter,
            "end_chapter": volume.end_chapter,
            "plot_summary": volume.plot_summary,
            "main_conflict": volume.main_conflict,
            "resolution": volume.resolution,
            "key_characters": volume.key_characters,
            "key_locations": volume.key_locations,
            "key_events": volume.key_events,
            "foreshadowing": volume.foreshadowing,
            "estimated_words": volume.estimated_words,
        }
    )


@router.put("/{project_id}", response_model=ApiResponse[dict])
async def update_volume_structure(
    project_id: str,
    data: dict,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    volume_id = data.get("id")
    if not volume_id:
        return ApiResponse(success=False, data=None)

    result = await db.execute(select(Volume).where(Volume.id == volume_id))
    volume = await result.scalar_one_or_none()
    if volume:
        for field in [
            "volume_number",
            "title",
            "description",
            "start_chapter",
            "end_chapter",
            "plot_summary",
            "main_conflict",
            "resolution",
            "key_characters",
            "key_locations",
            "key_events",
            "foreshadowing",
            "estimated_words",
        ]:
            if field in data:
                setattr(volume, field, data.get(field))
        await db.commit()
        await db.refresh(volume)

    return ApiResponse(data={"updated": volume_id})


@router.delete("/{project_id}/{volume_id}", response_model=ApiResponse[dict])
async def delete_volume(
    project_id: str,
    volume_id: str,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """删除卷结构条目（软删除）。"""
    result = await db.execute(
        select(Volume).where(
            Volume.id == volume_id,
            Volume.project_id == project_id,
        )
    )
    volume = await result.scalar_one_or_none()
    if volume:
        from datetime import datetime

        volume.deleted_at = datetime.utcnow()
        await db.commit()

    return ApiResponse(data={"deleted": True, "id": volume_id})
