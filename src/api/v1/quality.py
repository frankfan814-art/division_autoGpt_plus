"""质量评审 API 路由。"""

import logging
from typing import Any

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from src.api.dependencies import get_db, require_auth_any
from src.schemas.base import ApiResponse, PaginatedResponse
from src.schemas.quality import (
    QualityReportDetail,
    QualityReportCreate,
    QualityRuleDetail,
    QualityRuleCreate,
    ReaderFeedbackDetail,
    ReaderFeedbackCreate,
    QualityMetricsResponse,
)
from src.models.quality_report import QualityReport, QualityRule, ReaderFeedback
from src.models.chapter import Chapter
from src.core.exceptions import ErrorCode, AppException
from src.services.quality_service import (
    QualityRuleService,
    QualityReportExportService,
    ReaderFeedbackService,
    QualityMetricsService,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/quality", tags=["quality"])


# ============ 质量报告 ============

@router.post("/reports", response_model=ApiResponse[QualityReportDetail])
async def create_quality_report(
    data: QualityReportCreate,
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_auth_any),
):
    """创建质量报告。"""
    # 获取章节
    chapter_result = await db.execute(
        select(Chapter).where(
            Chapter.project_id == project_id,
            Chapter.chapter_number == data.chapter_number,
        )
    )
    chapter = await chapter_result.scalar_one_or_none()

    if not chapter:
        raise AppException(
            code=ErrorCode.CHAPTER_NOT_FOUND,
            message=f"章节不存在: {data.chapter_number}",
        )

    # 创建报告
    import uuid
    report = QualityReport(
        id=str(uuid.uuid4()),
        project_id=project_id,
        chapter_id=str(chapter.id),
        chapter_number=data.chapter_number,
        overall_score=data.overall_score,
        dimension_scores=data.dimension_scores,
        issues=[issue.model_dump() for issue in data.issues],
        violated_rules=[rule.model_dump() for rule in data.violated_rules],
        suggestions=data.suggestions,
        is_passed=int(data.is_passed),
        needs_rewrite=int(data.needs_rewrite),
    )

    db.add(report)
    await db.commit()
    await db.refresh(report)

    return ApiResponse(data=QualityReportDetail.model_validate(report))


@router.get("/reports/{report_id}", response_model=ApiResponse[QualityReportDetail])
async def get_quality_report(
    report_id: str,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_auth_any),
):
    """获取质量报告详情。"""
    result = await db.execute(
        select(QualityReport).where(QualityReport.id == report_id)
    )
    report = await result.scalar_one_or_none()

    if not report:
        raise AppException(
            code=ErrorCode.NOT_FOUND,
            message=f"质量报告不存在: {report_id}",
        )

    return ApiResponse(data=QualityReportDetail.model_validate(report))


