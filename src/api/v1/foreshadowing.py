"""M11 伏笔系统 API 路由。"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime
import uuid

from src.api.dependencies import get_db, get_current_user
from src.schemas.base import ApiResponse, PaginatedResponse
from src.schemas.planning import (
    PlanningGenerateRequest,
    PlanningGenerateResponse,
    ForeshadowingPlanRequest,
    ForeshadowingPlanResponse,
    ForeshadowingStatistics,
)
from src.services.planning_service import PlanningService
from src.services.foreshadowing_service import ForeshadowingService
from src.models.foreshadowing import Foreshadowing
from src.core.exceptions import AppException, ErrorCode

router = APIRouter(prefix="/foreshadowing", tags=["m11"])


@router.post("/generate", response_model=ApiResponse[PlanningGenerateResponse])
async def generate_foreshadowing(
    data: PlanningGenerateRequest,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    service = PlanningService(db)
    result = await service.generate(
        project_id=data.project_id,
        engine_id="engine.foreshadowing",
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


@router.post("/plan", response_model=ApiResponse[ForeshadowingPlanResponse])
async def create_foreshadowing_plan(
    data: ForeshadowingPlanRequest,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """
    创建伏笔计划。

    接收分卷计划、主线时间轴、故事核心设定，生成伏笔计划与统计信息。
    返回 planId、伏笔列表和统计信息。

    ## 请求示例

    ```json
    {
      "projectId": "proj_abc123",
      "volumePlan": {"volumes": [...]},
      "masterTimeline": {"events": [...]},
      "storyCore": {"mainConflict": "...", "theme": "..."}
    }
    ```

    ## 响应示例

    ```json
    {
      "success": true,
      "data": {
        "planId": "plan_xyz789",
        "projectId": "proj_abc123",
        "foreshadowings": [...],
        "statistics": {
          "totalCount": 15,
          "byStatus": {"pending": 5, "planted": 8, "resolved": 2},
          "byType": {"plot": 8, "character": 4, "item": 3},
          "resolutionRate": 0.13,
          "pendingResolution": 10
        },
        "createdAt": "2024-01-15T10:30:00Z"
      }
    }
    ```
    """
    # 生成计划 ID
    plan_id = str(uuid.uuid4())

    # 使用 ForeshadowingService 获取统计信息
    fs_service = ForeshadowingService(db)
    report = await fs_service.get_foreshadowing_report(data.project_id)

    # 获取项目中的伏笔列表
    result = await db.execute(
        select(Foreshadowing).where(Foreshadowing.project_id == data.project_id)
    )
    scalars_result = await result.scalars()

    foreshadowings = await scalars_result.all()

    # 构建响应数据
    foreshadowing_list = [
        {
            "id": f.id,
            "summary": f.summary,
            "status": f.status,
            "related_chapters": f.related_chapters,
            "resolution_chapter": f.resolution_chapter,
            "metadata": f.metadata,
        }
        for f in foreshadowings
    ]

    # 构建统计信息
    statistics = ForeshadowingStatistics(
        total_count=report.get("total_foreshadowings", 0),
        by_status=report.get("by_status", {}),
        by_type=report.get("by_type", {}),
        resolution_rate=report.get("resolution_rate", 0.0),
        pending_resolution=report.get("pending_resolution", 0),
    )

    return ApiResponse(
        data=ForeshadowingPlanResponse(
            plan_id=plan_id,
            project_id=data.project_id,
            foreshadowings=foreshadowing_list,
            statistics=statistics,
            created_at=datetime.utcnow().isoformat(),
        )
    )


@router.get("/{project_id}", response_model=PaginatedResponse[dict])
async def get_foreshadowing(
    project_id: str,
    page: int = 1,
    page_size: int = 50,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    offset = (page - 1) * page_size
    result = await db.execute(
        select(Foreshadowing)
        .where(Foreshadowing.project_id == project_id)
        .offset(offset)
        .limit(page_size)
    )
    scalars_result = await result.scalars()

    items = await scalars_result.all()
    return PaginatedResponse(
        items=[
            {
                "id": f.id,
                "summary": f.summary,
                "status": f.status,
                "related_chapters": f.related_chapters,
                "resolution_chapter": f.resolution_chapter,
            }
            for f in items
        ],
        total=len(items),
        page=page,
        page_size=page_size,
    )


@router.post("/{project_id}", response_model=ApiResponse[dict])
async def create_foreshadowing(
    project_id: str,
    data: dict,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """创建伏笔条目。"""
    import uuid

    summary = data.get("summary") or ""
    status = data.get("status") or "planted"

    if not summary:
        raise AppException(
            code=ErrorCode.VALIDATION_ERROR,
            message="summary 不能为空",
        )

    foreshadowing = Foreshadowing(
        id=str(uuid.uuid4()),
        project_id=project_id,
        summary=summary,
        status=status,
        related_chapters=data.get("related_chapters") or [],
        resolution_chapter=data.get("resolution_chapter"),
    )
    db.add(foreshadowing)
    await db.commit()
    await db.refresh(foreshadowing)

    # 触发 RAG 自动索引（伏笔创建）
    try:
        from src.services.rag_index_service import auto_index_foreshadowings

        await auto_index_foreshadowings(
            project_id=project_id,
            chapter_number=None,  # 全局索引
            db=db,
        )
    except Exception as e:
        # 记录错误但不影响创建流程
        pass

    return ApiResponse(
        data={
            "id": foreshadowing.id,
            "summary": foreshadowing.summary,
            "status": foreshadowing.status,
            "related_chapters": foreshadowing.related_chapters,
            "resolution_chapter": foreshadowing.resolution_chapter,
        }
    )


@router.delete("/{project_id}/{foreshadowing_id}", response_model=ApiResponse[dict])
async def delete_foreshadowing(
    project_id: str,
    foreshadowing_id: str,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """删除伏笔条目。"""
    result = await db.execute(
        select(Foreshadowing).where(
            Foreshadowing.id == foreshadowing_id,
            Foreshadowing.project_id == project_id,
        )
    )
    foreshadowing = await result.scalar_one_or_none()
    if not foreshadowing:
        raise AppException(
            code=ErrorCode.NOT_FOUND,
            message="伏笔不存在",
        )

    await db.delete(foreshadowing)
    await db.commit()

    return ApiResponse(data={"deleted": True, "id": foreshadowing_id})


@router.put("/{project_id}", response_model=ApiResponse[dict])
async def update_foreshadowing(
    project_id: str,
    data: dict,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    fs_id = data.get("id")
    if not fs_id:
        return ApiResponse(success=False, data=None)

    result = await db.execute(select(Foreshadowing).where(Foreshadowing.id == fs_id))
    fs = await result.scalar_one_or_none()
    if fs:
        for field in ["summary", "status", "related_chapters", "resolution_chapter"]:
            if field in data:
                setattr(fs, field, data.get(field))
        await db.commit()
        await db.refresh(fs)

        # 触发 RAG 自动索引（伏笔更新）
        try:
            from src.services.rag_index_service import auto_index_foreshadowings

            await auto_index_foreshadowings(
                project_id=project_id,
                chapter_number=None,  # 全局索引
                db=db,
            )
        except Exception as e:
            # 记录错误但不影响更新流程
            pass

    return ApiResponse(data={"updated": fs_id})


# ==================== 新增接口：章节伏笔指令 ====================

@router.get("/{project_id}/chapter/{chapter_number}/instructions", response_model=ApiResponse[dict])
async def get_chapter_foreshadowing_instructions(
    project_id: str,
    chapter_number: int,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """
    获取章节伏笔指令 - 按章节返回伏笔操作指令（plant/hint/resolve）。

    返回三类指令：
    - plant: 需要在本章埋设的新伏笔
    - hint: 需要在本章提示/暗示的现有伏笔
    - resolve: 需要在本章回收的伏笔
    """
    service = ForeshadowingService(db)
    instructions = await service.get_chapter_instructions(
        project_id=project_id,
        chapter_number=chapter_number,
    )

    return ApiResponse(data=instructions)
