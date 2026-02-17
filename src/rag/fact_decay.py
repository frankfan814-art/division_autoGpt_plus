"""事实衰减管理器 - FactDecayManager。

用于减少无效旧事实对当前章节的干扰，将过期事实归档或降权。
"""

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any
from enum import Enum

from sqlalchemy import select, update, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.fact import Fact
from src.db.session import get_session

logger = logging.getLogger(__name__)


class DecayReason(str, Enum):
    """衰减原因。"""

    CHAPTER_DISTANCE = "chapter_distance"  # 章节距离过远
    REPLACED = "replaced"  # 被新事实替代
    CONFLICT = "conflict"  # 与新事实冲突
    MANUAL = "manual"  # 手动标记


@dataclass
class DecayConfig:
    """衰减配置。"""

    # 章节距离阈值：超过此距离的事实会被降权
    distance_threshold: int = 100

    # 距离衰减因子：每超过阈值1章，权重降低多少
    distance_decay_factor: float = 0.01

    # 权重下限：最低权重
    min_weight: float = 0.1

    # 自动归档：权重低于此值时自动归档
    archive_threshold: float = 0.2

    # 保留最近N章的事实不衰减
    preserve_recent_chapters: int = 10


class FactDecayManager:
    """
    事实衰减管理器。

    功能：
    - 根据章节距离自动衰减旧事实权重
    - 识别并标记过时事实
    - 归档低权重事实
    """

    def __init__(self, config: DecayConfig | None = None) -> None:
        """
        初始化事实衰减管理器。

        Args:
            config: 衰减配置
        """
        self.config = config or DecayConfig()

    def calculate_decay_score(
        self,
        fact: Fact,
        current_chapter: int,
    ) -> float:
        """
        计算事实的衰减分数。

        这是一个同步方法，因为它只进行纯计算，不需要 I/O 操作。

        Args:
            fact: 事实对象
            current_chapter: 当前章节号

        Returns:
            衰减后的权重 [0, 1]
        """
        if fact.chapter is None:
            # 无章节信息的事实，使用中等权重
            return 0.5

        chapter_distance = abs(current_chapter - fact.chapter)

        # 保留最近N章的事实不衰减
        if chapter_distance <= self.config.preserve_recent_chapters:
            return 1.0

        # 超过阈值开始衰减
        if chapter_distance <= self.config.distance_threshold:
            return 1.0

        # 线性衰减
        excess_distance = chapter_distance - self.config.distance_threshold
        decay = excess_distance * self.config.distance_decay_factor
        weight = max(1.0 - decay, self.config.min_weight)

        return round(weight, 3)

    async def decay_facts_for_chapter(
        self,
        project_id: str,
        current_chapter: int,
        db: AsyncSession | None = None,
    ) -> dict[str, Any]:
        """
        为当前章节计算并应用事实衰减。

        Args:
            project_id: 项目 ID
            current_chapter: 当前章节号
            db: 数据库会话

        Returns:
            衰减统计
        """
        should_close = False
        if db is None:
            db_context = get_session()
            db = await db_context.__aenter__()
            should_close = True

        try:
            # 获取所有活跃事实
            result = await db.execute(
                select(Fact).where(
                    and_(
                        Fact.project_id == project_id,
                        Fact.is_active == True,
                    )
                )
            )
            scalars_result = await result.scalars()
            facts = await scalars_result.all()

            stats = {
                "total_facts": len(facts),
                "decayed": 0,
                "archived": 0,
                "unchanged": 0,
            }

            for fact in facts:
                new_weight = self.calculate_decay_score(fact, current_chapter)

                # 更新权重
                if hasattr(fact, 'weight'):
                    old_weight = getattr(fact, 'weight', 1.0)
                    if new_weight != old_weight:
                        fact.weight = new_weight
                        stats["decayed"] += 1
                        logger.debug(
                            f"事实 {fact.id} 权重衰减: {old_weight:.2f} -> {new_weight:.2f}"
                        )

                # 归档低权重事实
                if new_weight < self.config.archive_threshold:
                    await self._archive_fact(
                        fact,
                        DecayReason.CHAPTER_DISTANCE,
                        f"章节距离 {abs(current_chapter - fact.chapter)} 超过阈值",
                        db,
                    )
                    stats["archived"] += 1
                else:
                    stats["unchanged"] += 1

            await db.commit()
            return stats

        finally:
            if should_close:
                await db.close()

    async def _archive_fact(
        self,
        fact: Fact,
        reason: DecayReason,
        note: str,
        db: AsyncSession,
    ) -> None:
        """
        归档事实。

        Args:
            fact: 事实对象
            reason: 归档原因
            note: 备注
            db: 数据库会话
        """
        # 标记为非活跃
        fact.is_active = False

        # 记录归档信息（如果有 metadata 字段）
        if hasattr(fact, 'metadata'):
            metadata = fact.metadata or {}
            metadata.setdefault("archive_history", []).append({
                "archived_at": datetime.now().isoformat(),
                "reason": reason.value,
                "note": note,
            })
            fact.metadata = metadata

        logger.info(f"归档事实 {fact.id}: {reason.value} - {note}")

    async def manually_archive_fact(
        self,
        fact_id: str,
        reason: str,
        db: AsyncSession,
    ) -> bool:
        """
        手动归档事实。

        Args:
            fact_id: 事实 ID
            reason: 归档原因
            db: 数据库会话

        Returns:
            是否成功
        """
        result = await db.execute(
            select(Fact).where(Fact.id == fact_id)
        )
        fact = await result.scalar_one_or_none()

        if not fact:
            logger.warning(f"事实不存在: {fact_id}")
            return False

        await self._archive_fact(fact, DecayReason.MANUAL, reason, db)
        await db.commit()
        return True

    async def restore_archived_fact(
        self,
        fact_id: str,
        db: AsyncSession,
    ) -> bool:
        """
        恢复已归档的事实。

        Args:
            fact_id: 事实 ID
            db: 数据库会话

        Returns:
            是否成功
        """
        result = await db.execute(
            select(Fact).where(Fact.id == fact_id)
        )
        fact = await result.scalar_one_or_none()

        if not fact:
            logger.warning(f"事实不存在: {fact_id}")
            return False

        # 恢复活跃状态
        fact.is_active = True

        # 重置权重
        if hasattr(fact, 'weight'):
            fact.weight = 1.0

        # 记录恢复历史
        if hasattr(fact, 'metadata'):
            metadata = fact.metadata or {}
            metadata.setdefault("archive_history", [])
            metadata["archive_history"].append({
                "restored_at": datetime.now().isoformat(),
                "action": "restored",
            })
            fact.metadata = metadata

        await db.commit()
        logger.info(f"恢复事实: {fact_id}")
        return True

    async def get_decay_report(
        self,
        project_id: str,
        current_chapter: int,
        db: AsyncSession | None = None,
    ) -> dict[str, Any]:
        """
        获取衰减报告。

        Args:
            project_id: 项目 ID
            current_chapter: 当前章节号
            db: 数据库会话

        Returns:
            衰减报告
        """
        should_close = False
        if db is None:
            db_context = get_session()
            db = await db_context.__aenter__()
            should_close = True

        try:
            # 获取所有事实（包括已归档）
            result = await db.execute(
                select(Fact).where(Fact.project_id == project_id)
            )
            scalars_result = await result.scalars()
            facts = await scalars_result.all()

            active_facts = [f for f in facts if f.is_active]
            archived_facts = [f for f in facts if not f.is_active]

            # 计算活跃事实的权重分布
            weight_distribution = {
                "high": 0,  # > 0.8
                "medium": 0,  # 0.5 - 0.8
                "low": 0,  # 0.2 - 0.5
                "critical": 0,  # < 0.2
            }

            for fact in active_facts:
                weight = getattr(fact, 'weight', 1.0)
                if weight > 0.8:
                    weight_distribution["high"] += 1
                elif weight > 0.5:
                    weight_distribution["medium"] += 1
                elif weight > 0.2:
                    weight_distribution["low"] += 1
                else:
                    weight_distribution["critical"] += 1

            return {
                "project_id": project_id,
                "current_chapter": current_chapter,
                "total_facts": len(facts),
                "active_facts": len(active_facts),
                "archived_facts": len(archived_facts),
                "weight_distribution": weight_distribution,
                "config": {
                    "distance_threshold": self.config.distance_threshold,
                    "preserve_recent_chapters": self.config.preserve_recent_chapters,
                },
            }

        finally:
            if should_close:
                await db.close()


