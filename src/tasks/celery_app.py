"""Celery 应用配置。"""

import os
from datetime import datetime
from celery import Celery

from src.config import settings

# Celery 配置
celery_config = {
    "broker_url": settings.REDIS_URL,
    "result_backend": settings.REDIS_URL,
    "task_serializer": "json",
    "accept_content": ["json"],
    "result_serializer": "json",
    "timezone": "Asia/Shanghai",
    "enable_utc": True,
    "task_track_started": True,
    "task_time_limit": 30 * 60,  # 30 分钟超时
    "task_soft_time_limit": 25 * 60,  # 25 分钟软超时
    "worker_prefetch_multiplier": 1,  # 每次只取一个任务，避免长时间任务阻塞
    "worker_max_tasks_per_child": 100,  # 每 100 个任务重启 worker
    "task_acks_late": True,  # 任务执行完毕后才确认
    "task_reject_on_worker_lost": True,  # worker 丢失时拒绝任务
}

# 创建 Celery 应用
celery_app = Celery("novel_ai")
celery_app.config_from_object(celery_config)

# 自动发现任务
celery_app.autodiscover_tasks(["src.tasks"])


@celery_app.on_after_configure.connect
def setup_periodic_tasks(sender, **kwargs):
    """设置周期性任务。"""
    from celery.schedules import crontab

    # 每小时清理过期的 trace 数据
    sender.add_periodic_task(
        crontab(minute=0),
        cleanup_expired_traces.s(),
        name="清理过期 trace 数据",
    )

    # 每天凌晨统计成本数据
    sender.add_periodic_task(
        crontab(hour=0, minute=0),
        aggregate_daily_cost.s(),
        name="统计每日成本",
    )


@celery_app.task
def cleanup_expired_traces():
    """清理过期的 trace 数据。"""
    from src.db.session import SessionLocal
    from datetime import datetime, timedelta
    from sqlalchemy import delete, select

    async def _cleanup():
        async with SessionLocal() as session:
            # 删除 30 天前的 trace
            cutoff_date = datetime.now() - timedelta(days=30)

            # 导入 EngineTrace 模型并执行删除
            from src.models.engine_trace import EngineTrace

            stmt = delete(EngineTrace).where(EngineTrace.created_at < cutoff_date)
            result = await session.execute(stmt)
            deleted_count = result.rowcount
            await session.commit()

            return deleted_count

    import asyncio
    deleted_count = asyncio.run(_cleanup())
    return {"deleted": deleted_count, "status": "success"}


@celery_app.task
def aggregate_daily_cost():
    """统计每日成本。"""
    from src.db.session import SessionLocal
    from datetime import date, timedelta
    from sqlalchemy import select, func

    async def _aggregate():
        async with SessionLocal() as session:
            # 统计昨天的成本
            yesterday = date.today() - timedelta(days=1)
            yesterday_start = datetime.combine(yesterday, datetime.min.time())
            yesterday_end = datetime.combine(yesterday, datetime.max.time())

            # 导入 EngineTrace 模型并统计成本
            from src.models.engine_trace import EngineTrace

            # 查询昨天的所有追踪记录
            stmt = select(EngineTrace).where(
                EngineTrace.created_at >= yesterday_start,
                EngineTrace.created_at <= yesterday_end,
                EngineTrace.status == "success",
            )

            result = await session.execute(stmt)
            scalars_result = await result.scalars()
            traces = await scalars_result.all()

            # 统计总 token 数和成本
            total_tokens = sum(trace.total_tokens for trace in traces)
            total_cost = 0.0

            # 根据 token 数计算成本（以千次为单位的简化计算）
            # 实际成本应根据 LLM 提供商的定价表计算
            from src.config import settings

            # 假设每千次 token 成本（元）
            cost_per_1k_tokens = 0.001  # 可根据实际情况调整
            total_cost = (total_tokens / 1000) * cost_per_1k_tokens

            # 按引擎分组统计
            engine_stats = {}
            for trace in traces:
                engine_id = trace.engine_id
                if engine_id not in engine_stats:
                    engine_stats[engine_id] = {
                        "total_tokens": 0,
                        "request_count": 0,
                    }
                engine_stats[engine_id]["total_tokens"] += trace.total_tokens
                engine_stats[engine_id]["request_count"] += 1

            return {
                "total_cost": round(total_cost, 4),
                "total_tokens": total_tokens,
                "request_count": len(traces),
                "engine_stats": engine_stats,
            }

    import asyncio
    stats = asyncio.run(_aggregate())
    return {
        "date": str(date.today() - timedelta(days=1)),
        "total_cost": stats["total_cost"],
        "total_tokens": stats["total_tokens"],
        "request_count": stats["request_count"],
        "engine_stats": stats["engine_stats"],
    }


