"""Celery 应用配置。"""

import os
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
            traces = result.scalars().all()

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
