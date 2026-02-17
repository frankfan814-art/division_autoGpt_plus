"""事实合并管理器 - FactMerger。

用于合并同一实体的多条事实，以最新事实为主，保留历史记录。
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from enum import Enum

from sqlalchemy import select, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.fact import Fact
from src.db.session import get_session

logger = logging.getLogger(__name__)


class MergeStrategy(str, Enum):
    """合并策略。"""

    LATEST_WINS = "latest_wins"  # 最新事实覆盖旧事实
    MERGE_AND_PRESERVE = "merge_and_preserve"  # 合并内容并保留历史
    CONFLICT_MARK = "conflict_mark"  # 标记冲突，保留所有


@dataclass
class MergeResult:
    """合并结果。"""

    success: bool
    merged_fact_id: str | None = None
    archived_fact_ids: list[str] = field(default_factory=list)
    conflicts: list[dict[str, Any]] = field(default_factory=list)
    message: str = ""


class FactMerger:
    """
    事实合并管理器。

    功能：
    - 检测同一实体的重复事实
    - 合并相似事实
    - 保留历史记录
    - 标记冲突事实
    """

    def __init__(self, strategy: MergeStrategy = MergeStrategy.LATEST_WINS) -> None:
        """
        初始化事实合并管理器。

        Args:
            strategy: 合并策略
        """
        self.strategy = strategy

    async def find_duplicate_facts(
        self,
        project_id: str,
        db: AsyncSession,
        fact_type: str | None = None,
        entity_id: str | None = None,
    ) -> list[list[Fact]]:
        """
        查找重复事实。

        Args:
            project_id: 项目 ID
            db: 数据库会话
            fact_type: 事实类型（可选）
            entity_id: 实体 ID（可选）

        Returns:
            重复事实组列表，每组包含相似的事实
        """
        # 构建查询
        query = select(Fact).where(
            and_(
                Fact.project_id == project_id,
                Fact.is_active == True,
            )
        )

        if fact_type:
            query = query.where(Fact.fact_type == fact_type)

        if entity_id:
            # 假设 entity_id 存储在 metadata 中
            query = query.where(Fact.metadata["entity_id"].astext == entity_id)

        result = await db.execute(query)
        scalars_result = await result.scalars()

        facts = await scalars_result.all()

        # 按实体分组（这里简化处理，实际可能需要更复杂的相似度计算）
        groups: dict[str, list[Fact]] = {}

        for fact in facts:
            # 生成分组键：fact_type + entity_id（如果有）
            metadata = fact.metadata or {}
            entity = metadata.get("entity_id", metadata.get("character_id", "unknown"))
            key = f"{fact.fact_type}:{entity}"

            if key not in groups:
                groups[key] = []
            groups[key].append(fact)

        # 返回有重复的组
        return [group for group in groups.values() if len(group) > 1]

    async def merge_facts(
        self,
        facts: list[Fact],
        db: AsyncSession,
        auto_commit: bool = True,
    ) -> MergeResult:
        """
        合并一组事实。

        Args:
            facts: 要合并的事实列表（按时间排序，最新在前）
            db: 数据库会话
            auto_commit: 是否自动提交

        Returns:
            合并结果
        """
        if len(facts) < 2:
            return MergeResult(
                success=False,
                message="事实数量不足，无需合并"
            )

        # 按章节号排序，最新的在前
        sorted_facts = sorted(
            facts,
            key=lambda f: (f.chapter or 0),
            reverse=True,
        )

        latest_fact = sorted_facts[0]
        older_facts = sorted_facts[1:]

        result = MergeResult(success=True)

        if self.strategy == MergeStrategy.LATEST_WINS:
            # 最新事实覆盖旧事实
            result.merged_fact_id = str(latest_fact.id)

            # 归档旧事实
            for fact in older_facts:
                fact.is_active = False
                result.archived_fact_ids.append(str(fact.id))

                # 记录合并历史
                if hasattr(fact, 'metadata'):
                    metadata = fact.metadata or {}
                    metadata.setdefault("merge_history", []).append({
                        "merged_at": datetime.now().isoformat(),
                        "merged_into": str(latest_fact.id),
                        "reason": "superseded_by_latest",
                    })
                    fact.metadata = metadata

            result.message = f"已将 {len(older_facts)} 条旧事实归档，保留最新事实"

        elif self.strategy == MergeStrategy.MERGE_AND_PRESERVE:
            # 合并内容并保留历史
            merged_content = self._merge_fact_content(sorted_facts)

            # 更新最新事实的内容
            latest_fact.content = merged_content

            # 保存历史到 metadata
            if hasattr(latest_fact, 'metadata'):
                metadata = latest_fact.metadata or {}
                metadata.setdefault("merge_history", [])
                for fact in older_facts:
                    metadata["merge_history"].append({
                        "merged_at": datetime.now().isoformat(),
                        "merged_fact_id": str(fact.id),
                        "original_content": fact.content,
                    })
                latest_fact.metadata = metadata

            # 归档旧事实
            for fact in older_facts:
                fact.is_active = False
                result.archived_fact_ids.append(str(fact.id))

            result.merged_fact_id = str(latest_fact.id)
            result.message = f"已合并 {len(sorted_facts)} 条事实内容"

        elif self.strategy == MergeStrategy.CONFLICT_MARK:
            # 标记冲突，保留所有
            for fact in sorted_facts:
                if hasattr(fact, 'metadata'):
                    metadata = fact.metadata or {}
                    metadata["has_conflict"] = True
                    metadata["conflict_group"] = [str(f.id) for f in sorted_facts]
                    fact.metadata = metadata

                result.conflicts.append({
                    "fact_id": str(fact.id),
                    "chapter": fact.chapter,
                    "content": fact.content[:100],  # 截断显示
                })

            result.message = f"已标记 {len(sorted_facts)} 条冲突事实"

        if auto_commit:
            await db.commit()

        return result

    def _merge_fact_content(self, facts: list[Fact]) -> str:
        """
        合并事实内容。

        Args:
            facts: 事实列表

        Returns:
            合并后的内容
        """
        # 简化处理：取最新内容，在末尾附上历史摘要
        latest = facts[0]
        merged = latest.content

        if len(facts) > 1:
            merged += "\n\n[历史更新]\n"
            for fact in facts[1:]:  # 从旧到新
                chapter_info = f"第{fact.chapter}章" if fact.chapter else "未知章节"
                merged += f"{chapter_info}: {fact.content[:100]}...\n"

        return merged

    async def merge_all_duplicates(
        self,
        project_id: str,
        db: AsyncSession,
    ) -> dict[str, Any]:
        """
        合并项目中所有重复事实。

        Args:
            project_id: 项目 ID
            db: 数据库会话

        Returns:
            合并统计
        """
        # 查找所有重复
        duplicate_groups = await self.find_duplicate_facts(project_id, db)

        stats = {
            "total_groups": len(duplicate_groups),
            "merged_groups": 0,
            "archived_facts": 0,
            "conflicts": 0,
            "errors": [],
        }

        for group in duplicate_groups:
            try:
                result = await self.merge_facts(group, db, auto_commit=False)

                if result.success:
                    stats["merged_groups"] += 1
                    stats["archived_facts"] += len(result.archived_fact_ids)
                    stats["conflicts"] += len(result.conflicts)
                else:
                    stats["errors"].append(result.message)

            except Exception as e:
                logger.error(f"合并事实组失败: {e}")
                stats["errors"].append(str(e))

        # 统一提交
        await db.commit()

        return stats

    async def detect_conflicts(
        self,
        project_id: str,
        db: AsyncSession,
    ) -> list[dict[str, Any]]:
        """
        检测事实冲突。

        Args:
            project_id: 项目 ID
            db: 数据库会话

        Returns:
            冲突列表
        """
        conflicts = []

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

        # 按类型分组
        by_type: dict[str, list[Fact]] = {}
        for fact in facts:
            by_type.setdefault(fact.fact_type, []).append(fact)

        # 检测同类型事实的冲突
        for fact_type, type_facts in by_type.items():
            if len(type_facts) < 2:
                continue

            # 简化冲突检测：检查内容差异
            # 实际实现可能需要更复杂的语义分析
            for i, fact1 in enumerate(type_facts):
                for fact2 in type_facts[i + 1:]:
                    if self._is_conflicting(fact1, fact2):
                        conflicts.append({
                            "fact_type": fact_type,
                            "fact1_id": str(fact1.id),
                            "fact2_id": str(fact2.id),
                            "fact1_chapter": fact1.chapter,
                            "fact2_chapter": fact2.chapter,
                            "fact1_content": fact1.content[:100],
                            "fact2_content": fact2.content[:100],
                            "conflict_type": "content_mismatch",
                        })

        return conflicts

    def _is_conflicting(self, fact1: Fact, fact2: Fact) -> bool:
        """
        判断两条事实是否冲突。

        Args:
            fact1: 事实1
            fact2: 事实2

        Returns:
            是否冲突
        """
        # 简化处理：相同类型但内容明显不同
        # 实际实现可能需要更复杂的分析

        # 提取实体信息
        metadata1 = fact1.metadata or {}
        metadata2 = fact2.metadata or {}
        entity1 = metadata1.get("entity_id", metadata1.get("character_id", ""))
        entity2 = metadata2.get("entity_id", metadata2.get("character_id", ""))

        # 不同实体不算冲突
        if entity1 and entity2 and entity1 != entity2:
            return False

        # 相同实体但内容不同，可能是冲突
        if entity1 == entity2 and fact1.content != fact2.content:
            # 简单的相似度检查
            similarity = self._content_similarity(fact1.content, fact2.content)
            return similarity < 0.5

        return False

    def _content_similarity(self, content1: str, content2: str) -> float:
        """
        计算内容相似度（简化版）。

        Args:
            content1: 内容1
            content2: 内容2

        Returns:
            相似度 [0, 1]
        """
        # 简化处理：使用单词重叠率
        words1 = set(content1.split())
        words2 = set(content2.split())

        if not words1 or not words2:
            return 0.0

        intersection = words1 & words2
        union = words1 | words2

        return len(intersection) / len(union) if union else 0.0


# 全局实例
_fact_merger: FactMerger | None = None


def get_fact_merger() -> FactMerger:
    """获取全局事实合并管理器实例。"""
    global _fact_merger
    if _fact_merger is None:
        _fact_merger = FactMerger()
    return _fact_merger
