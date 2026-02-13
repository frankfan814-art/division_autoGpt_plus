"""成本追踪器 - CostTracker。

用于追踪和分析 LLM 调用成本。
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any

import redis.asyncio as redis

from src.config import settings
from src.db.session import get_session

logger = logging.getLogger(__name__)


class ModelTier(str, Enum):
    """模型层级。"""

    CREATIVE = "creative"  # 创意模型（最贵）
    STANDARD = "standard"  # 标准模型
    FAST = "fast"  # 快速模型（最便宜）
    EMBEDDING = "embedding"  # 向量模型


# 模型定价（每 1K tokens 的价格，单位：元）
MODEL_PRICING = {
    # 阿里云百炼模型定价（示例价格，需根据实际情况调整）
    ModelTier.CREATIVE: {
        "input": 0.12,  # 输入价格
        "output": 0.12,  # 输出价格
    },
    ModelTier.STANDARD: {
        "input": 0.004,
        "output": 0.006,
    },
    ModelTier.FAST: {
        "input": 0.0001,
        "output": 0.0002,
    },
    ModelTier.EMBEDDING: {
        "input": 0.0001,
        "output": 0,
    },
}

# 模型名到层级的映射
MODEL_TIER_MAPPING = {
    "qwen3-max": ModelTier.CREATIVE,
    "qwen-plus": ModelTier.STANDARD,
    "qwen-flash": ModelTier.FAST,
    "qwen-turbo": ModelTier.FAST,
    "text-embedding-v4": ModelTier.EMBEDDING,
    "text-embedding-v3": ModelTier.EMBEDDING,
}


@dataclass
class CostRecord:
    """成本记录。"""

    timestamp: datetime
    model: str
    tier: ModelTier
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    cost: float
    project_id: str | None = None
    engine_id: str | None = None
    chapter_number: int | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        """转换为字典。"""
        return {
            "timestamp": self.timestamp.isoformat(),
            "model": self.model,
            "tier": self.tier.value,
            "prompt_tokens": self.prompt_tokens,
            "completion_tokens": self.completion_tokens,
            "total_tokens": self.total_tokens,
            "cost": round(self.cost, 6),
            "project_id": self.project_id,
            "engine_id": self.engine_id,
            "chapter_number": self.chapter_number,
            "metadata": self.metadata,
        }


class CostTracker:
    """
    成本追踪器。

    功能：
    - 记录每次 LLM 调用的成本
    - 聚合统计成本
    - 成本预警
    - 导出成本报告
    """

    def __init__(self) -> None:
        """初始化成本追踪器。"""
        self._redis: redis.Redis | None = None
        self._local_records: list[CostRecord] = []

    async def _get_redis(self) -> redis.Redis:
        """获取 Redis 连接。"""
        if self._redis is None:
            self._redis = redis.from_url(
                settings.REDIS_URL,
                encoding="utf-8",
                decode_responses=True,
            )
        return self._redis

    def _get_model_tier(self, model: str) -> ModelTier:
        """获取模型层级。"""
        return MODEL_TIER_MAPPING.get(model, ModelTier.STANDARD)

    def _calculate_cost(
        self,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
    ) -> float:
        """
        计算调用成本。

        Args:
            model: 模型名称
            prompt_tokens: 输入 token 数
            completion_tokens: 输出 token 数

        Returns:
            成本（元）
        """
        tier = self._get_model_tier(model)
        pricing = MODEL_PRICING.get(tier, MODEL_PRICING[ModelTier.STANDARD])

        input_cost = (prompt_tokens / 1000) * pricing["input"]
        output_cost = (completion_tokens / 1000) * pricing["output"]

        return input_cost + output_cost

    async def track(
        self,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
        project_id: str | None = None,
        engine_id: str | None = None,
        chapter_number: int | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> CostRecord:
        """
        记录一次 LLM 调用的成本。

        Args:
            model: 模型名称
            prompt_tokens: 输入 token 数
            completion_tokens: 输出 token 数
            project_id: 项目 ID
            engine_id: 引擎 ID
            chapter_number: 章节号
            metadata: 额外元数据

        Returns:
            成本记录
        """
        total_tokens = prompt_tokens + completion_tokens
        tier = self._get_model_tier(model)
        cost = self._calculate_cost(model, prompt_tokens, completion_tokens)

        record = CostRecord(
            timestamp=datetime.now(),
            model=model,
            tier=tier,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            cost=cost,
            project_id=project_id,
            engine_id=engine_id,
            chapter_number=chapter_number,
            metadata=metadata or {},
        )

        # 保存到本地记录
        self._local_records.append(record)

        # 异步保存到 Redis
        try:
            r = await self._get_redis()
            key = f"cost:records:{project_id or 'global'}"

            # 使用 Redis Hash 存储
            record_id = f"{int(record.timestamp.timestamp())}"
            await r.hset(
                key,
                record_id,
                __import__('json').dumps(record.to_dict()),
            )

            # 更新聚合统计
            await self._update_aggregates(record, r)

            # 设置过期时间（30天）
            await r.expire(key, 30 * 24 * 3600)

        except Exception as e:
            logger.warning(f"保存成本记录到 Redis 失败: {e}")

        return record

    async def _update_aggregates(
        self,
        record: CostRecord,
        r: redis.Redis,
    ) -> None:
        """更新聚合统计数据。"""
        # 项目级别统计
        if record.project_id:
            project_key = f"cost:aggregate:project:{record.project_id}"

            await r.hincrbyfloat(project_key, "total_cost", record.cost)
            await r.hincrby(project_key, "total_tokens", record.total_tokens)
            await r.hincrby(project_key, "total_calls", 1)

            # 按模型层级统计
            tier_key = f"cost:aggregate:project:{record.project_id}:tier:{record.tier.value}"
            await r.hincrbyfloat(tier_key, "total_cost", record.cost)
            await r.hincrby(tier_key, "total_tokens", record.total_tokens)
            await r.hincrby(tier_key, "total_calls", 1)

            # 按引擎统计
            if record.engine_id:
                engine_key = f"cost:aggregate:project:{record.project_id}:engine:{record.engine_id}"
                await r.hincrbyfloat(engine_key, "total_cost", record.cost)
                await r.hincrby(engine_key, "total_tokens", record.total_tokens)
                await r.hincrby(engine_key, "total_calls", 1)

            # 按章节统计
            if record.chapter_number is not None:
                chapter_key = f"cost:aggregate:project:{record.project_id}:chapter:{record.chapter_number}"
                await r.hincrbyfloat(chapter_key, "total_cost", record.cost)
                await r.hincrby(chapter_key, "total_tokens", record.total_tokens)

    async def get_project_cost(
        self,
        project_id: str,
    ) -> dict[str, Any]:
        """
        获取项目成本统计。

        Args:
            project_id: 项目 ID

        Returns:
            成本统计
        """
        try:
            r = await self._get_redis()
            project_key = f"cost:aggregate:project:{project_id}"
            data = await r.hgetall(project_key)

            if not data:
                return {
                    "project_id": project_id,
                    "total_cost": 0.0,
                    "total_tokens": 0,
                    "total_calls": 0,
                    "by_tier": {},
                    "by_engine": {},
                    "by_chapter": {},
                }

            # 获取详细统计
            tier_stats = {}
            engine_stats = {}
            chapter_stats = {}

            # 按层级统计
            try:
                for tier in ModelTier:
                    tier_key = f"cost:aggregate:project:{project_id}:tier:{tier.value}"
                    tier_data = await r.hgetall(tier_key)
                    if tier_data:
                        tier_stats[tier.value] = {
                            "total_cost": float(tier_data.get("total_cost", 0)),
                            "total_tokens": int(tier_data.get("total_tokens", 0)),
                            "total_calls": int(tier_data.get("total_calls", 0)),
                        }
            except Exception as tier_error:
                logger.warning(f"获取层级统计失败: {tier_error}")

            return {
                "project_id": project_id,
                "total_cost": float(data.get("total_cost", 0)),
                "total_tokens": int(data.get("total_tokens", 0)),
                "total_calls": int(data.get("total_calls", 0)),
                "by_tier": tier_stats,
                "by_engine": engine_stats,
                "by_chapter": chapter_stats,
            }

        except Exception as e:
            logger.warning(f"获取项目成本统计失败: {e}")
            # 即使出错也返回完整的结构，而不是只有 error 键
            return {
                "project_id": project_id,
                "total_cost": 0.0,
                "total_tokens": 0,
                "total_calls": 0,
                "by_tier": {},
                "by_engine": {},
                "by_chapter": {},
                "error": str(e),
            }

    async def check_budget_alert(
        self,
        project_id: str,
        budget_limit: float | None = None,
    ) -> dict[str, Any] | None:
        """
        检查预算预警。

        Args:
            project_id: 项目 ID
            budget_limit: 预算限制（可选，默认使用配置）

        Returns:
            预警信息，如果没有超预算则返回 None
        """
        if budget_limit is None:
            budget_limit = settings.COST_BUDGET_DAILY

        stats = await self.get_project_cost(project_id)
        current_cost = stats.get("total_cost", 0)

        if current_cost >= budget_limit:
            return {
                "alert_type": "budget_exceeded",
                "project_id": project_id,
                "current_cost": current_cost,
                "budget_limit": budget_limit,
                "over_budget": current_cost - budget_limit,
                "message": f"项目成本超预算: 当前 {current_cost:.2f} 元，预算 {budget_limit:.2f} 元",
            }
        elif current_cost >= budget_limit * 0.8:
            return {
                "alert_type": "budget_warning",
                "project_id": project_id,
                "current_cost": current_cost,
                "budget_limit": budget_limit,
                "remaining": budget_limit - current_cost,
                "message": f"项目成本接近预算: 当前 {current_cost:.2f} 元，预算 {budget_limit:.2f} 元",
            }

        return None

    async def get_daily_cost(
        self,
        project_id: str | None = None,
        date: datetime | None = None,
    ) -> dict[str, Any]:
        """
        获取每日成本统计。

        Args:
            project_id: 项目 ID（可选）
            date: 日期（可选，默认今天）

        Returns:
            每日成本统计
        """
        if date is None:
            date = datetime.now()

        # 获取 Redis 中存储的成本记录
        # 这里简化处理，实际应该从时间序列数据库获取
        try:
            r = await self._get_redis()

            if project_id:
                stats = await self.get_project_cost(project_id)
                return {
                    "date": date.strftime("%Y-%m-%d"),
                    "project_id": project_id,
                    **stats,
                }
            else:
                # 全局统计
                return {
                    "date": date.strftime("%Y-%m-%d"),
                    "message": "全局成本统计需要从数据库聚合",
                }

        except Exception as e:
            logger.warning(f"获取每日成本失败: {e}")
            return {
                "date": date.strftime("%Y-%m-%d"),
                "error": str(e),
            }

    async def export_cost_report(
        self,
        project_id: str,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> dict[str, Any]:
        """
        导出成本报告。

        Args:
            project_id: 项目 ID
            start_date: 开始日期（可选）
            end_date: 结束日期（可选）

        Returns:
            成本报告
        """
        if start_date is None:
            start_date = datetime.now() - timedelta(days=30)

        if end_date is None:
            end_date = datetime.now()

        stats = await self.get_project_cost(project_id)

        return {
            "project_id": project_id,
            "report_period": {
                "start": start_date.isoformat(),
                "end": end_date.isoformat(),
            },
            "summary": {
                "total_cost": stats.get("total_cost", 0),
                "total_tokens": stats.get("total_tokens", 0),
                "total_calls": stats.get("total_calls", 0),
                "avg_cost_per_call": (
                    stats.get("total_cost", 0) / max(stats.get("total_calls", 1), 1)
                ),
                "avg_tokens_per_call": (
                    stats.get("total_tokens", 0) / max(stats.get("total_calls", 1), 1)
                ),
            },
            "by_tier": stats.get("by_tier", {}),
            "by_engine": stats.get("by_engine", {}),
            "generated_at": datetime.now().isoformat(),
        }

    async def get_local_records(self) -> list[CostRecord]:
        """获取本地记录的副本。"""
        return list(self._local_records)

    def clear_local_records(self) -> None:
        """清除本地记录。"""
        self._local_records.clear()

    async def close(self) -> None:
        """关闭连接。"""
        if self._redis:
            await self._redis.close()
            self._redis = None


# 全局实例
_cost_tracker: CostTracker | None = None


def get_cost_tracker() -> CostTracker:
    """获取全局成本追踪器实例。"""
    global _cost_tracker
    if _cost_tracker is None:
        _cost_tracker = CostTracker()
    return _cost_tracker
