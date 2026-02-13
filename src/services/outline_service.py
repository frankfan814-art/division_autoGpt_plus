"""整体大纲服务 - M09a。"""

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import AppException, ErrorCode
from src.models.overall_outline import OverallOutline, OutlineSnapshot
from src.services.planning_service import PlanningService
from src.services.foundation_service import FoundationService


class OutlineService:
    """整体大纲服务。"""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.planning_service = PlanningService(db)
        self.foundation_service = FoundationService(db)

    async def generate_outline(
        self,
        project_id: str,
        story_core: dict[str, Any] | None = None,
        master_timeline: dict[str, Any] | None = None,
        volume_plan: dict[str, Any] | None = None,
    ) -> OverallOutline:
        """生成整体大纲（简化版本）。"""
        # 依赖数据获取
        story_core = story_core or await self.planning_service.get_latest_output(
            project_id, "engine.story-theme"
        )
        master_timeline = master_timeline or await self.planning_service.get_latest_output(
            project_id, "engine.timeline"
        )
        volume_plan = volume_plan or await self.planning_service.get_latest_output(
            project_id, "engine.volume-structure"
        )

        if not story_core:
            raise AppException(
                code=ErrorCode.ENGINE_DEPENDENCY_MISSING,
                message="缺少 M02 故事母题输出",
            )
        if not master_timeline:
            raise AppException(
                code=ErrorCode.ENGINE_DEPENDENCY_MISSING,
                message="缺少 M08 时间轴输出",
            )
        if not volume_plan:
            raise AppException(
                code=ErrorCode.ENGINE_DEPENDENCY_MISSING,
                message="缺少 M09 分卷结构输出",
            )

        outline_data = self._build_outline(story_core, master_timeline, volume_plan)

        # 版本递增
        latest = await self.get_latest_outline(project_id)
        version = 1 if not latest else latest.version + 1

        outline = OverallOutline(
            id=str(uuid.uuid4()),
            project_id=project_id,
            version=version,
            book_arcs=outline_data.get("book_arcs"),
            volume_arcs=outline_data.get("volume_arcs"),
            stage_nodes=outline_data.get("stage_nodes"),
            foreshadowing_baseline=outline_data.get("foreshadowing_baseline"),
        )
        self.db.add(outline)
        await self.db.commit()
        await self.db.refresh(outline)
        return outline

    async def update_outline(
        self,
        project_id: str,
        update: dict[str, Any],
    ) -> OverallOutline:
        latest = await self.get_latest_outline(project_id)
        if not latest:
            raise AppException(
                code=ErrorCode.NOT_FOUND,
                message="整体大纲不存在",
            )

        outline = OverallOutline(
            id=str(uuid.uuid4()),
            project_id=project_id,
            version=latest.version + 1,
            book_arcs=update.get("book_arcs") or latest.book_arcs,
            volume_arcs=update.get("volume_arcs") or latest.volume_arcs,
            stage_nodes=update.get("stage_nodes") or latest.stage_nodes,
            foreshadowing_baseline=update.get("foreshadowing_baseline") or latest.foreshadowing_baseline,
        )
        self.db.add(outline)
        await self.db.commit()
        await self.db.refresh(outline)
        return outline

    async def get_latest_outline(self, project_id: str) -> OverallOutline | None:
        result = await self.db.execute(
            select(OverallOutline)
            .where(OverallOutline.project_id == project_id)
            .order_by(OverallOutline.version.desc())
            .limit(1)
        )
        return await result.scalar_one_or_none()

    async def create_snapshot(
        self,
        project_id: str,
        chapter: int,
        summary: str,
        world_state: str | None = None,
        character_state: str | None = None,
    ) -> OutlineSnapshot:
        snapshot = OutlineSnapshot(
            id=str(uuid.uuid4()),
            project_id=project_id,
            chapter=chapter,
            summary=summary,
            world_state=world_state,
            character_state=character_state,
        )
        self.db.add(snapshot)
        await self.db.commit()
        await self.db.refresh(snapshot)
        return snapshot

    def _build_outline(
        self,
        story_core: dict[str, Any],
        master_timeline: dict[str, Any],
        volume_plan: dict[str, Any],
    ) -> dict[str, Any]:
        total_chapters = master_timeline.get("total_chapters", 0) or 0
        volumes = volume_plan.get("volumes", []) if isinstance(volume_plan, dict) else []
        events = master_timeline.get("events", []) if isinstance(master_timeline, dict) else []

        # Book arcs: 简化为 3 段
        if total_chapters <= 0 and volumes:
            total_chapters = max(v.get("end_chapter", 0) for v in volumes)

        arc1_end = max(1, int(total_chapters * 0.3)) if total_chapters else 200
        arc2_end = max(arc1_end + 1, int(total_chapters * 0.7)) if total_chapters else 700

        def _safe_story_value(path: list[str], default: str) -> str:
            cur: Any = story_core
            for p in path:
                if not isinstance(cur, dict) or p not in cur:
                    return default
                cur = cur[p]
            return cur if isinstance(cur, str) else default

        book_arcs = [
            {
                "chapterRange": f"1-{arc1_end}",
                "goal": _safe_story_value(["theme_set", "primary", "name"], "建立主线目标"),
                "turningPoint": _safe_story_value(["core_conflict"], "第一次重大冲突"),
                "climax": _safe_story_value(["final_boss", "name"], "阶段高潮"),
                "resolution": _safe_story_value(["protagonist_arc", "ending_state"], "阶段收束"),
            },
            {
                "chapterRange": f"{arc1_end + 1}-{arc2_end}",
                "goal": "主线升级与世界扩展",
                "turningPoint": "主角遭遇重大挫折",
                "climax": "中期爆发与反转",
                "resolution": "中期阶段性胜利",
            },
            {
                "chapterRange": f"{arc2_end + 1}-{total_chapters or arc2_end + 300}",
                "goal": "冲刺终局",
                "turningPoint": "终局危机",
                "climax": "最终对决",
                "resolution": "全书收束",
            },
        ]

        volume_arcs = []
        for v in volumes:
            volume_arcs.append(
                {
                    "volume": v.get("volume_number"),
                    "chapters": f"{v.get('start_chapter')}-{v.get('end_chapter')}",
                    "theme": v.get("title") or "",
                    "start": v.get("description") or v.get("plot_summary") or "",
                    "end": v.get("resolution") or "",
                    "keyEvents": v.get("key_events", []),
                }
            )

        stage_nodes = []
        if events:
            step = max(1, len(events) // 8)
            for i in range(0, len(events), step):
                e = events[i]
                stage_nodes.append(
                    {
                        "chapter": e.get("chapter"),
                        "event": e.get("title") or e.get("summary") or "",
                        "worldState": story_core.get("story_tone", ""),
                        "characterState": story_core.get("protagonist_arc", {}).get("starting_state", ""),
                        "conflictFocus": story_core.get("core_conflict", ""),
                    }
                )

        foreshadowing_baseline = []
        for e in events:
            for item in e.get("related_foreshadowing", []) or []:
                foreshadowing_baseline.append(
                    {
                        "id": str(uuid.uuid4()),
                        "content": item,
                        "plantChapter": e.get("chapter"),
                        "resolveChapter": (e.get("chapter") or 0) + 20,
                        "impact": "medium",
                    }
                )

        return {
            "book_arcs": book_arcs,
            "volume_arcs": volume_arcs,
            "stage_nodes": stage_nodes,
            "foreshadowing_baseline": foreshadowing_baseline,
        }
