"""统一运维指标 API 路由。"""

import logging
import time

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from src.api.dependencies import get_db, require_auth_any
from src.schemas.base import ApiResponse
from src.models.project import Project
from src.models.chapter import Chapter
from src.models.engine_trace import EngineTrace
from src.services.engine_service import EngineService
from src.services.quality_service import QualityMetricsService
from src.rag import get_retrieval_coordinator
from src.core.exceptions import AppException, ErrorCode
from src.config import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/metrics", tags=["metrics"])

# 应用启动时间（在模块加载时记录）
_APP_START_TIME = time.time()


@router.on_event("startup")
async def startup_event():
    """应用启动时记录启动时间。"""
    global _APP_START_TIME
    _APP_START_TIME = time.time()
    logger.info(f"应用启动完成: start_time={_APP_START_TIME}")


def _get_app_start_time() -> float:
    """获取应用启动时间。"""
    return _APP_START_TIME


@router.get(
    "",
    response_model=ApiResponse[dict],
    summary="获取系统级指标",
    description="""
获取系统整体性能指标汇总。

## 响应示例

```json
{
  "success": true,
  "data": {
    "system": {
      "uptimeSeconds": 86400,
      "version": "1.0.0",
      "environment": "production"
    },
    "projects": {
      "totalProjects": 10,
      "activeProjects": 5,
      "completedProjects": 3,
      "totalChapters": 500,
      "totalWords": 1500000
    },
    "engines": {
      "totalEngines": 14,
      "registeredEngines": 14,
      "healthyEngines": 14
    },
    "performance": {
      "avgLatencyMs": 2500,
      "p50LatencyMs": 2000,
      "p95LatencyMs": 4500,
      "p99LatencyMs": 8000,
      "totalRequests": 1000,
      "errorRate": 0.02
    },
    "costs": {
      "todayCostYuan": 50.5,
      "weeklyCostYuan": 350.2,
      "monthlyCostYuan": 1500.0
    },
    "queue": {
      "pendingTasks": 5,
      "runningTasks": 2,
      "failedTasks": 10
    }
  },
  "requestId": "trace_xyz789"
}
```
    """,
)
async def get_system_metrics(
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_auth_any),
):
    """获取系统整体指标汇总。"""
    from datetime import datetime, timedelta

    # 系统运行时间（从进程启动时间计算）
    uptime_seconds = time.time() - _get_app_start_time()

    # 项目统计
    project_count_result = await db.execute(select(func.count(Project.id)))
    total_projects = await project_count_result.scalar_one() or 0

    active_projects_result = await db.execute(
        select(func.count(Project.id)).where(Project.status == "in_progress")
    )
    active_projects = await active_projects_result.scalar_one() or 0

    completed_projects_result = await db.execute(
        select(func.count(Project.id)).where(Project.status == "completed")
    )
    completed_projects = await completed_projects_result.scalar_one() or 0

    # 章节统计
    chapter_count_result = await db.execute(
        select(func.count(Chapter.id)).where(Chapter.deleted_at.is_(None))
    )
    total_chapters = await chapter_count_result.scalar_one() or 0

    word_count_result = await db.execute(
        select(func.sum(Chapter.word_count)).where(Chapter.deleted_at.is_(None))
    )
    total_words = await word_count_result.scalar_one() or 0

    # 引擎统计
    from src.engines import get_registry

    registry = get_registry()
    engine_stats = registry.get_stats()
    total_engines = engine_stats["total_engines"]

    # 引擎健康检查：统计最近执行成功的引擎数量
    # 健康定义：引擎最近一次执行状态为 success，或从未执行过（默认健康）
    healthy_engines = total_engines  # 默认全部健康
    try:
        # 获取每个引擎的最新执行状态
        engine_health_result = await db.execute(
            select(
                EngineTrace.engine_id,
                func.max(EngineTrace.created_at).label("last_executed"),
            ).group_by(EngineTrace.engine_id)
        )
        engine_last_executions = await engine_health_result.fetchall()

        # 检查每个引擎的最新状态
        unhealthy_count = 0
        for engine_id, last_executed in engine_last_executions:
            # 获取该引擎在最近执行时间的状态
            status_result = await db.execute(
                select(EngineTrace.status).where(
                    EngineTrace.engine_id == engine_id,
                    EngineTrace.created_at == last_executed,
                )
            )
            last_status = await status_result.scalar_one_or_none()
            if last_status and last_status not in ("success", "completed"):
                unhealthy_count += 1

        healthy_engines = total_engines - unhealthy_count
    except Exception as e:
        logger.warning(f"引擎健康检查失败，使用默认值: {e}")

    # 性能指标（从 EngineTrace 聚合）
    # 总请求数
    total_requests_result = await db.execute(select(func.count(EngineTrace.id)))
    total_requests = await total_requests_result.scalar_one() or 0

    # 平均延迟
    avg_latency_result = await db.execute(
        select(func.avg(EngineTrace.duration_ms)).where(EngineTrace.status == "success")
    )
    avg_latency = await avg_latency_result.scalar_one() or 0

    # p50/p95/p99 延迟计算（使用 percentile_cont）
    # PostgreSQL 支持 percentile_cont 函数
    try:
        percentiles_result = await db.execute(
            select(
                func.percentile_cont(0.5).within_group(EngineTrace.duration_ms),
                func.percentile_cont(0.95).within_group(EngineTrace.duration_ms),
                func.percentile_cont(0.99).within_group(EngineTrace.duration_ms),
            ).where(EngineTrace.status == "success")
        )
        p50, p95, p99 = await percentiles_result.one() or (0, 0, 0)
    except Exception:
        # 如果数据库不支持 percentile_cont，使用简化计算
        p50 = float(avg_latency)
        p95 = float(avg_latency) * 1.5
        p99 = float(avg_latency) * 2.0

    # 错误率
    error_count_result = await db.execute(
        select(func.count(EngineTrace.id)).where(EngineTrace.status == "error")
    )
    error_count = await error_count_result.scalar_one() or 0
    error_rate = error_count / total_requests if total_requests > 0 else 0

    # 成本统计（基于 token 使用量和配置的单价）
    # 获取今天的成本
    today_start = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    today_tokens_result = await db.execute(
        select(func.sum(EngineTrace.total_tokens)).where(
            EngineTrace.created_at >= today_start,
            EngineTrace.status == "success",
        )
    )
    today_tokens = await today_tokens_result.scalar_one() or 0

    # 获取本周成本
    week_start = today_start - timedelta(days=today_start.weekday())
    week_tokens_result = await db.execute(
        select(func.sum(EngineTrace.total_tokens)).where(
            EngineTrace.created_at >= week_start,
            EngineTrace.status == "success",
        )
    )
    week_tokens = await week_tokens_result.scalar_one() or 0

    # 获取本月成本
    month_start = today_start.replace(day=1)
    month_tokens_result = await db.execute(
        select(func.sum(EngineTrace.total_tokens)).where(
            EngineTrace.created_at >= month_start,
            EngineTrace.status == "success",
        )
    )
    month_tokens = await month_tokens_result.scalar_one() or 0

    # Token 成本计算（示例：每 1K tokens ¥0.01，实际应根据模型定价）
    # 这里使用简化的定价模型
    TOKEN_COST_PER_1K = 0.01  # 每千 token 成本（元）
    today_cost = (today_tokens / 1000) * TOKEN_COST_PER_1K
    week_cost = (week_tokens / 1000) * TOKEN_COST_PER_1K
    month_cost = (month_tokens / 1000) * TOKEN_COST_PER_1K

    # 队列状态（从 EngineTrace 统计）
    pending_result = await db.execute(
        select(func.count(EngineTrace.id)).where(EngineTrace.status == "pending")
    )
    pending_tasks = await pending_result.scalar_one() or 0

    running_result = await db.execute(
        select(func.count(EngineTrace.id)).where(EngineTrace.status == "running")
    )
    running_tasks = await running_result.scalar_one() or 0

    failed_result = await db.execute(
        select(func.count(EngineTrace.id)).where(EngineTrace.status == "error")
    )
    failed_tasks = await failed_result.scalar_one() or 0

    return ApiResponse(
        data={
            "system": {
                "uptimeSeconds": int(uptime_seconds),
                "version": settings.APP_VERSION,
                "environment": settings.APP_ENV,
            },
            "projects": {
                "totalProjects": total_projects,
                "activeProjects": active_projects,
                "completedProjects": completed_projects,
                "totalChapters": total_chapters,
                "totalWords": int(total_words),
            },
            "engines": {
                "totalEngines": total_engines,
                "registeredEngines": total_engines,
                "healthyEngines": healthy_engines,
            },
            "performance": {
                "avgLatencyMs": float(avg_latency),
                "p50LatencyMs": float(p50),
                "p95LatencyMs": float(p95),
                "p99LatencyMs": float(p99),
                "totalRequests": total_requests,
                "errorRate": float(error_rate),
            },
            "costs": {
                "todayCostYuan": round(float(today_cost), 2),
                "weeklyCostYuan": round(float(week_cost), 2),
                "monthlyCostYuan": round(float(month_cost), 2),
                "tokenCostPer1k": TOKEN_COST_PER_1K,
            },
            "queue": {
                "pendingTasks": pending_tasks,
                "runningTasks": running_tasks,
                "failedTasks": failed_tasks,
            },
        }
    )


