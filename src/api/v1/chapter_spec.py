"""M12 章节规格 API 路由。"""

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Any
import uuid

from src.api.dependencies import get_db, get_current_user
from src.schemas.base import ApiResponse, PaginatedResponse
from src.schemas.planning import (
    PlanningGenerateRequest,
    PlanningGenerateResponse,
    ChapterSpecResponse,
    ChapterSpecDetail,
    ChapterSpecUpdate,
)
from src.services.planning_service import PlanningService
from src.models.chapter import Chapter
from src.core.exceptions import AppException, ErrorCode

router = APIRouter(prefix="/chapter-spec", tags=["m12"])


@router.post("/generate", response_model=ApiResponse[PlanningGenerateResponse])
async def generate_chapter_spec(
    data: PlanningGenerateRequest,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    service = PlanningService(db)
    result = await service.generate(
        project_id=data.project_id,
        engine_id="engine.chapter-spec",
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


@router.get("/{project_id}", response_model=ApiResponse[ChapterSpecResponse])
async def get_chapter_spec(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    service = PlanningService(db)
    latest = await service.get_latest_output(project_id, "engine.chapter-spec")
    return ApiResponse(
        data=ChapterSpecResponse(
            project_id=project_id,
            output=latest,
        )
    )


@router.put("/{project_id}", response_model=ApiResponse[ChapterSpecResponse])
async def update_chapter_spec(
    project_id: str,
    data: dict,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    # 章节规格目前不持久化，直接返回最新输出
    return ApiResponse(
        data=ChapterSpecResponse(
            project_id=project_id,
            output=data,
        )
    )


# ==================== 新增接口：章节规格 CRUD ====================

@router.get("/{project_id}/chapter/{chapter_number}", response_model=ApiResponse[ChapterSpecDetail])
async def get_chapter_spec_by_number(
    project_id: str,
    chapter_number: int,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """
    按章节号获取章节规格。

    返回完整的章节规格详情，包含 plotGoals/mainConflict/expectedOutcome 等字段。
    """
    result = await db.execute(
        select(Chapter).where(
            Chapter.project_id == project_id,
            Chapter.chapter_number == chapter_number,
        )
    )
    chapter = await result.scalar_one_or_none()

    if not chapter or not chapter.skeleton:
        raise AppException(
            code=ErrorCode.NOT_FOUND,
            message=f"章节规格不存在: 第 {chapter_number} 章",
        )

    skeleton = chapter.skeleton
    return ApiResponse(
        data=ChapterSpecDetail(
            spec_id=chapter.id,
            project_id=project_id,
            chapter_number=chapter_number,
            title=skeleton.get("title", chapter.title or ""),
            title_suggestion=skeleton.get("title_suggestion"),
            plot_goals=skeleton.get("plot_goals", []),
            main_conflict=skeleton.get("main_conflict", ""),
            expected_outcome=skeleton.get("expected_outcome", ""),
            content_requirements=skeleton.get("content_requirements", {}),
            foreshadowing_instructions=skeleton.get("foreshadowing_instructions", []),
            constraints=skeleton.get("constraints", {}),
            metadata=skeleton.get("metadata", {}),
            previous_chapter_summary=skeleton.get("previous_chapter_summary"),
            version=chapter.version,
            status=chapter.status or "draft",
            created_at=chapter.created_at.isoformat() if chapter.created_at else None,
            updated_at=chapter.updated_at.isoformat() if chapter.updated_at else None,
        )
    )


@router.get("/{project_id}", response_model=PaginatedResponse[ChapterSpecDetail])
async def list_chapter_specs(
    project_id: str,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """
    获取项目的章节规格列表。

    支持分页，返回所有已生成章节规格的摘要信息。
    """
    offset = (page - 1) * page_size
    result = await db.execute(
        select(Chapter)
        .where(
            Chapter.project_id == project_id,
            Chapter.skeleton.isnot(None),
        )
        .order_by(Chapter.chapter_number)
        .offset(offset)
        .limit(page_size)
    )
    scalars_result = await result.scalars()

    chapters = await scalars_result.all()

    items = []
    for chapter in chapters:
        if chapter.skeleton:
            skeleton = chapter.skeleton
            items.append(ChapterSpecDetail(
                spec_id=chapter.id,
                project_id=project_id,
                chapter_number=chapter.chapter_number,
                title=skeleton.get("title", chapter.title or ""),
                title_suggestion=skeleton.get("title_suggestion"),
                plot_goals=skeleton.get("plot_goals", []),
                main_conflict=skeleton.get("main_conflict", ""),
                expected_outcome=skeleton.get("expected_outcome", ""),
                content_requirements=skeleton.get("content_requirements", {}),
                foreshadowing_instructions=skeleton.get("foreshadowing_instructions", []),
                constraints=skeleton.get("constraints", {}),
                metadata=skeleton.get("metadata", {}),
                previous_chapter_summary=skeleton.get("previous_chapter_summary"),
                version=chapter.version,
                status=chapter.status or "draft",
                created_at=chapter.created_at.isoformat() if chapter.created_at else None,
                updated_at=chapter.updated_at.isoformat() if chapter.updated_at else None,
            ))

    # 获取总数
    count_result = await db.execute(
        select(Chapter).where(
            Chapter.project_id == project_id,
            Chapter.skeleton.isnot(None),
        )
    )
    scalars_result = await count_result.scalars()
    total = len(await scalars_result.all())

    return PaginatedResponse(items=items, total=total, page=page, page_size=page_size)


@router.put("/{project_id}/spec/{spec_id}", response_model=ApiResponse[ChapterSpecDetail])
async def update_chapter_spec_by_id(
    project_id: str,
    spec_id: str,
    data: ChapterSpecUpdate,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """
    更新章节规格（按 specId）。

    支持部分更新，只修改提供的字段。
    """
    result = await db.execute(
        select(Chapter).where(
            Chapter.id == spec_id,
            Chapter.project_id == project_id,
        )
    )
    chapter = await result.scalar_one_or_none()

    if not chapter:
        raise AppException(
            code=ErrorCode.NOT_FOUND,
            message=f"章节规格不存在: {spec_id}",
        )

    # 更新 skeleton 字段
    skeleton = chapter.skeleton or {}
    update_dict = data.model_dump(exclude_unset=True, exclude_none=True)

    for key, value in update_dict.items():
        if value is not None:
            skeleton[key] = value

    chapter.skeleton = skeleton
    await db.commit()
    await db.refresh(chapter)

    return ApiResponse(
        data=ChapterSpecDetail(
            spec_id=chapter.id,
            project_id=project_id,
            chapter_number=chapter.chapter_number,
            title=skeleton.get("title", chapter.title or ""),
            title_suggestion=skeleton.get("title_suggestion"),
            plot_goals=skeleton.get("plot_goals", []),
            main_conflict=skeleton.get("main_conflict", ""),
            expected_outcome=skeleton.get("expected_outcome", ""),
            content_requirements=skeleton.get("content_requirements", {}),
            foreshadowing_instructions=skeleton.get("foreshadowing_instructions", []),
            constraints=skeleton.get("constraints", {}),
            metadata=skeleton.get("metadata", {}),
            previous_chapter_summary=skeleton.get("previous_chapter_summary"),
            version=chapter.version,
            status=chapter.status or "draft",
            created_at=chapter.created_at.isoformat() if chapter.created_at else None,
            updated_at=chapter.updated_at.isoformat() if chapter.updated_at else None,
        )
    )


@router.delete("/{project_id}/spec/{spec_id}", response_model=ApiResponse[dict])
async def delete_chapter_spec(
    project_id: str,
    spec_id: str,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """
    删除章节规格（按 specId）。

    注意：此操作会清除章节的 skeleton 字段，但不会删除章节本身。
    """
    result = await db.execute(
        select(Chapter).where(
            Chapter.id == spec_id,
            Chapter.project_id == project_id,
        )
    )
    chapter = await result.scalar_one_or_none()

    if not chapter:
        raise AppException(
            code=ErrorCode.NOT_FOUND,
            message=f"章节规格不存在: {spec_id}",
        )

    # 清除 skeleton 字段
    chapter.skeleton = None
    await db.commit()

    return ApiResponse(
        data={
            "deleted": True,
            "spec_id": spec_id,
            "chapter_number": chapter.chapter_number,
        }
    )
