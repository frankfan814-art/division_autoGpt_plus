"""章节相关 API 路由。"""

import logging

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response, JSONResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from src.api.dependencies import get_db, get_current_user
from src.schemas.base import ApiResponse, PaginatedResponse
from src.schemas.chapter import ChapterDetail, ChapterCreate, ChapterUpdate
from src.schemas.quality import ChapterVersionDetail
from src.models.chapter import Chapter
from src.models.quality_report import QualityReport
from src.core.exceptions import ErrorCode, AppException
from src.services.quality_service import ChapterVersionService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/chapters", tags=["chapters"])


@router.get("/projects/{project_id}", response_model=PaginatedResponse[ChapterDetail])
async def list_chapters(
    project_id: str,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """
    获取项目的章节列表。

    Args:
        project_id: 项目 ID
        skip: 跳过数量
        limit: 返回数量限制
    """
    # 构建查询
    query = (
        select(Chapter)
        .where(Chapter.project_id == project_id)
        .where(Chapter.deleted_at.is_(None))
        .order_by(Chapter.chapter_number)
    )

    # 获取总数
    from sqlalchemy import func

    count_query = select(func.count()).select_from(query.subquery())
    total_result = await db.execute(count_query)
    total = await total_result.scalar_one() or 0

    # 获取分页数据
    query = query.offset(skip).limit(limit)
    result = await db.execute(query)
    scalars_result = await result.scalars()

    chapters = await scalars_result.all()

    # 转换为 DTO
    items = [
        ChapterDetail(
            id=str(ch.id),
            project_id=str(ch.project_id),
            chapter_number=ch.chapter_number,
            title=ch.title,
            content=ch.content,
            status=ch.status,
            word_count=ch.word_count,
            metadata=ch.meta,
            citations=ch.citations,
            version=ch.version,
            edit_history=ch.edit_history,
            created_at=ch.created_at,
            updated_at=ch.updated_at,
        )
        for ch in chapters
    ]

    return PaginatedResponse(
        items=items,
        total=total,
        page=skip // limit + 1,
        page_size=limit,
    )


@router.get("/{chapter_id}", response_model=ApiResponse[ChapterDetail])
async def get_chapter(
    chapter_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    获取章节详情。

    Args:
        chapter_id: 章节 ID
    """
    result = await db.execute(
        select(Chapter)
        .where(Chapter.id == chapter_id)
        .where(Chapter.deleted_at.is_(None))
    )
    chapter = await result.scalar_one_or_none()

    if not chapter:
        raise AppException(
            code=ErrorCode.CHAPTER_NOT_FOUND,
            message="章节不存在",
        )

    return ApiResponse(
        data=ChapterDetail(
            id=str(chapter.id),
            project_id=str(chapter.project_id),
            chapter_number=chapter.chapter_number,
            title=chapter.title,
            content=chapter.content,
            status=chapter.status,
            word_count=chapter.word_count,
            metadata=chapter.meta,
            citations=chapter.citations,
            version=chapter.version,
            edit_history=chapter.edit_history,
            created_at=chapter.created_at,
            updated_at=chapter.updated_at,
        )
    )


@router.put("/{chapter_id}", response_model=ApiResponse[ChapterDetail])
async def update_chapter(
    chapter_id: str,
    data: ChapterUpdate,
    db: AsyncSession = Depends(get_db),
):
    """
    更新章节。

    Args:
        chapter_id: 章节 ID
        data: 更新数据
    """
    result = await db.execute(
        select(Chapter)
        .where(Chapter.id == chapter_id)
        .where(Chapter.deleted_at.is_(None))
    )
    chapter = await result.scalar_one_or_none()

    if not chapter:
        raise AppException(
            code=ErrorCode.CHAPTER_NOT_FOUND,
            message="章节不存在",
        )

    # 更新字段
    if data.title is not None:
        chapter.title = data.title
    if data.content is not None:
        content_changed = data.content != chapter.content
        chapter.content = data.content
        # 更新字数
        chapter.word_count = len(data.content)
    else:
        content_changed = False
    if data.status is not None:
        chapter.status = data.status

    from datetime import datetime

    chapter.updated_at = datetime.utcnow()

    await db.commit()
    await db.refresh(chapter)

    # 手动编辑生成新版本
    if content_changed:
        version_service = ChapterVersionService(db)
        await version_service.create_version(
            project_id=str(chapter.project_id),
            chapter_id=str(chapter.id),
            content=chapter.content or "",
            generation_method="manual_edited",
            change_notes=data.change_notes,
        )
        await db.refresh(chapter)

        # 触发 RAG 自动索引（章节内容变更）
        try:
            from src.services.rag_index_service import auto_index_chapter

            await auto_index_chapter(
                project_id=str(chapter.project_id),
                chapter_number=chapter.chapter_number,
                db=db,
            )
            logger.info(f"RAG 自动索引完成: chapter_id={chapter_id}, chapter_number={chapter.chapter_number}")
        except Exception as e:
            logger.error(f"RAG 自动索引失败: chapter_id={chapter_id}, error={e}", exc_info=True)

    return ApiResponse(
        data=ChapterDetail(
            id=str(chapter.id),
            project_id=str(chapter.project_id),
            chapter_number=chapter.chapter_number,
            title=chapter.title,
            content=chapter.content,
            status=chapter.status,
            word_count=chapter.word_count,
            metadata=chapter.meta,
            citations=chapter.citations,
            version=chapter.version,
            edit_history=chapter.edit_history,
            created_at=chapter.created_at,
            updated_at=chapter.updated_at,
        )
    )


@router.get("/{chapter_id}/versions", response_model=PaginatedResponse[ChapterVersionDetail])
async def list_chapter_versions(
    chapter_id: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    db: AsyncSession = Depends(get_db),
):
    """获取章节版本历史。"""
    version_service = ChapterVersionService(db)

    all_versions = await version_service.get_version_history(chapter_id, limit=100)

    total = len(all_versions)
    start = (page - 1) * page_size
    end = start + page_size
    paginated_versions = all_versions[start:end]

    items = [ChapterVersionDetail.model_validate(v) for v in paginated_versions]

    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("/{chapter_id}/versions/revert", response_model=ApiResponse[ChapterVersionDetail])
async def revert_chapter_version(
    chapter_id: str,
    version_number: int,
    db: AsyncSession = Depends(get_db),
):
    """回滚章节到指定版本。"""
    version_service = ChapterVersionService(db)
    version = await version_service.revert_to_version(chapter_id, version_number)

    return ApiResponse(data=ChapterVersionDetail.model_validate(version))


@router.get("/{chapter_id}/export", response_class=Response)
async def export_chapter(
    chapter_id: str,
    format: str = Query("json", regex="^(json|markdown|text)$"),
    db: AsyncSession = Depends(get_db),
):
    """导出章节内容。"""
    result = await db.execute(
        select(Chapter)
        .where(Chapter.id == chapter_id)
        .where(Chapter.deleted_at.is_(None))
    )
    chapter = await result.scalar_one_or_none()

    if not chapter:
        raise AppException(
            code=ErrorCode.CHAPTER_NOT_FOUND,
            message="章节不存在",
        )

    # 获取最新质量报告（若存在）
    report_result = await db.execute(
        select(QualityReport)
        .where(QualityReport.chapter_id == chapter_id)
        .order_by(QualityReport.created_at.desc())
        .limit(1)
    )
    report = await report_result.scalar_one_or_none()
    quality_summary = None
    if report:
        quality_summary = {
            "report_id": report.id,
            "overall_score": report.overall_score,
            "is_passed": bool(report.is_passed),
            "needs_rewrite": bool(report.needs_rewrite),
            "dimension_scores": report.dimension_scores,
            "issues": report.issues,
            "created_at": report.created_at.isoformat() if report.created_at else None,
        }

    if format == "json":
        return JSONResponse(
            content={
                "chapter_id": str(chapter.id),
                "project_id": str(chapter.project_id),
                "chapter_number": chapter.chapter_number,
                "title": chapter.title,
                "content": chapter.content,
                "word_count": chapter.word_count,
                "version": chapter.version,
                "status": chapter.status,
                "metadata": chapter.meta,
                "citations": chapter.citations,
                "edit_history": chapter.edit_history,
                "quality_summary": quality_summary,
                "updated_at": chapter.updated_at.isoformat() if chapter.updated_at else None,
            }
        )
    elif format == "markdown":
        lines = [
            f"# 第 {chapter.chapter_number} 章：{chapter.title or ''}",
            "",
            f"- 版本: {chapter.version}",
            f"- 状态: {chapter.status or 'N/A'}",
            f"- 字数: {chapter.word_count or 0}",
            "",
        ]
        if quality_summary:
            lines.extend([
                "## 质量摘要",
                "",
                f"- 总分: {quality_summary['overall_score']}",
                f"- 是否通过: {'是' if quality_summary['is_passed'] else '否'}",
                f"- 需要重写: {'是' if quality_summary['needs_rewrite'] else '否'}",
                "",
            ])
        lines.extend([
            "## 正文",
            "",
            chapter.content or "",
        ])
        return Response(
            content="\n".join(lines),
            media_type="text/markdown",
            headers={"Content-Disposition": f"attachment; filename=chapter_{chapter.chapter_number}.md"},
        )
    else:
        text_lines = [
            f"第 {chapter.chapter_number} 章：{chapter.title or ''}",
            f"版本: {chapter.version}",
            f"状态: {chapter.status or 'N/A'}",
            f"字数: {chapter.word_count or 0}",
        ]
        if quality_summary:
            text_lines.extend([
                f"质量总分: {quality_summary['overall_score']}",
                f"是否通过: {'是' if quality_summary['is_passed'] else '否'}",
                f"需要重写: {'是' if quality_summary['needs_rewrite'] else '否'}",
            ])
        text_lines.extend(["", chapter.content or ""])
        return Response(
            content="\n".join(text_lines),
            media_type="text/plain",
            headers={"Content-Disposition": f"attachment; filename=chapter_{chapter.chapter_number}.txt"},
        )


@router.delete("/{chapter_id}")
async def delete_chapter(
    chapter_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    删除章节（软删除）。

    Args:
        chapter_id: 章节 ID
    """
    result = await db.execute(
        select(Chapter)
        .where(Chapter.id == chapter_id)
    )
    chapter = await result.scalar_one_or_none()

    if not chapter:
        raise AppException(
            code=ErrorCode.CHAPTER_NOT_FOUND,
            message="章节不存在",
        )

    # 软删除
    from datetime import datetime

    chapter.deleted_at = datetime.utcnow()
    await db.commit()

    return ApiResponse(data={"deleted": True})