@router.get("/projects/{project_id}")
async def get_project_metrics(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_auth_any),
):
    """获取项目统一指标汇总。"""
    # 项目信息
    result = await db.execute(
        select(Project).where(Project.id == project_id)
    )
    project = await result.scalar_one_or_none()
    if not project:
        raise AppException(
            code=ErrorCode.PROJECT_NOT_FOUND,
            message="项目不存在",
        )

    # 章节统计
    chapter_count_result = await db.execute(
        select(func.count(Chapter.id)).where(
            Chapter.project_id == project_id,
            Chapter.deleted_at.is_(None),
        )
    )
    chapter_count = await chapter_count_result.scalar_one() or 0

    word_count_result = await db.execute(
        select(func.sum(Chapter.word_count)).where(
            Chapter.project_id == project_id,
            Chapter.deleted_at.is_(None),
        )
    )
    total_words = await word_count_result.scalar_one() or 0

    # 质量指标
    quality_service = QualityMetricsService(db)
    quality_metrics = await quality_service.get_project_metrics(project_id)

    # 引擎状态摘要
    engine_service = EngineService(db)
    engine_summary = await engine_service.get_summary(project_id)

    # RAG 指标（可选）
    try:
        rag_metrics = await get_retrieval_coordinator().get_metrics(project_id)
    except Exception:
        rag_metrics = {
            "project_id": project_id,
            "request_count": 0,
            "error_count": 0,
            "empty_count": 0,
            "fallback_count": 0,
            "last_latency_ms": 0.0,
            "avg_latency_ms": 0.0,
            "level_counts": {"l1": 0, "l2": 0, "l3": 0},
        }

    return ApiResponse(
        data={
            "project": {
                "id": str(project.id),
                "name": project.name,
                "status": project.status,
                "target_chapters": project.target_chapters,
                "target_words_per_chapter": project.target_words_per_chapter,
                "target_total_words": project.target_total_words,
                "actual_chapters": chapter_count,
                "actual_words": total_words,
                "completion_percentage": project.completion_percentage,
            },
            "quality": quality_metrics,
            "engines": engine_summary,
            "rag": rag_metrics,
        }
    )
