"""M13 章节生成 API 路由。"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from src.api.dependencies import get_db, get_current_user
from src.schemas.base import ApiResponse
from src.schemas.planning import PlanningGenerateRequest, PlanningGenerateResponse
from src.services.planning_service import PlanningService

router = APIRouter(prefix="/generation", tags=["m13"])


@router.post("/chapters/generate", response_model=ApiResponse[PlanningGenerateResponse])
async def generate_chapter(
    data: PlanningGenerateRequest,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """生成章节内容（M13）。"""
    service = PlanningService(db)
    result = await service.generate(
        project_id=data.project_id,
        engine_id="engine.chapter-generation",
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
