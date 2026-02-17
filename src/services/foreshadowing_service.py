"""伏笔服务 - ForeshadowingService。

提供伏笔系统的状态机管理功能。
"""

import logging
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any

from sqlalchemy import select, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession

from src.models.foreshadowing import Foreshadowing
from src.models.chapter import Chapter
from src.core.exceptions import AppException, ErrorCode

logger = logging.getLogger(__name__)


class ForeshadowingStatus(str, Enum):
    """伏笔状态。

    状态转换流程：
    pending → planted → hinted → resolved
                        ↓
                   expired（过期）
                或 → abandoned（放弃）
    """

    PENDING = "pending"  # 待埋设
    PLANTED = "planted"  # 已埋设
    HINTED = "hinted"  # 已提示（进行中，已多次暗示）
    ACTIVE = "active"  # 进行中（兼容旧状态）
    READY_TO_RESOLVE = "ready_to_resolve"  # 待回收
    RESOLVED = "resolved"  # 已回收
    EXPIRED = "expired"  # 已过期（回收章节已过但未处理）
    ABANDONED = "abandoned"  # 已放弃


class ForeshadowingType(str, Enum):
    """伏笔类型。"""

    CHARACTER = "character"  # 人物伏笔
    PLOT = "plot"  # 情节伏笔
    ITEM = "item"  # 物品伏笔
    POWER = "power"  # 力量/功法伏笔
    RELATIONSHIP = "relationship"  # 关系伏笔
    WORLD = "world"  # 世界观伏笔


@dataclass
class ForeshadowingTransition:
    """状态转换。"""

    from_status: ForeshadowingStatus
    to_status: ForeshadowingStatus
    condition: str
    action: str


# 伏笔状态转换规则
TRANSITIONS = [
    # 待埋设 -> 已埋设
    ForeshadowingTransition(
        from_status=ForeshadowingStatus.PENDING,
        to_status=ForeshadowingStatus.PLANTED,
        condition="伏笔章节已生成",
        action="标记为已埋设",
    ),
    # 已埋设 -> 已提示（hinted - 表示伏笔已被多次暗示）
    ForeshadowingTransition(
        from_status=ForeshadowingStatus.PLANTED,
        to_status=ForeshadowingStatus.HINTED,
        condition="伏笔已被多次暗示/提及",
        action="标记为已提示",
    ),
    # 已埋设 -> 进行中（兼容旧状态）
    ForeshadowingTransition(
        from_status=ForeshadowingStatus.PLANTED,
        to_status=ForeshadowingStatus.ACTIVE,
        condition="伏笔相关内容正在发展",
        action="标记为进行中",
    ),
    # 已提示 -> 待回收
    ForeshadowingTransition(
        from_status=ForeshadowingStatus.HINTED,
        to_status=ForeshadowingStatus.READY_TO_RESOLVE,
        condition="接近回收章节",
        action="标记为待回收",
    ),
    # 进行中 -> 待回收
    ForeshadowingTransition(
        from_status=ForeshadowingStatus.ACTIVE,
        to_status=ForeshadowingStatus.READY_TO_RESOLVE,
        condition="接近回收章节",
        action="标记为待回收",
    ),
    # 待回收/进行中/已提示 -> 已回收
    ForeshadowingTransition(
        from_status=ForeshadowingStatus.READY_TO_RESOLVE,
        to_status=ForeshadowingStatus.RESOLVED,
        condition="回收章节已生成",
        action="标记为已回收",
    ),
    ForeshadowingTransition(
        from_status=ForeshadowingStatus.ACTIVE,
        to_status=ForeshadowingStatus.RESOLVED,
        condition="回收章节已生成",
        action="标记为已回收",
    ),
    ForeshadowingTransition(
        from_status=ForeshadowingStatus.HINTED,
        to_status=ForeshadowingStatus.RESOLVED,
        condition="回收章节已生成",
        action="标记为已回收",
    ),
    # 任意状态 -> 已过期（回收章节已过但未处理）
    ForeshadowingTransition(
        from_status=None,  # 可以从任意未完成状态
        to_status=ForeshadowingStatus.EXPIRED,
        condition="回收章节已过但未处理",
        action="标记为已过期",
    ),
    # 任意状态 -> 已放弃
    ForeshadowingTransition(
        from_status=None,  # 可以从任意状态
        to_status=ForeshadowingStatus.ABANDONED,
        condition="伏笔被明确放弃",
        action="标记为已放弃",
    ),
]