# ============================================================================
# 一键生成全量流水线任务
# ============================================================================

# 引擎执行顺序（按依赖关系）
ENGINE_ORDER = [
    # 基础设定层 (M01-M07)
    "engine.project-position",      # M01
    "engine.theme",                 # M02
    "engine.world-rule",            # M03
    "engine.cultivation",           # M04
    "engine.golden-finger",         # M05
    "engine.treasure",              # M06
    "engine.faction",               # M07
    # 规划层 (M08-M12)
    "engine.timeline",              # M08
    "engine.volume-structure",      # M09
    "engine.character-state",       # M10
    "engine.foreshadowing",         # M11
    "engine.chapter-spec",          # M12
]

# 章节生成相关引擎
CHAPTER_ENGINES = [
    "engine.chapter-generation",    # M13
    "engine.quality-review",        # M14
]


def _get_redis_key(project_id: str) -> str:
    """获取流水线状态的 Redis key。"""
    return f"pipeline:status:{project_id}"


async def _update_pipeline_status(
    project_id: str,
    status: str,
    current_phase: str = "",
    current_engine: str | None = None,
    engines: list | None = None,
    chapters_total: int = 0,
    chapters_completed: int = 0,
    error: str | None = None,
) -> None:
    """更新流水线状态到 Redis。"""
    import json
    from src.db.redis import get_redis

    redis = await get_redis()
    key = _get_redis_key(project_id)

    status_data = {
        "projectId": project_id,
        "status": status,
        "currentPhase": current_phase,
        "currentEngine": current_engine,
        "engines": engines or [],
        "chaptersTotal": chapters_total,
        "chaptersCompleted": chapters_completed,
        "startedAt": datetime.now().isoformat() if status == "running" else None,
        "completedAt": datetime.now().isoformat() if status in ("completed", "failed", "cancelled") else None,
        "error": error,
    }

    await redis.set(key, json.dumps(status_data, ensure_ascii=False))
    # 设置过期时间为 7 天
    await redis.expire(key, 7 * 24 * 60 * 60)


async def _get_pipeline_status(project_id: str) -> dict | None:
    """从 Redis 获取流水线状态。"""
    import json
    from src.db.redis import get_redis

    redis = await get_redis()
    key = _get_redis_key(project_id)

    data = await redis.get(key)
    if data:
        return json.loads(data)
    return None