# 全局实例
_fact_decay_manager: FactDecayManager | None = None


def get_fact_decay_manager() -> FactDecayManager:
    """获取全局事实衰减管理器实例。"""
    global _fact_decay_manager
    if _fact_decay_manager is None:
        _fact_decay_manager = FactDecayManager()
    return _fact_decay_manager


# ========== 便捷函数（用于测试） ==========

def calculate_decay_score(
    fact: Fact,
    current_chapter: int,
    config: DecayConfig | None = None,
) -> float:
    """
    计算事实的衰减分数（便捷函数）。

    这是一个同步函数，因为底层计算是同步的。

    Args:
        fact: 事实对象
        current_chapter: 当前章节号
        config: 衰减配置

    Returns:
        衰减后的权重 [0, 1]
    """
    manager = FactDecayManager(config)
    return manager.calculate_decay_score(fact, current_chapter)


async def manually_archive_fact(
    fact_id: str,
    reason: str,
    db: AsyncSession,
) -> bool:
    """
    手动归档事实（便捷函数）。

    Args:
        fact_id: 事实 ID
        reason: 归档原因
        db: 数据库会话

    Returns:
        是否成功
    """
    manager = FactDecayManager()
    return await manager.manually_archive_fact(fact_id, reason, db)


async def restore_archived_fact(
    fact_id: str,
    db: AsyncSession,
) -> bool:
    """
    恢复已归档的事实（便捷函数）。

    Args:
        fact_id: 事实 ID
        db: 数据库会话

    Returns:
        是否成功
    """
    manager = FactDecayManager()
    return await manager.restore_archived_fact(fact_id, db)