class ForeshadowingService:
    """
    伏笔服务 - 状态机闭环管理。

    功能：
    - 创建伏笔
    - 状态转换管理
    - 自动检测伏笔回收时机
    - 伏笔冲突检测
    - 伏笔统计报告
    """

    def __init__(self, db: AsyncSession) -> None:
        """
        初始化伏笔服务。

        Args:
            db: 数据库会话
        """
        self.db = db

    async def create_foreshadowing(
        self,
        project_id: str,
        summary: str,
        foreshadowing_type: ForeshadowingType,
        related_chapters: list[int] | None = None,
        resolution_chapter: int | None = None,
        status: ForeshadowingStatus = ForeshadowingStatus.PENDING,
        meta_data: dict[str, Any] | None = None,
    ) -> Foreshadowing:
        """
        创建新伏笔。

        Args:
            project_id: 项目 ID
            summary: 伏笔摘要
            foreshadowing_type: 伏笔类型
            related_chapters: 相关章节列表
            resolution_chapter: 回收章节号
            status: 初始状态
            meta_data: 额外元数据

        Returns:
            创建的伏笔对象
        """
        foreshadowing = Foreshadowing(
            id=str(__import__('uuid').uuid4()),
            project_id=project_id,
            summary=summary,
            status=status.value,
            related_chapters=related_chapters,
            resolution_chapter=resolution_chapter,
        )

        self.db.add(foreshadowing)
        await self.db.commit()
        await self.db.refresh(foreshadowing)

        logger.info(f"创建伏笔: {foreshadowing.id} - {summary[:50]}")

        return foreshadowing

    async def transition_status(
        self,
        foreshadowing_id: str,
        new_status: ForeshadowingStatus,
        reason: str | None = None,
    ) -> Foreshadowing:
        """
        转换伏笔状态。

        Args:
            foreshadowing_id: 伏笔 ID
            new_status: 新状态
            reason: 转换原因

        Returns:
            更新后的伏笔对象
        """
        result = await self.db.execute(
            select(Foreshadowing).where(Foreshadowing.id == foreshadowing_id)
        )
        foreshadowing = await result.scalar_one_or_none()

        if not foreshadowing:
            raise AppException(
                code=ErrorCode.NOT_FOUND,
                message=f"伏笔不存在: {foreshadowing_id}",
            )

        old_status = ForeshadowingStatus(foreshadowing.status)

        # 验证转换是否合法
        is_valid = self._is_valid_transition(old_status, new_status)
        if not is_valid:
            raise AppException(
                code=ErrorCode.INVALID_STATE,
                message=f"无效的状态转换: {old_status.value} -> {new_status.value}",
            )

        # 执行转换
        foreshadowing.status = new_status.value

        # 记录转换历史
        if hasattr(foreshadowing, 'meta_data'):
            meta_data = foreshadowing.meta_data or {}
            meta_data.setdefault("status_history", []).append({
                "from": old_status.value,
                "to": new_status.value,
                "at": datetime.now().isoformat(),
                "reason": reason,
            })
            foreshadowing.meta_data = meta_data

        await self.db.commit()
        await self.db.refresh(foreshadowing)

        logger.info(
            f"伏笔状态转换: {foreshadowing_id} "
            f"{old_status.value} -> {new_status.value}"
        )

        return foreshadowing

    def _is_valid_transition(
        self,
        from_status: ForeshadowingStatus,
        to_status: ForeshadowingStatus,
    ) -> bool:
        """
        检查状态转换是否合法。

        Args:
            from_status: 原状态
            to_status: 目标状态

        Returns:
            是否合法
        """
        # 放弃状态和过期状态可以从任意状态转换
        if to_status in (ForeshadowingStatus.ABANDONED, ForeshadowingStatus.EXPIRED):
            return True

        # 查找匹配的转换规则
        for transition in TRANSITIONS:
            if transition.to_status == to_status:
                if transition.from_status is None:
                    return True
                if transition.from_status == from_status:
                    return True

        return False

    async def check_pending_resolutions(
        self,
        project_id: str,
        current_chapter: int,
    ) -> list[Foreshadowing]:
        """
        检查待回收的伏笔。

        Args:
            project_id: 项目 ID
            current_chapter: 当前章节号

        Returns:
            需要在当前章节回收的伏笔列表
        """
        result = await self.db.execute(
            select(Foreshadowing).where(
                and_(
                    Foreshadowing.project_id == project_id,
                    Foreshadowing.resolution_chapter == current_chapter,
                    Foreshadowing.status.in_([
                        ForeshadowingStatus.PLANTED.value,
                        ForeshadowingStatus.ACTIVE.value,
                        ForeshadowingStatus.READY_TO_RESOLVE.value,
                    ]),
                )
            )
        )
        scalars_result = await result.scalars()

        pending = await scalars_result.all()

        if pending:
            logger.info(
                f"发现 {len(pending)} 个待回收伏笔 "
                f"在第 {current_chapter} 章"
            )

        return list(pending)

    async def auto_advance_status(
        self,
        project_id: str,
        current_chapter: int,
    ) -> dict[str, Any]:
        """
        自动推进伏笔状态。

        Args:
            project_id: 项目 ID
            current_chapter: 当前章节号

        Returns:
            状态更新统计
        """
        stats = {
            "advanced": 0,
            "resolved": 0,
            "no_action": 0,
        }

        # 获取所有非完成状态的伏笔
        result = await self.db.execute(
            select(Foreshadowing).where(
                and_(
                    Foreshadowing.project_id == project_id,
                    Foreshadowing.status != ForeshadowingStatus.RESOLVED.value,
                    Foreshadowing.status != ForeshadowingStatus.ABANDONED.value,
                )
            )
        )
        scalars_result = await result.scalars()

        foreshadowings = await scalars_result.all()

        for foreshadowing in foreshadowings:
            current_status = ForeshadowingStatus(foreshadowing.status)

            # 检查是否应该推进状态
            new_status = self._determine_next_status(
                foreshadowing, current_chapter
            )

            if new_status and new_status != current_status:
                await self.transition_status(
                    str(foreshadowing.id),
                    new_status,
                    f"自动推进至第 {current_chapter} 章",
                )

                if new_status == ForeshadowingStatus.RESOLVED:
                    stats["resolved"] += 1
                else:
                    stats["advanced"] += 1
            else:
                stats["no_action"] += 1

        await self.db.commit()

        logger.info(
            f"伏笔状态自动推进: {stats['advanced']} 个推进, "
            f"{stats['resolved']} 个回收"
        )

        return stats

    def _determine_next_status(
        self,
        foreshadowing: Foreshadowing,
        current_chapter: int,
    ) -> ForeshadowingStatus | None:
        """
        确定伏笔的下一个状态。

        Args:
            foreshadowing: 伏笔对象
            current_chapter: 当前章节号

        Returns:
            应该转换到的状态，如果不需要转换则返回 None
        """
        current_status = ForeshadowingStatus(foreshadowing.status)
        resolution_chapter = foreshadowing.resolution_chapter

        # 已到回收章节
        if resolution_chapter and current_chapter >= resolution_chapter:
            return ForeshadowingStatus.READY_TO_RESOLVE

        # 接近回收章节（提前5章标记为待回收）
        if resolution_chapter and current_chapter >= resolution_chapter - 5:
            if current_status == ForeshadowingStatus.PLANTED:
                return ForeshadowingStatus.ACTIVE

        # 待埋设 -> 已埋设（如果相关章节已生成）
        if current_status == ForeshadowingStatus.PENDING:
            related_chapters = foreshadowing.related_chapters or []
            if related_chapters and current_chapter >= min(related_chapters):
                return ForeshadowingStatus.PLANTED

        return None

    async def get_foreshadowing_report(
        self,
        project_id: str,
    ) -> dict[str, Any]:
        """
        获取伏笔统计报告。

        Args:
            project_id: 项目 ID

        Returns:
            伏笔统计报告
        """
        result = await self.db.execute(
            select(Foreshadowing).where(Foreshadowing.project_id == project_id)
        )
        scalars_result = await result.scalars()

        foreshadowings = await scalars_result.all()

        # 按状态统计
        by_status: dict[str, int] = {
            status.value: 0 for status in ForeshadowingStatus
        }
        by_type: dict[str, int] = {
            ftype.value: 0 for ftype in ForeshadowingType
        }

        pending_resolution = 0
        overdue = 0

        for fs in foreshadowings:
            by_status[fs.status] += 1

            # 统计类型
            if fs.meta_data:
                ftype = fs.meta_data.get("type", "plot")
                by_type[ftype] = by_type.get(ftype, 0) + 1

            # 待回收
            if fs.status in [
                ForeshadowingStatus.READY_TO_RESOLVE.value,
                ForeshadowingStatus.ACTIVE.value,
            ]:
                pending_resolution += 1

            # 逾期（已超过回收章节但未回收）
            if (fs.resolution_chapter and
                fs.status != ForeshadowingStatus.RESOLVED.value and
                fs.status != ForeshadowingStatus.ABANDONED.value):
                # 这里简化处理，实际应该比较当前章节
                overdue += 0  # 需要传入当前章节来判断

        return {
            "project_id": project_id,
            "total_foreshadowings": len(foreshadowings),
            "by_status": by_status,
            "by_type": by_type,
            "pending_resolution": pending_resolution,
            "overdue": overdue,
            "resolution_rate": (
                by_status[ForeshadowingStatus.RESOLVED.value] /
                max(len(foreshadowings), 1)
            ),
        }

    async def detect_conflicts(
        self,
        project_id: str,
        chapter_number: int,
    ) -> list[dict[str, Any]]:
        """
        检测伏笔冲突。

        Args:
            project_id: 项目 ID
            chapter_number: 当前章节号

        Returns:
            冲突列表
        """
        conflicts = []

        # 获取所有活跃伏笔
        result = await self.db.execute(
            select(Foreshadowing).where(
                and_(
                    Foreshadowing.project_id == project_id,
                    Foreshadowing.resolution_chapter == chapter_number,
                    Foreshadowing.status != ForeshadowingStatus.RESOLVED.value,
                )
            )
        )
        scalars_result = await result.scalars()

        pending = await scalars_result.all()

        # 检查是否有多个伏笔需要在同一章回收
        if len(pending) > 5:
            conflicts.append({
                "type": "too_many_resolutions",
                "severity": "warning",
                "description": f"第 {chapter_number} 章需要回收 {len(pending)} 个伏笔，可能影响章节质量",
                "foreshadowing_ids": [str(f.id) for f in pending],
            })

        # 检查回收章节冲突
        all_result = await self.db.execute(
            select(Foreshadowing).where(
                and_(
                    Foreshadowing.project_id == project_id,
                    Foreshadowing.resolution_chapter.isnot(None),
                )
            )
        )
        scalars_result = await all_result.scalars()

        all_with_resolution = await scalars_result.all()

        # 按回收章节分组
        by_chapter: dict[int, list] = {}
        for fs in all_with_resolution:
            if fs.resolution_chapter:
                by_chapter.setdefault(fs.resolution_chapter, []).append(fs)

        # 检查负载不均
        chapter_loads = {ch: len(flist) for ch, flist in by_chapter.items()}
        if chapter_loads:
            max_load = max(chapter_loads.values())
            if max_load > 5:
                overloaded_chapters = [
                    ch for ch, load in chapter_loads.items() if load > 5
                ]
                conflicts.append({
                    "type": "unbalanced_resolutions",
                    "severity": "info",
                    "description": f"部分章节回收伏笔过多: {overloaded_chapters}",
                })

        return conflicts

    async def get_chapter_instructions(
        self,
        project_id: str,
        chapter_number: int,
    ) -> dict[str, Any]:
        """
        获取章节伏笔指令（plant/hint/resolve）。

        Args:
            project_id: 项目 ID
            chapter_number: 章节号

        Returns:
            伏笔指令列表，按操作类型分组
        """
        # 1. 需要埋设的伏笔（related_chapters 包含当前章节）
        plant_result = await self.db.execute(
            select(Foreshadowing).where(
                and_(
                    Foreshadowing.project_id == project_id,
                    Foreshadowing.status == ForeshadowingStatus.PENDING.value,
                    Foreshadowing.related_chapters.contains([chapter_number]),
                )
            )
        )
        scalars_result = await plant_result.scalars()

        plant_items = await scalars_result.all()

        # 2. 需要提示的伏笔（hinted 状态，接近回收章节）
        hint_result = await self.db.execute(
            select(Foreshadowing).where(
                and_(
                    Foreshadowing.project_id == project_id,
                    Foreshadowing.status.in_([
                        ForeshadowingStatus.PLANTED.value,
                        ForeshadowingStatus.HINTED.value,
                    ]),
                    Foreshadowing.resolution_chapter.isnot(None),
                    Foreshadowing.resolution_chapter > chapter_number,
                )
            )
        )
        scalars_result = await hint_result.scalars()

        hint_candidates = await scalars_result.all()

        # 筛选出需要在本章提示的伏笔（接近回收章节）
        hint_items = []
        for fs in hint_candidates:
            if fs.resolution_chapter and fs.resolution_chapter - chapter_number <= 10:
                hint_items.append(fs)

        # 3. 需要回收的伏笔（resolution_chapter 等于当前章节）
        resolve_result = await self.db.execute(
            select(Foreshadowing).where(
                and_(
                    Foreshadowing.project_id == project_id,
                    Foreshadowing.resolution_chapter == chapter_number,
                    Foreshadowing.status.in_([
                        ForeshadowingStatus.PLANTED.value,
                        ForeshadowingStatus.HINTED.value,
                        ForeshadowingStatus.ACTIVE.value,
                        ForeshadowingStatus.READY_TO_RESOLVE.value,
                    ]),
                )
            )
        )
        scalars_result = await resolve_result.scalars()

        resolve_items = await scalars_result.all()

        return {
            "project_id": project_id,
            "chapter_number": chapter_number,
            "plant": [
                {
                    "id": str(f.id),
                    "summary": f.summary,
                    "type": f.meta_data.get("type") if f.meta_data else None,
                }
                for f in plant_items
            ],
            "hint": [
                {
                    "id": str(f.id),
                    "summary": f.summary,
                    "resolution_chapter": f.resolution_chapter,
                }
                for f in hint_items
            ],
            "resolve": [
                {
                    "id": str(f.id),
                    "summary": f.summary,
                    "original_chapter": f.related_chapters[0] if f.related_chapters else None,
                }
                for f in resolve_items
            ],
            "total_count": len(plant_items) + len(hint_items) + len(resolve_items),
        }


# 全局函数
async def get_foreshadowing_service(db: AsyncSession) -> ForeshadowingService:
    """获取伏笔服务实例。"""
    return ForeshadowingService(db)