async def _execute_single_engine(
    db,
    project_id: str,
    engine_id: str,
    engine_index: int,
    total_engines: int,
    input_data: dict | None = None,
) -> dict:
    """执行单个引擎并更新进度。"""
    from src.engines import get_registry, EngineTask, TaskContext
    from src.services import get_llm_client
    from src.prompts import get_prompt_builder
    from uuid import uuid4

    registry = get_registry()
    llm_client = get_llm_client()
    prompt_builder = get_prompt_builder()

    engine = registry.get_instance(
        engine_id,
        llm_client=llm_client,
        prompt_builder=prompt_builder,
    )

    if not engine:
        raise RuntimeError(f"引擎不存在: {engine_id}")

    # 构建任务上下文
    context = TaskContext(project_id=project_id)

    # 创建任务
    task = EngineTask(
        task_id=str(uuid4()),
        type=engine_id.replace("engine.", ""),
        input=input_data or {},
        context=context,
    )

    # 更新进度: 正在执行
    status = await _get_pipeline_status(project_id) or {}
    engines_status = status.get("engines", [])

    # 找到或创建引擎状态
    engine_status = None
    for es in engines_status:
        if es.get("engineId") == engine_id:
            engine_status = es
            break

    if not engine_status:
        engine_status = {
            "engineId": engine_id,
            "engineName": engine.engine_name if hasattr(engine, "engine_name") else engine_id,
            "status": "running",
            "startedAt": datetime.now().isoformat(),
        }
        engines_status.append(engine_status)
    else:
        engine_status["status"] = "running"
        engine_status["startedAt"] = datetime.now().isoformat()

    await _update_pipeline_status(
        project_id=project_id,
        status="running",
        current_phase=_get_phase_by_engine(engine_id),
        current_engine=engine_id,
        engines=engines_status,
        chapters_total=status.get("chaptersTotal", 0),
        chapters_completed=status.get("chaptersCompleted", 0),
    )

    # 执行引擎
    result = await engine.execute(task)

    # 更新引擎状态
    if result.success:
        engine_status["status"] = "completed"
        engine_status["completedAt"] = datetime.now().isoformat()
        engine_status["error"] = None
    else:
        engine_status["status"] = "failed"
        engine_status["completedAt"] = datetime.now().isoformat()
        engine_status["error"] = result.error

    # 更新总进度
    await _update_pipeline_status(
        project_id=project_id,
        status="running",
        current_phase=_get_phase_by_engine(engine_id),
        current_engine=engine_id,
        engines=engines_status,
        chapters_total=status.get("chaptersTotal", 0),
        chapters_completed=status.get("chaptersCompleted", 0),
    )

    return {
        "engine_id": engine_id,
        "success": result.success,
        "output": result.output,
        "error": result.error,
    }


def _get_phase_by_engine(engine_id: str) -> str:
    """根据引擎 ID 获取当前阶段。"""
    if engine_id in ENGINE_ORDER[:7]:
        return "foundation"
    elif engine_id in ENGINE_ORDER[7:]:
        return "planning"
    elif engine_id in CHAPTER_ENGINES:
        return "generation"
    return "unknown"