@router.get("/projects/{project_id}/reports", response_model=PaginatedResponse[QualityReportDetail])
async def list_quality_reports(
    project_id: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_auth_any),
):
    """获取项目质量报告列表。"""
    # 计算总数
    count_result = await db.execute(
        select(func.count(QualityReport.id)).where(
            QualityReport.project_id == project_id
        )
    )
    total = await count_result.scalar_one() or 0

    # 获取分页数据
    result = await db.execute(
        select(QualityReport)
        .where(QualityReport.project_id == project_id)
        .order_by(QualityReport.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    scalars_result = await result.scalars()

    reports = await scalars_result.all()

    items = [QualityReportDetail.model_validate(r) for r in reports]

    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/projects/{project_id}/metrics", response_model=ApiResponse[QualityMetricsResponse])
async def get_quality_metrics(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_auth_any),
):
    """获取项目质量指标。"""
    # 统计章节数
    chapter_count_result = await db.execute(
        select(func.count(Chapter.id)).where(
            Chapter.project_id == project_id,
            Chapter.deleted_at.is_(None),
        )
    )
    total_chapters = await chapter_count_result.scalar_one() or 0

    # 统计已评审章节数
    report_count_result = await db.execute(
        select(func.count(QualityReport.id)).where(
            QualityReport.project_id == project_id
        )
    )
    reviewed_chapters = await report_count_result.scalar_one() or 0

    # 计算平均分
    avg_score_result = await db.execute(
        select(func.avg(QualityReport.overall_score)).where(
            QualityReport.project_id == project_id
        )
    )
    average_score = await avg_score_result.scalar_one() or 0.0

    # 计算通过率
    passed_count_result = await db.execute(
        select(func.count(QualityReport.id)).where(
            QualityReport.project_id == project_id,
            QualityReport.is_passed == 1,
        )
    )
    passed_count = await passed_count_result.scalar_one() or 0
    passed_rate = (passed_count / reviewed_chapters * 100) if reviewed_chapters > 0 else 0.0

    # 获取常见问题
    issues_result = await db.execute(
        select(QualityReport).where(QualityReport.project_id == project_id)
    )
    scalars_result = await issues_result.scalars()

    reports = await scalars_result.all()

    issue_counts: dict[str, int] = {}
    for report in reports:
        if report.issues:
            for issue in report.issues:
                issue_type = issue.get("type", "unknown")
                issue_counts[issue_type] = issue_counts.get(issue_type, 0) + 1

    common_issues = [
        {"type": k, "count": v}
        for k, v in sorted(issue_counts.items(), key=lambda x: x[1], reverse=True)[:10]
    ]

    return ApiResponse(
        data=QualityMetricsResponse(
            project_id=project_id,
            total_chapters=total_chapters,
            reviewed_chapters=reviewed_chapters,
            average_score=round(average_score, 2),
            passed_rate=round(passed_rate, 2),
            common_issues=common_issues,
            improvement_trends=None,
        )
    )


# ============ 质量规则 ============

@router.post("/rules", response_model=ApiResponse[QualityRuleDetail])
async def create_quality_rule(
    data: QualityRuleCreate,
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_auth_any),
):
    """创建质量规则。"""
    import uuid
    rule = QualityRule(
        id=str(uuid.uuid4()),
        project_id=project_id,
        rule_id=data.rule_id,
        name=data.name,
        category=data.category,
        description=data.description,
        check_type=data.check_type,
        severity=data.severity,
        config=data.config,
        is_enabled=1,
        weight=data.weight,
    )

    db.add(rule)
    await db.commit()
    await db.refresh(rule)

    return ApiResponse(data=QualityRuleDetail.model_validate(rule))


@router.get("/projects/{project_id}/rules", response_model=PaginatedResponse[QualityRuleDetail])
async def list_quality_rules(
    project_id: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_auth_any),
):
    """获取项目质量规则列表。"""
    # 计算总数
    count_result = await db.execute(
        select(func.count(QualityRule.id)).where(
            QualityRule.project_id == project_id
        )
    )
    total = await count_result.scalar_one() or 0

    # 获取分页数据
    result = await db.execute(
        select(QualityRule)
        .where(QualityRule.project_id == project_id)
        .order_by(QualityRule.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    scalars_result = await result.scalars()

    rules = await scalars_result.all()

    items = [QualityRuleDetail.model_validate(r) for r in rules]

    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
    )


# ============ 读者反馈 ============

@router.post("/feedback", response_model=ApiResponse[ReaderFeedbackDetail])
async def create_reader_feedback(
    data: ReaderFeedbackCreate,
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_auth_any),
):
    """创建读者反馈。"""
    import uuid
    feedback = ReaderFeedback(
        id=str(uuid.uuid4()),
        project_id=project_id,
        chapter_id=data.chapter_id,
        source=data.source,
        rating=data.rating,
        feedback_text=data.feedback_text,
        sentiment=data.sentiment,
        tags=data.tags,
        is_processed=0,
    )

    db.add(feedback)
    await db.commit()
    await db.refresh(feedback)

    return ApiResponse(data=ReaderFeedbackDetail.model_validate(feedback))


