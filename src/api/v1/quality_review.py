"""M14 质量审核 API 路由。

提供质量报告的人工批准流程和导出功能。
"""

import logging
import csv
from io import StringIO
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, Query, HTTPException, Response
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, desc

from src.api.dependencies import get_db, get_current_user
from src.schemas.base import ApiResponse, PaginatedResponse
from src.models.quality_report import QualityReport
from src.models.chapter import Chapter
from src.core.exceptions import AppException, ErrorCode

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/quality-review", tags=["m14"])


@router.get("/reports", response_model=ApiResponse[list])
async def list_reports(
    project_id: str = Query(..., description="项目 ID"),
    chapter_id: str | None = Query(None, description="章节 ID（可选）"),
    status: str | None = Query(None, description="状态过滤（可选）"),
    limit: int = Query(20, ge=1, le=100, description="返回数量限制"),
    offset: int = Query(0, ge=0, description="偏移量"),
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """获取质量报告列表。"""
    query = select(QualityReport).where(QualityReport.project_id == project_id)

    if chapter_id:
        query = query.where(QualityReport.chapter_id == chapter_id)

    if status:
        query = query.where(QualityReport.approval_status == status)

    query = query.order_by(desc(QualityReport.created_at))
    query = query.offset(offset).limit(limit)

    result = await db.execute(query)
    scalars_result = await result.scalars()

    reports = await scalars_result.all()

    return ApiResponse(data=[_report_to_dict(r) for r in reports])


@router.get("/reports/{report_id}", response_model=ApiResponse[dict])
async def get_report(
    report_id: str,
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """获取质量报告详情。"""
    result = await db.execute(
        select(QualityReport).where(QualityReport.id == report_id)
    )
    report = await result.scalar_one_or_none()

    if not report:
        raise HTTPException(status_code=404, detail="质量报告不存在")

    return ApiResponse(data=_report_to_dict(report))


@router.post("/reports/{report_id}/approve", response_model=ApiResponse[dict])
async def approve_report(
    report_id: str,
    notes: str | None = Query(None, description="批准备注"),
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """
    批准质量报告。

    将报告状态标记为已批准，并记录批准人和批准时间。
    """
    result = await db.execute(
        select(QualityReport).where(QualityReport.id == report_id)
    )
    report = await result.scalar_one_or_none()

    if not report:
        raise HTTPException(status_code=404, detail="质量报告不存在")

    # 更新状态
    report.approval_status = "approved"
    report.approved_by = str(user.id) if hasattr(user, 'id') else None
    report.approved_at = datetime.now()
    report.approval_notes = notes

    await db.commit()
    await db.refresh(report)

    logger.info(f"质量报告已批准: {report_id} by {user}")

    return ApiResponse(data=_report_to_dict(report))


@router.post("/reports/{report_id}/reject", response_model=ApiResponse[dict])
async def reject_report(
    report_id: str,
    reason: str = Query(..., description="拒绝原因"),
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """
    拒绝质量报告。

    将报告状态标记为已拒绝，并记录拒绝原因。
    """
    result = await db.execute(
        select(QualityReport).where(QualityReport.id == report_id)
    )
    report = await result.scalar_one_or_none()

    if not report:
        raise HTTPException(status_code=404, detail="质量报告不存在")

    # 更新状态
    report.approval_status = "rejected"
    report.rejected_by = str(user.id) if hasattr(user, 'id') else None
    report.rejected_at = datetime.now()
    report.rejection_reason = reason

    await db.commit()
    await db.refresh(report)

    logger.info(f"质量报告已拒绝: {report_id} - {reason}")

    return ApiResponse(data=_report_to_dict(report))


@router.get("/reports/export")
async def export_reports(
    project_id: str = Query(..., description="项目 ID"),
    format: str = Query("json", regex="^(json|csv|markdown)$", description="导出格式"),
    chapter_id: str | None = Query(None, description="章节 ID（可选）"),
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """
    导出质量报告。

    支持导出为 JSON、CSV 或 Markdown 格式。
    """
    query = select(QualityReport).where(QualityReport.project_id == project_id)

    if chapter_id:
        query = query.where(QualityReport.chapter_id == chapter_id)

    query = query.order_by(desc(QualityReport.created_at))

    result = await db.execute(query)
    scalars_result = await result.scalars()

    reports = await scalars_result.all()

    if format == "json":
        # JSON 格式
        data = [_report_to_dict(r) for r in reports]
        return ApiResponse(data=data)

    elif format == "csv":
        # CSV 格式
        output = StringIO()
        writer = csv.writer(output)

        # 写入表头
        writer.writerow([
            "ID", "章节号", "总分", "通过状态", "违规规则",
            "问题数量", "建议数量", "创建时间", "批准状态"
        ])

        # 写入数据
        for report in reports:
            writer.writerow([
                report.id,
                report.chapter_number,
                report.overall_score,
                "是" if report.is_passed else "否",
                ",".join(report.violated_rules or []),
                len(report.issues or []),
                len(report.suggestions or []),
                report.created_at.isoformat() if report.created_at else "",
                report.approval_status or "pending",
            ])

        # 返回 CSV 文件
        csv_content = output.getvalue()
        return Response(
            content=csv_content,
            media_type="text/csv",
            headers={
                "Content-Disposition": f"attachment; filename=quality_reports_{project_id}.csv"
            }
        )

    elif format == "markdown":
        # Markdown 格式
        lines = [
            f"# 质量报告 - 项目 {project_id}",
            f"",
            f"导出时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"报告数量: {len(reports)}",
            f"",
            f"## 报告列表",
            f"",
        ]

        for report in reports:
            lines.extend([
                f"### 第 {report.chapter_number} 章",
                f"",
                f"- **报告 ID**: {report.id}",
                f"- **总分**: {report.overall_score}",
                f"- **状态**: {'✓ 通过' if report.is_passed else '✗ 未通过'}",
                f"- **创建时间**: {report.created_at.isoformat() if report.created_at else 'N/A'}",
                f"",
            ])

            if report.dimension_scores:
                lines.append("#### 维度评分")
                for dimension, score in report.dimension_scores.items():
                    lines.append(f"- {dimension}: {score}")
                lines.append("")

            if report.violated_rules:
                lines.append("#### 违规规则")
                for rule in report.violated_rules:
                    lines.append(f"- {rule}")
                lines.append("")

            if report.issues:
                lines.append("#### 问题")
                for issue in report.issues[:5]:  # 最多显示5个
                    lines.append(f"- {issue}")
                lines.append("")

            lines.append("---")
            lines.append("")

        markdown_content = "\n".join(lines)
        return Response(
            content=markdown_content,
            media_type="text/markdown",
            headers={
                "Content-Disposition": f"attachment; filename=quality_reports_{project_id}.md"
            }
        )


@router.get("/statistics", response_model=ApiResponse[dict])
async def get_quality_statistics(
    project_id: str = Query(..., description="项目 ID"),
    db: AsyncSession = Depends(get_db),
    user = Depends(get_current_user),
):
    """
    获取质量统计信息。

    包括平均分、通过率、问题分布等统计数据。
    """
    # 获取所有报告
    result = await db.execute(
        select(QualityReport).where(QualityReport.project_id == project_id)
    )
    scalars_result = await result.scalars()

    reports = await scalars_result.all()

    if not reports:
        return ApiResponse(data={
            "project_id": project_id,
            "total_reports": 0,
            "message": "暂无质量报告",
        })

    # 计算统计数据
    total_reports = len(reports)
    passed_reports = sum(1 for r in reports if r.is_passed)
    total_score = sum(r.overall_score for r in reports)
    avg_score = total_score / total_reports if total_reports > 0 else 0

    # 按状态统计
    by_status = {
        "approved": sum(1 for r in reports if r.approval_status == "approved"),
        "rejected": sum(1 for r in reports if r.approval_status == "rejected"),
        "pending": sum(1 for r in reports if r.approval_status in ("pending", None)),
    }

    # 常见问题统计
    issue_counts: dict[str, int] = {}
    for report in reports:
        if report.issues:
            for issue in report.issues:
                if isinstance(issue, dict):
                    issue_type = issue.get("type", "unknown")
                else:
                    issue_type = str(issue)[:50]
                issue_counts[issue_type] = issue_counts.get(issue_type, 0) + 1

    # 常见违规规则
    rule_counts: dict[str, int] = {}
    for report in reports:
        if report.violated_rules:
            for rule in report.violated_rules:
                rule_counts[rule] = rule_counts.get(rule, 0) + 1

    return ApiResponse(data={
        "project_id": project_id,
        "total_reports": total_reports,
        "passed_reports": passed_reports,
        "pass_rate": passed_reports / total_reports if total_reports > 0 else 0,
        "average_score": round(avg_score, 2),
        "by_status": by_status,
        "common_issues": sorted(issue_counts.items(), key=lambda x: x[1], reverse=True)[:10],
        "common_violations": sorted(rule_counts.items(), key=lambda x: x[1], reverse=True)[:10],
    })


def _report_to_dict(report: QualityReport) -> dict[str, Any]:
    """将报告对象转换为字典。"""
    return {
        "id": report.id,
        "project_id": report.project_id,
        "chapter_id": report.chapter_id,
        "chapter_number": report.chapter_number,
        "overall_score": report.overall_score,
        "dimension_scores": report.dimension_scores or {},
        "issues": report.issues or [],
        "violated_rules": report.violated_rules or [],
        "suggestions": report.suggestions or [],
        "is_passed": bool(report.is_passed),
        "needs_rewrite": bool(report.needs_rewrite),
        "approval_status": report.approval_status or "pending",
        "approved_by": report.approved_by,
        "approved_at": report.approved_at.isoformat() if report.approved_at else None,
        "approval_notes": report.approval_notes,
        "rejected_by": report.rejected_by,
        "rejected_at": report.rejected_at.isoformat() if report.rejected_at else None,
        "rejection_reason": report.rejection_reason,
        "created_at": report.created_at.isoformat() if report.created_at else None,
        "updated_at": report.updated_at.isoformat() if report.updated_at else None,
    }