@celery_app.task(bind=True)
def run_full_pipeline(self, project_id: str, start_from_engine: str | None = None, target_chapters: int | None = None):
    """
    执行完整流水线 (M01→M14)。

    Args:
        project_id: 项目 ID
        start_from_engine: 从哪个引擎开始（可选，默认 M01）
        target_chapters: 目标章节数（可选，默认使用项目配置）
    """
    import asyncio
    from src.db.session import SessionLocal
    from src.models.project import Project
    from sqlalchemy import select

    async def _run():
        async with SessionLocal() as db:
            try:
                # 1. 获取项目信息
                result = await db.execute(
                    select(Project).where(Project.id == project_id)
                )
                project = await result.scalar_one_or_none()

                if not project:
                    await _update_pipeline_status(
                        project_id=project_id,
                        status="failed",
                        error=f"项目不存在: {project_id}",
                    )
                    return {"success": False, "error": f"项目不存在: {project_id}"}

                # 2. 确定目标章节数
                chapters_total = target_chapters or project.target_chapters or 200

                # 3. 初始化状态
                await _update_pipeline_status(
                    project_id=project_id,
                    status="running",
                    current_phase="foundation",
                    current_engine=None,
                    engines=[],
                    chapters_total=chapters_total,
                    chapters_completed=0,
                )

                # 4. 确定起始引擎
                start_index = 0
                if start_from_engine:
                    for i, eid in enumerate(ENGINE_ORDER):
                        if eid == start_from_engine or start_from_engine.upper() in eid.upper():
                            start_index = i
                            break

                # 5. 执行基础设定层和规划层引擎 (M01-M12)
                for i, engine_id in enumerate(ENGINE_ORDER[start_index:], start=start_index):
                    engine_result = await _execute_single_engine(
                        db=db,
                        project_id=project_id,
                        engine_id=engine_id,
                        engine_index=i,
                        total_engines=len(ENGINE_ORDER),
                    )

                    if not engine_result["success"]:
                        await _update_pipeline_status(
                            project_id=project_id,
                            status="failed",
                            current_phase=_get_phase_by_engine(engine_id),
                            current_engine=engine_id,
                            error=f"引擎 {engine_id} 执行失败: {engine_result['error']}",
                        )
                        return {
                            "success": False,
                            "error": f"引擎 {engine_id} 执行失败",
                            "details": engine_result["error"],
                        }

                # 6. 批量生成章节 (M13-M14)
                from src.services.pipeline import GenerationPipeline

                pipeline = GenerationPipeline(db, project_id)
                chapters_completed = 0

                # 获取已完成的章节数
                from src.models.chapter import Chapter
                from sqlalchemy import func

                count_result = await db.execute(
                    select(func.count(Chapter.id)).where(
                        Chapter.project_id == project_id,
                        Chapter.deleted_at.is_(None),
                    )
                )
                chapters_completed = (await count_result.scalar_one()) or 0

                # 更新状态为生成阶段
                status = await _get_pipeline_status(project_id) or {}
                await _update_pipeline_status(
                    project_id=project_id,
                    status="running",
                    current_phase="generation",
                    current_engine="engine.chapter-generation",
                    engines=status.get("engines", []),
                    chapters_total=chapters_total,
                    chapters_completed=chapters_completed,
                )

                # 生成每一章
                for chapter_num in range(chapters_completed + 1, chapters_total + 1):
                    try:
                        chapter_result = await pipeline.generate_chapter(
                            chapter_number=chapter_num,
                            context={},
                            config={},
                            include_quality=True,
                        )

                        chapters_completed += 1

                        # 更新进度
                        status = await _get_pipeline_status(project_id) or {}
                        await _update_pipeline_status(
                            project_id=project_id,
                            status="running",
                            current_phase="generation",
                            current_engine=f"M13/M14 第{chapter_num}章",
                            engines=status.get("engines", []),
                            chapters_total=chapters_total,
                            chapters_completed=chapters_completed,
                        )

                    except Exception as e:
                        # 记录失败但继续
                        import logging
                        logging.error(f"生成第 {chapter_num} 章失败: {e}")
                        # 可以选择是否继续

                # 7. 完成
                status = await _get_pipeline_status(project_id) or {}
                await _update_pipeline_status(
                    project_id=project_id,
                    status="completed",
                    current_phase="completed",
                    current_engine=None,
                    engines=status.get("engines", []),
                    chapters_total=chapters_total,
                    chapters_completed=chapters_completed,
                )

                return {
                    "success": True,
                    "project_id": project_id,
                    "chapters_generated": chapters_completed,
                }

            except Exception as e:
                import traceback
                import logging
                logging.error(f"流水线执行失败: {e}\n{traceback.format_exc()}")

                await _update_pipeline_status(
                    project_id=project_id,
                    status="failed",
                    error=str(e),
                )

                return {
                    "success": False,
                    "error": str(e),
                }

    return asyncio.run(_run())


@celery_app.task
def get_pipeline_status_task(project_id: str) -> dict:
    """获取流水线状态任务。"""
    import asyncio

    async def _get():
        status = await _get_pipeline_status(project_id)
        return status or {
            "projectId": project_id,
            "status": "idle",
            "currentPhase": "",
            "currentEngine": None,
            "engines": [],
            "chaptersTotal": 0,
            "chaptersCompleted": 0,
        }

    return asyncio.run(_get())


@celery_app.task
def cancel_pipeline_task(project_id: str) -> dict:
    """取消流水线任务。"""
    import asyncio

    async def _cancel():
        await _update_pipeline_status(
            project_id=project_id,
            status="cancelled",
            error="用户取消",
        )
        return {"success": True, "project_id": project_id}

    return asyncio.run(_cancel())
