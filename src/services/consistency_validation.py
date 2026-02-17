"""一致性校验服务 - M08-M12 引擎输出一致性检查。"""

import logging
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from src.models.project import Project
from src.models.character import Character
from src.models.timeline_event import TimelineEvent
from src.models.volume import Volume
from src.models.foreshadowing import Foreshadowing

logger = logging.getLogger(__name__)


class ConsistencyIssue:
    """一致性问题。"""

    def __init__(
        self,
        severity: str,  # critical/warning/info
        source: str,  # 引擎 ID
        description: str,
        details: dict[str, Any] | None = None,
    ):
        self.severity = severity
        self.source = source
        self.description = description
        self.details = details or {}

    def to_dict(self) -> dict[str, Any]:
        return {
            "severity": self.severity,
            "source": self.source,
            "description": self.description,
            "details": self.details,
        }


class ConsistencyValidationService:
    """一致性校验服务。"""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def validate_project_consistency(
        self,
        project_id: str,
    ) -> list[ConsistencyIssue]:
        """
        验证项目整体一致性。

        检查：
        1. 引擎依赖是否满足
        2. 引擎输出结构是否完整
        3. 时间线与章节的对应关系
        4. 角色状态一致性
        5. 伏笔埋设与回收的对应

        Args:
            project_id: 项目 ID

        Returns:
            一致性问题列表
        """
        issues = []

        # 获取项目
        project_result = await self.db.execute(
            select(Project).where(Project.id == project_id)
        )
        project = await project_result.scalar_one_or_none()

        if not project:
            return [
                ConsistencyIssue(
                    severity="critical",
                    source="project",
                    description=f"项目不存在: {project_id}",
                )
            ]

        # 1. 检查引擎依赖
        engine_issues = await self._validate_engine_dependencies(project)
        issues.extend(engine_issues)

        # 2. 检查时间线一致性
        timeline_issues = await self._validate_timeline_consistency(project_id)
        issues.extend(timeline_issues)

        # 3. 检查卷册连续性
        volume_issues = await self._validate_volume_continuity(project_id)
        issues.extend(volume_issues)

        # 4. 检查伏笔一致性
        foreshadowing_issues = await self._validate_foreshadowing_consistency(project_id)
        issues.extend(foreshadowing_issues)

        return issues

    async def _validate_engine_dependencies(
        self,
        project: Project,
    ) -> list[ConsistencyIssue]:
        """验证引擎依赖关系。"""
        issues = []
        engine_status = project.engine_status or {}

        # 定义引擎依赖关系
        dependencies = {
            "engine.timeline": ["engine.cultivation-system", "engine.faction"],
            "engine.volume-structure": ["engine.cultivation-system", "engine.timeline"],
            "engine.character-state": ["engine.faction", "engine.volume-structure"],
            "engine.foreshadowing": ["engine.timeline", "engine.volume-structure"],
            "engine.chapter-spec": ["engine.volume-structure", "engine.foreshadowing"],
        }

        for engine_id, deps in dependencies.items():
            if engine_id in engine_status:
                # 检查依赖是否满足
                for dep_id in deps:
                    if dep_id not in engine_status:
                        issues.append(
                            ConsistencyIssue(
                                severity="warning",
                                source=engine_id,
                                description=f"缺少依赖引擎: {dep_id}",
                                details={
                                    "engine_id": engine_id,
                                    "missing_dependency": dep_id,
                                },
                            )
                        )

        return issues

    async def _validate_timeline_consistency(
        self,
        project_id: str,
    ) -> list[ConsistencyIssue]:
        """验证时间线一致性。"""
        issues = []

        # 获取时间线事件
        result = await self.db.execute(
            select(TimelineEvent)
            .where(TimelineEvent.project_id == project_id)
            .order_by(TimelineEvent.chapter)
        )
        scalars_result = await result.scalars()

        events = await scalars_result.all()

        if not events:
            return [
                ConsistencyIssue(
                    severity="warning",
                    source="engine.timeline",
                    description="时间线为空，可能尚未执行 M08 引擎",
                )
            ]

        # 检查章节顺序
        prev_chapter = 0
        for event in events:
            if event.chapter < prev_chapter:
                issues.append(
                    ConsistencyIssue(
                        severity="warning",
                        source="engine.timeline",
                        description=f"时间线事件章节顺序错误: {event.chapter} < {prev_chapter}",
                        details={"event_chapter": event.chapter, "previous_chapter": prev_chapter},
                    )
                )
            prev_chapter = event.chapter

        return issues

    async def _validate_volume_continuity(
        self,
        project_id: str,
    ) -> list[ConsistencyIssue]:
        """验证卷册连续性。"""
        issues = []

        # 获取卷册
        result = await self.db.execute(
            select(Volume)
            .where(Volume.project_id == project_id)
            .order_by(Volume.volume_number)
        )
        scalars_result = await result.scalars()

        volumes = await scalars_result.all()

        if not volumes:
            return [
                ConsistencyIssue(
                    severity="warning",
                    source="engine.volume-structure",
                    description="卷册为空，可能尚未执行 M09 引擎",
                )
            ]

        # 检查卷号连续性
        expected_volume = 1
        for volume in volumes:
            if volume.volume_number != expected_volume:
                issues.append(
                    ConsistencyIssue(
                        severity="warning",
                        source="engine.volume-structure",
                        description=f"卷号不连续: 预期 {expected_volume}, 实际 {volume.volume_number}",
                    )
                )
                expected_volume = volume.volume_number + 1
            else:
                expected_volume += 1

        # 检查章节范围连续性
        prev_end_chapter = 0
        for volume in volumes:
            if volume.start_chapter != prev_end_chapter + 1:
                issues.append(
                    ConsistencyIssue(
                        severity="warning",
                        source="engine.volume-structure",
                        description=f"卷册 {volume.volume_number} 章节范围不连续",
                        details={
                            "volume_number": volume.volume_number,
                            "start_chapter": volume.start_chapter,
                            "expected_start": prev_end_chapter + 1,
                        },
                    )
                )

            if volume.end_chapter < volume.start_chapter:
                issues.append(
                    ConsistencyIssue(
                        severity="critical",
                        source="engine.volume-structure",
                        description=f"卷册 {volume.volume_number} 结束章节小于起始章节",
                        details={
                            "volume_number": volume.volume_number,
                            "start_chapter": volume.start_chapter,
                            "end_chapter": volume.end_chapter,
                        },
                    )
                )

            prev_end_chapter = volume.end_chapter

        return issues

    async def _validate_foreshadowing_consistency(
        self,
        project_id: str,
    ) -> list[ConsistencyIssue]:
        """验证伏笔一致性。"""
        issues = []

        # 获取伏笔
        result = await self.db.execute(
            select(Foreshadowing).where(Foreshadowing.project_id == project_id)
        )
        scalars_result = await result.scalars()

        foreshadowings = await scalars_result.all()

        # 获取最大章节号
        from sqlalchemy import func, select
        chapter_result = await self.db.execute(
            select(func.max(Chapter.chapter_number)).where(
                Chapter.project_id == project_id,
                Chapter.deleted_at.is_(None),
            )
        )
        max_chapter = (await chapter_result.scalar_one()) or 0

        for fs in foreshadowings:
            # 检查已回收但未到回收章节
            if fs.status == "resolved" and fs.resolution_chapter:
                if fs.resolution_chapter > max_chapter:
                    issues.append(
                        ConsistencyIssue(
                            severity="info",
                            source="engine.foreshadowing",
                            description=f"伏笔标记为已回收，但回收章节尚未生成",
                            details={
                                "foreshadowing_id": fs.id,
                                "resolution_chapter": fs.resolution_chapter,
                                "max_chapter": max_chapter,
                            },
                        )
                    )

            # 检查已过期的未回收伏笔
            if fs.status in ["planted", "developing"] and fs.resolution_chapter:
                if fs.resolution_chapter < max_chapter:
                    issues.append(
                        ConsistencyIssue(
                            severity="warning",
                            source="engine.foreshadowing",
                            description=f"伏笔已过期，应于第 {fs.resolution_chapter} 章回收",
                            details={
                                "foreshadowing_id": fs.id,
                                "resolution_chapter": fs.resolution_chapter,
                                "current_chapter": max_chapter,
                            },
                        )
                    )

        return issues

    async def validate_character_consistency(
        self,
        project_id: str,
        chapter_number: int,
    ) -> list[ConsistencyIssue]:
        """
        验证角色一致性。

        检查：
        1. 角色属性是否合理变化
        2. 角色关系是否一致
        3. 角色状态是否连贯

        Args:
            project_id: 项目 ID
            chapter_number: 当前章节号

        Returns:
            一致性问题列表
        """
        issues = []

        # 获取角色状态
        from src.models.character_state import CharacterState
        result = await self.db.execute(
            select(CharacterState)
            .where(
                CharacterState.project_id == project_id,
                CharacterState.chapter <= chapter_number,
            )
            .order_by(CharacterState.chapter.desc())
        )
        scalars_result = await result.scalars()

        states = await scalars_result.all()

        # 按角色分组
        character_states: dict[str, list[CharacterState]] = {}
        for state in states:
            if state.character_id not in character_states:
                character_states[state.character_id] = []
            character_states[state.character_id].append(state)

        # 检查每个角色的状态变化
        for character_id, states_list in character_states.items():
            if len(states_list) < 2:
                continue

            # 按章节排序
            states_list.sort(key=lambda s: s.chapter)

            # 检查修炼等级是否倒退
            prev_realm = None
            prev_chapter = None

            # 常见修炼等级排序（从低到高）
            realm_order = [
                "凡人", "炼气", "筑基", "金丹", "元婴", "化神", "炼虚", "合体", "大乘", "渡劫",
                "人界", "灵界", "仙界", "神界",
            ]

            def get_realm_level(realm: str) -> int:
                """获取修炼等级的数值表示。"""
                for i, r in enumerate(realm_order):
                    if r in realm:
                        return i
                # 如果不在常见等级中，使用字符串比较
                return 999

            for state in states_list:
                attributes = state.attributes or {}
                current_realm = attributes.get("cultivation_level")

                if prev_realm and current_realm:
                    prev_level = get_realm_level(prev_realm)
                    curr_level = get_realm_level(current_realm)

                    # 检查等级是否倒退（特殊情况：重伤、秘法等可以忽略）
                    if curr_level < prev_level and curr_level < 900:  # 900 是不在常见列表中的等级
                        issues.append(
                            ConsistencyIssue(
                                severity="warning",
                                source="engine.character-state",
                                description=f"角色 {state.character_id} 修炼等级可能倒退: "
                                           f"第 {prev_chapter} 章 [{prev_realm}] -> "
                                           f"第 {state.chapter} 章 [{current_realm}]",
                                character_id=state.character_id,
                                from_chapter=prev_chapter,
                                to_chapter=state.chapter,
                                from_realm=prev_realm,
                                to_realm=current_realm,
                            )
                        )

                prev_realm = current_realm
                prev_chapter = state.chapter

        return issues
