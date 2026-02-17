"""里程碑校验器 - MilestoneChecker。

每100章触发一次全量一致性检查，输出"跨100章冲突报告"。
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from enum import Enum

from sqlalchemy import select, and_, func
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.fact import Fact
from src.models.chapter import Chapter
from src.models.character import Character
from src.models.character_state import CharacterState
from src.validators.hard_validator import HardValidator
from src.db.session import get_session

logger = logging.getLogger(__name__)


class MilestoneInterval(int, Enum):
    """里程碑间隔。"""

    EVERY_50 = 50
    EVERY_100 = 100
    EVERY_200 = 200
    EVERY_500 = 500


@dataclass
class ConflictReport:
    """冲突报告。"""

    check_id: str
    project_id: str
    chapter_number: int
    check_time: datetime
    total_conflicts: int
    critical_conflicts: list[dict[str, Any]] = field(default_factory=list)
    warning_conflicts: list[dict[str, Any]] = field(default_factory=list)
    info_items: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """转换为字典。"""
        return {
            "check_id": self.check_id,
            "project_id": self.project_id,
            "chapter_number": self.chapter_number,
            "check_time": self.check_time.isoformat(),
            "total_conflicts": self.total_conflicts,
            "critical_conflicts": self.critical_conflicts,
            "warning_conflicts": self.warning_conflicts,
            "info_items": self.info_items,
        }


class MilestoneChecker:
    """
    里程碑校验器。

    功能：
    - 检测是否到达里程碑点
    - 执行全量一致性检查
    - 生成跨章节冲突报告
    """

    def __init__(
        self,
        interval: MilestoneInterval = MilestoneInterval.EVERY_100,
    ) -> None:
        """
        初始化里程碑校验器。

        Args:
            interval: 校验间隔
        """
        self.interval = interval
        self.validator = HardValidator()

    def is_milestone_chapter(self, chapter_number: int) -> bool:
        """
        判断是否是里程碑章节。

        Args:
            chapter_number: 章节号

        Returns:
            是否是里程碑
        """
        return chapter_number % self.interval == 0

    async def check_milestone(
        self,
        project_id: str,
        chapter_number: int,
        db: AsyncSession,
    ) -> ConflictReport | None:
        """
        执行里程碑校验。

        Args:
            project_id: 项目 ID
            chapter_number: 当前章节号
            db: 数据库会话

        Returns:
            冲突报告，如果不是里程碑则返回 None
        """
        if not self.is_milestone_chapter(chapter_number):
            return None

        logger.info(
            f"到达里程碑: 第 {chapter_number} 章，开始全量一致性检查"
        )

        report = ConflictReport(
            check_id=f"milestone_{project_id}_{chapter_number}_{int(datetime.now().timestamp())}",
            project_id=project_id,
            chapter_number=chapter_number,
            check_time=datetime.now(),
            total_conflicts=0,
        )

        # 1. 事实一致性检查
        await self._check_fact_consistency(project_id, chapter_number, db, report)

        # 2. 人物状态一致性检查
        await self._check_character_consistency(project_id, chapter_number, db, report)

        # 3. 硬规则验证
        await self._check_hard_rules(project_id, chapter_number, db, report)

        # 4. 统计信息
        await self._collect_statistics(project_id, chapter_number, db, report)

        report.total_conflicts = (
            len(report.critical_conflicts) +
            len(report.warning_conflicts)
        )

        logger.info(
            f"里程碑检查完成: 第 {chapter_number} 章，"
            f"发现 {len(report.critical_conflicts)} 个严重冲突，"
            f"{len(report.warning_conflicts)} 个警告"
        )

        return report

    async def _check_fact_consistency(
        self,
        project_id: str,
        chapter_number: int,
        db: AsyncSession,
        report: ConflictReport,
    ) -> None:
        """检查事实一致性。"""
        # 获取所有活跃事实
        result = await db.execute(
            select(Fact).where(
                and_(
                    Fact.project_id == project_id,
                    Fact.chapter <= chapter_number,
                )
            )
        )
        scalars_result = await result.scalars()

        facts = await scalars_result.all()

        # 按类型分组
        by_type: dict[str, list[Fact]] = {}
        for fact in facts:
            by_type.setdefault(fact.fact_type, []).append(fact)

        # 检查重复和冲突
        for fact_type, type_facts in by_type.items():
            if len(type_facts) > 1:
                # 检查同一实体的多条事实是否一致
                entity_facts: dict[str, list[Fact]] = {}
                for fact in type_facts:
                    metadata = fact.metadata or {}
                    entity = metadata.get("entity_id", metadata.get("character_id", "unknown"))
                    entity_facts.setdefault(entity, []).append(fact)

                for entity, entity_fact_list in entity_facts.items():
                    if len(entity_fact_list) > 1:
                        # 检查内容是否一致
                        contents = [f.content for f in entity_fact_list]
                        unique_contents = set(contents)

                        if len(unique_contents) > 1:
                            report.warning_conflicts.append({
                                "type": "fact_inconsistency",
                                "fact_type": fact_type,
                                "entity": entity,
                                "chapter_range": f"{min(f.chapter for f in entity_fact_list)}-{max(f.chapter for f in entity_fact_list)}",
                                "conflicting_values": list(unique_contents),
                                "description": f"实体 '{entity}' 的 {fact_type} 在不同章节中有不同的值",
                            })

    async def _check_character_consistency(
        self,
        project_id: str,
        chapter_number: int,
        db: AsyncSession,
        report: ConflictReport,
    ) -> None:
        """检查人物状态一致性。"""
        # 获取所有人物状态记录
        result = await db.execute(
            select(CharacterState).where(
                and_(
                    CharacterState.project_id == project_id,
                    CharacterState.last_appeared_chapter <= chapter_number,
                )
            )
        )
        scalars_result = await result.scalars()

        states = await scalars_result.all()

        # 按人物分组
        by_character: dict[str, list[CharacterState]] = {}
        for state in states:
            by_character.setdefault(state.character_id, []).append(state)

        # 检查每个人的状态变化
        for character_id, char_states in by_character.items():
            # 按章节排序
            sorted_states = sorted(char_states, key=lambda s: s.last_appeared_chapter or 0)

            # 检查修为是否倒退
            for i in range(1, len(sorted_states)):
                prev_state = sorted_states[i - 1]
                curr_state = sorted_states[i]

                if prev_state.realm and curr_state.realm:
                    # 常见修炼等级排序
                    realm_order = [
                        "凡人", "炼气", "筑基", "金丹", "元婴", "化神",
                        "炼虚", "合体", "大乘", "渡劫"
                    ]

                    def get_realm_level(realm: str) -> int:
                        for i, r in enumerate(realm_order):
                            if r in realm:
                                return i
                        return 999

                    prev_level = get_realm_level(prev_state.realm)
                    curr_level = get_realm_level(curr_state.realm)

                    # 检查倒退（跨度过大）
                    if curr_level < prev_level - 1 and curr_level < 900:
                        report.critical_conflicts.append({
                            "type": "character_realm_regression",
                            "character_id": character_id,
                            "character_name": curr_state.name,
                            "from_chapter": prev_state.last_appeared_chapter,
                            "to_chapter": curr_state.last_appeared_chapter,
                            "from_realm": prev_state.realm,
                            "to_realm": curr_state.realm,
                            "description": f"人物 {curr_state.name} 的修为出现明显倒退",
                        })

    async def _check_hard_rules(
        self,
        project_id: str,
        chapter_number: int,
        db: AsyncSession,
        report: ConflictReport,
    ) -> None:
        """使用硬规则引擎检查。"""
        # 获取最后一章内容作为样本
        result = await db.execute(
            select(Chapter).where(
                and_(
                    Chapter.project_id == project_id,
                    Chapter.chapter_number == chapter_number,
                )
            )
        )
        chapter = await result.scalar_one_or_none()

        if not chapter or not chapter.content:
            return

        # 运行硬规则验证
        try:
            conflicts = await self.validator.validate(
                text=chapter.content,
                project_id=project_id,
                chapter_number=chapter_number,
                db=db,
            )

            # 将冲突添加到报告
            for conflict in conflicts:
                conflict_dict = {
                    "rule": conflict.rule,
                    "severity": conflict.severity.value,
                    "description": conflict.description,
                    "location": conflict.location,
                }

                if conflict.severity.value == "critical":
                    report.critical_conflicts.append(conflict_dict)
                elif conflict.severity.value == "warning":
                    report.warning_conflicts.append(conflict_dict)
                else:
                    report.info_items.append(conflict_dict)

        except Exception as e:
            logger.warning(f"硬规则验证失败: {e}")
            report.warning_conflicts.append({
                "type": "validation_error",
                "description": f"硬规则验证失败: {e}",
            })

    async def _collect_statistics(
        self,
        project_id: str,
        chapter_number: int,
        db: AsyncSession,
        report: ConflictReport,
    ) -> None:
        """收集统计信息。"""
        # 章节统计
        chapter_result = await db.execute(
            select(func.count(Chapter.id)).where(
                and_(
                    Chapter.project_id == project_id,
                    Chapter.chapter_number <= chapter_number,
                    Chapter.deleted_at.is_(None),
                )
            )
        )
        chapter_count = (await chapter_result.scalar_one()) or 0

        # 字数统计
        word_result = await db.execute(
            select(func.sum(Chapter.word_count)).where(
                and_(
                    Chapter.project_id == project_id,
                    Chapter.chapter_number <= chapter_number,
                    Chapter.deleted_at.is_(None),
                )
            )
        )
        total_words = (await word_result.scalar_one()) or 0

        # 事实统计
        fact_result = await db.execute(
            select(func.count(Fact.id)).where(
                and_(
                    Fact.project_id == project_id,
                    Fact.chapter <= chapter_number,
                )
            )
        )
        fact_count = (await fact_result.scalar_one()) or 0

        # 人物统计
        character_result = await db.execute(
            select(func.count(Character.id)).where(
                Character.project_id == project_id
            )
        )
        character_count = (await character_result.scalar_one()) or 0

        report.info_items.append({
            "type": "statistics",
            "chapter_count": chapter_count,
            "total_words": total_words,
            "fact_count": fact_count,
            "character_count": character_count,
            "average_words_per_chapter": round(total_words / chapter_count, 1) if chapter_count > 0 else 0,
        })

    async def get_last_milestone_report(
        self,
        project_id: str,
        db: AsyncSession,
    ) -> ConflictReport | None:
        """
        获取最近的里程碑报告。

        Args:
            project_id: 项目 ID
            db: 数据库会话

        Returns:
            最近的里程碑报告
        """
        # 获取最新章节号
        result = await db.execute(
            select(func.max(Chapter.chapter_number)).where(
                Chapter.project_id == project_id
            )
        )
        max_chapter = await result.scalar_one()

        if not max_chapter:
            return None

        # 计算上一个里程碑
        last_milestone = (max_chapter // self.interval) * self.interval

        if last_milestone == 0:
            return None

        # 生成报告（历史报告未存储，这里重新生成）
        return await self.check_milestone(project_id, last_milestone, db)


# 全局实例
_milestone_checker: MilestoneChecker | None = None


def get_milestone_checker() -> MilestoneChecker:
    """获取全局里程碑校验器实例。"""
    global _milestone_checker
    if _milestone_checker is None:
        _milestone_checker = MilestoneChecker()
    return _milestone_checker
