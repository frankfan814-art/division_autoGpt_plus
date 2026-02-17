"""M08 时间轴 API 路由。"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from src.api.dependencies import get_db, get_current_user
from src.schemas.base import ApiResponse, PaginatedResponse
from src.schemas.planning import PlanningGenerateRequest, PlanningGenerateResponse, TimelineResponse
from src.services.planning_service import PlanningService
from src.models.timeline_event import TimelineEvent
from src.core.exceptions import AppException, ErrorCode

router = APIRouter(prefix="/timeline", tags=["m08"])


@router.post("/generate", response_model=ApiResponse[PlanningGenerateResponse])
async def generate_timeline(
    data: PlanningGenerateRequest,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    service = PlanningService(db)
    result = await service.generate(
        project_id=data.project_id,
        engine_id="engine.timeline",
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
async def get_timeline(
    project_id: str,
    page: int = 1,
    page_size: int = 50,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    offset = (page - 1) * page_size
    result = await db.execute(
        select(TimelineEvent)
        .where(TimelineEvent.project_id == project_id)
        .order_by(TimelineEvent.chapter)
        .offset(offset)
        .limit(page_size)
    )
    scalars_result = await result.scalars()

    events = await scalars_result.all()
    items = [
        {
            "id": e.id,
            "chapter": e.chapter,
            "summary": e.summary,
            "impact_level": e.impact_level,
            "participants": e.participants,
        }
        for e in events
    ]
    return PaginatedResponse(items=items, total=len(items), page=page, page_size=page_size)


@router.post("/{project_id}", response_model=ApiResponse[dict])
async def create_timeline_event(
    project_id: str,
    data: dict,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """创建时间线事件。"""
    import uuid

    summary = data.get("summary") or ""
    if not summary:
        raise AppException(
            code=ErrorCode.VALIDATION_ERROR,
            message="summary 不能为空",
        )

    event = TimelineEvent(
        id=str(uuid.uuid4()),
        project_id=project_id,
        chapter=data.get("chapter") or 1,
        summary=summary,
        impact_level=data.get("impact_level"),
        participants=data.get("participants") or [],
    )
    db.add(event)
    await db.commit()
    await db.refresh(event)

    return ApiResponse(
        data={
            "id": event.id,
            "chapter": event.chapter,
            "summary": event.summary,
            "impact_level": event.impact_level,
            "participants": event.participants,
        }
    )


@router.put("/{project_id}", response_model=ApiResponse[TimelineResponse])
async def update_timeline(
    project_id: str,
    data: dict,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    # 简化：更新指定事件
    event_id = data.get("id")
    if not event_id:
        return ApiResponse(success=False, data=None)

    result = await db.execute(
        select(TimelineEvent).where(TimelineEvent.id == event_id)
    )
    event = await result.scalar_one_or_none()
    if event:
        for field in ["chapter", "summary", "impact_level", "participants"]:
            if field in data:
                setattr(event, field, data.get(field))
        await db.commit()
        await db.refresh(event)

    return ApiResponse(
        data=TimelineResponse(
            project_id=project_id,
            events=[
                {
                    "id": event.id,
                    "chapter": event.chapter,
                    "summary": event.summary,
                    "impact_level": event.impact_level,
                    "participants": event.participants,
                }
            ]
            if event
            else [],
        )
    )


@router.delete("/{project_id}/{event_id}", response_model=ApiResponse[dict])
async def delete_timeline_event(
    project_id: str,
    event_id: str,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """删除时间线事件。"""
    result = await db.execute(
        select(TimelineEvent).where(
            TimelineEvent.id == event_id,
            TimelineEvent.project_id == project_id,
        )
    )
    event = await result.scalar_one_or_none()
    if not event:
        raise AppException(
            code=ErrorCode.NOT_FOUND,
            message="事件不存在",
        )
    await db.delete(event)
    await db.commit()

    return ApiResponse(data={"deleted": True, "id": event_id})