@router.get("/projects/{project_id}/feedback", response_model=PaginatedResponse[ReaderFeedbackDetail])
async def list_reader_feedback(
    project_id: str,
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_auth_any),
):
    """获取项目读者反馈列表。"""
    # 计算总数
    count_result = await db.execute(
        select(func.count(ReaderFeedback.id)).where(
            ReaderFeedback.project_id == project_id
        )
    )
    total = await count_result.scalar_one() or 0

    # 获取分页数据
    result = await db.execute(
        select(ReaderFeedback)
        .where(ReaderFeedback.project_id == project_id)
        .order_by(ReaderFeedback.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    scalars_result = await result.scalars()

    feedback_list = await scalars_result.all()

    items = [ReaderFeedbackDetail.model_validate(f) for f in feedback_list]

    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
    )


# ============ 质量规则初始化 ============

@router.post("/projects/{project_id}/init-rules", response_model=ApiResponse[dict])
async def init_default_quality_rules(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_auth_any),
):
    """初始化项目默认质量规则。"""
    rule_service = QualityRuleService(db)
    rules = await rule_service.init_default_rules(project_id)

    return ApiResponse(
        data={
            "project_id": project_id,
            "initialized_rules": len(rules),
            "rule_ids": [r.rule_id for r in rules],
        }
    )


# ============ 质量报告导出 ============

@router.get("/reports/{report_id}/export", response_class=Response)
async def export_quality_report(
    report_id: str,
    format: str = Query("json", regex="^(json|markdown|text)$"),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_auth_any),
):
    """导出质量报告。"""
    export_service = QualityReportExportService(db)

    try:
        exported = await export_service.export_report(report_id, format)

        if format == "json":
            from fastapi.responses import JSONResponse
            return JSONResponse(content=exported)
        elif format == "markdown":
            return Response(
                content=exported,
                media_type="text/markdown",
                headers={"Content-Disposition": f"attachment; filename=report_{report_id}.md"},
            )
        else:  # text
            return Response(
                content=exported,
                media_type="text/plain",
                headers={"Content-Disposition": f"attachment; filename=report_{report_id}.txt"},
            )
    except AppException as e:
        raise e
    except Exception as e:
        raise AppException(
            code=ErrorCode.INTERNAL_ERROR,
            message=f"导出失败: {str(e)}",
        )


# ============ 读者反馈摘要 ============

@router.get("/projects/{project_id}/feedback-summary", response_model=ApiResponse[dict])
async def get_feedback_summary(
    project_id: str,
    limit: int = Query(50, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_auth_any),
):
    """获取项目读者反馈摘要。"""
    feedback_service = ReaderFeedbackService(db)
    summary = await feedback_service.get_feedback_summary(project_id, limit)

    return ApiResponse(data=summary)


# ============ 批量质量检查 ============

@router.post("/projects/{project_id}/batch-check", response_model=ApiResponse[dict])
async def batch_quality_check(
    project_id: str,
    chapter_numbers: list[int],
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_auth_any),
):
    """
    批量质量检查。

    对指定章节进行批量质量评分。
    """
    from src.services.quality_service import QualityScoringService

    scoring_service = QualityScoringService(db)
    results = []

    for chapter_num in chapter_numbers:
        # 获取章节
        chapter_result = await db.execute(
            select(Chapter).where(
                Chapter.project_id == project_id,
                Chapter.chapter_number == chapter_num,
            )
        )
        chapter = await chapter_result.scalar_one_or_none()

        if not chapter:
            results.append({
                "chapter_number": chapter_num,
                "success": False,
                "error": "章节不存在",
            })
            continue

        # 计算评分
        score_result = await scoring_service.calculate_score(
            chapter_id=str(chapter.id),
            content=chapter.content,
            context={"project_id": project_id},
        )

        results.append({
            "chapter_number": chapter_num,
            "success": True,
            "overall_score": score_result["overall_score"],
            "is_passed": score_result["is_passed"],
            "needs_rewrite": score_result["needs_rewrite"],
        })

    return ApiResponse(
        data={
            "project_id": project_id,
            "total_checked": len(chapter_numbers),
            "results": results,
            "summary": {
                "total": len(results),
                "passed": sum(1 for r in results if r.get("is_passed")),
                "failed": sum(1 for r in results if not r.get("is_passed")),
                "needs_rewrite": sum(1 for r in results if r.get("needs_rewrite")),
            },
        }
    )


# ============ 注意：章节版本接口已迁移 ============
#
# 章节版本管理接口已迁移至章节模块：
# - GET /chapters/{chapter_id}/versions - 获取章节版本历史
# - POST /chapters/{chapter_id}/versions/revert - 回滚章节到指定版本
#
# 请使用章节模块下的接口进行版本管理操作。
# 质量模块保留质量报告的创建、查询、审批和导出功能。
