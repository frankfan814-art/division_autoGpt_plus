"""状态回写服务 - 将引擎输出回写到项目和关联表。

事务策略（多次 commit 模式）：
- 本服务中所有方法均在内部执行 commit（save_* 方法、writeback_engine_status、process_engine_output 等）
- 这意味着：
  * 每个方法调用是独立的事务
  * process_engine_output 中可能产生多次 commit（保存数据一次 + 更新状态一次）
  * 无法在外层将多个操作合并为一个事务
- 设计权衡：
  * 优点：简化调用方代码，适合 Web API 场景，错误处理清晰
  * 缺点：事务数量较多，无法保证跨步骤的原子性
- 注意：如果需要在同一个事务中执行多个操作，请直接使用 db.session 而非本服务
"""

import logging
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from src.models.project import Project
from src.models.timeline_event import TimelineEvent
from src.models.volume import Volume
from src.models.foreshadowing import Foreshadowing
from src.models.character_state import CharacterState
from src.models.chapter import Chapter
from src.models.quality_report import QualityReport
from src.schemas.engine_output import (
    TimelineOutput,
    VolumeStructureOutput,
    CharacterStatesOutput,
    ForeshadowingSystemOutput,
    ChapterSpecOutput,
    ChapterGenerationOutput,
    QualityReviewOutput,
    EngineOutputValidationResult,
)
from src.schemas.engine_output_foundation import (
    M01ProjectPositioningOutput,
    M02StoryThemeOutput,
    M03WorldViewOutput,
    M04CultivationSystemOutput,
    M05GoldenFingerOutput,
    M06ArtifactsOutput,
    M07FactionsOutput,
)
from src.core.exceptions import ErrorCode, AppException

logger = logging.getLogger(__name__)


# 引擎 ID 到 Schema 的映射
ENGINE_OUTPUT_SCHEMAS = {
    # M01-M07 基础设定引擎
    "engine.project-positioning": M01ProjectPositioningOutput,
    "engine.story-theme": M02StoryThemeOutput,
    "engine.world-rules": M03WorldViewOutput,
    "engine.cultivation-system": M04CultivationSystemOutput,
    "engine.golden-finger": M05GoldenFingerOutput,
    "engine.artifacts": M06ArtifactsOutput,
    "engine.faction": M07FactionsOutput,
    # M08-M12 结构规划引擎
    "engine.timeline": TimelineOutput,
    "engine.volume-structure": VolumeStructureOutput,
    "engine.character-state": CharacterStatesOutput,
    "engine.foreshadowing": ForeshadowingSystemOutput,
    "engine.chapter-spec": ChapterSpecOutput,
    # M13-M14 生成审核引擎
    "engine.chapter-generation": ChapterGenerationOutput,
    "engine.quality-review": QualityReviewOutput,
}


class StateWritebackService:
    """状态回写服务。"""

    def __init__(self, db: AsyncSession) -> None:
        """
        初始化服务。

        Args:
            db: 数据库会话
        """
        self.db = db

    async def validate_engine_output(
        self,
        engine_id: str,
        raw_output: dict[str, Any],
    ) -> EngineOutputValidationResult:
        """
        验证引擎输出。

        Args:
            engine_id: 引擎 ID
            raw_output: 原始输出

        Returns:
            验证结果
        """
        schema_class = ENGINE_OUTPUT_SCHEMAS.get(engine_id)

        if not schema_class:
            return EngineOutputValidationResult(
                is_valid=True,
                warnings=[f"引擎 {engine_id} 没有定义输出 Schema，跳过验证"],
                validated_data=raw_output,
            )

        try:
            validated = schema_class(**raw_output)
            return EngineOutputValidationResult(
                is_valid=True,
                validated_data=validated.model_dump(),
            )
        except Exception as e:
            return EngineOutputValidationResult(
                is_valid=False,
                errors=[f"输出验证失败: {str(e)}"],
                validated_data=None,
            )

    async def writeback_engine_status(
        self,
        project_id: str,
        engine_id: str,
        status: str,
        trace_id: str | None = None,
        output_summary: dict[str, Any] | None = None,
        error_message: str | None = None,
        execution_time_ms: int | None = None,
    ) -> Project:
        """
        回写引擎状态到 project.engine_status。

        Args:
            project_id: 项目 ID
            engine_id: 引擎 ID
            status: 执行状态 (pending/running/completed/failed/skipped)
            trace_id: 关联 Trace ID
            output_summary: 输出摘要
            error_message: 错误信息
            execution_time_ms: 执行时间（毫秒）

        Returns:
            更新后的 Project 对象
        """
        # 获取项目
        result = await self.db.execute(
            select(Project).where(Project.id == project_id)
        )
        project = await result.scalar_one_or_none()

        if not project:
            raise AppException(
                code=ErrorCode.PROJECT_NOT_FOUND,
                message=f"项目不存在: {project_id}",
            )

        # 初始化 engine_status
        if not project.engine_status:
            project.engine_status = {}

        # 更新状态
        status_data = {
            "status": status,
            "last_executed_at": datetime.utcnow().isoformat(),
        }

        if trace_id:
            status_data["trace_id"] = trace_id
        if output_summary is not None:
            status_data["output_summary"] = output_summary
        if error_message:
            status_data["error_message"] = error_message
        if execution_time_ms is not None:
            status_data["execution_time_ms"] = execution_time_ms

        # 保持 retry_count
        existing_status = project.engine_status.get(engine_id, {})
        status_data["retry_count"] = existing_status.get("retry_count", 0)

        project.engine_status[engine_id] = status_data

        await self.db.commit()
        await self.db.refresh(project)

        logger.info(
            f"引擎状态已回写: project_id={project_id}, engine_id={engine_id}, status={status}"
        )

        return project

    async def save_timeline_events(
        self,
        project_id: str,
        timeline_output: TimelineOutput,
        trace_id: str | None = None,
    ) -> list[TimelineEvent]:
        """
        保存时间线事件（M08 输出）。

        Args:
            project_id: 项目 ID
            timeline_output: 时间线输出
            trace_id: 关联 Trace ID

        Returns:
            保存的时间线事件列表
        """
        events = []
        for event_data in timeline_output.events:
            event = TimelineEvent(
                id=str(uuid.uuid4()),
                project_id=project_id,
                chapter=event_data.chapter,
                summary=event_data.summary[:500],  # 限制长度
                impact_level=event_data.impact_level,
                participants=event_data.participants,
            )
            self.db.add(event)
            events.append(event)

        await self.db.commit()

        logger.info(
            f"时间线事件已保存: project_id={project_id}, count={len(events)}"
        )

        return events

    async def save_volumes(
        self,
        project_id: str,
        volume_output: VolumeStructureOutput,
        trace_id: str | None = None,
    ) -> list[Volume]:
        """
        保存卷册结构（M09 输出）。

        Args:
            project_id: 项目 ID
            volume_output: 卷册结构输出
            trace_id: 关联 Trace ID

        Returns:
            保存的卷册列表
        """
        volumes = []
        for vol_data in volume_output.volumes:
            volume = Volume(
                id=str(uuid.uuid4()),
                project_id=project_id,
                volume_number=vol_data.volume_number,
                title=vol_data.title,
                description=vol_data.description,
                start_chapter=vol_data.start_chapter,
                end_chapter=vol_data.end_chapter,
                plot_summary=vol_data.plot_summary,
                main_conflict=vol_data.main_conflict,
                resolution=vol_data.resolution,
                key_characters=vol_data.key_characters,
                key_locations=vol_data.key_locations,
                key_events=vol_data.key_events,
                foreshadowing=vol_data.foreshadowing,
                estimated_words=vol_data.estimated_words,
                created_from_trace=trace_id,
            )
            self.db.add(volume)
            volumes.append(volume)

        await self.db.commit()

        logger.info(
            f"卷册结构已保存: project_id={project_id}, count={len(volumes)}"
        )

        return volumes

    async def save_character_states(
        self,
        project_id: str,
        character_states_output: CharacterStatesOutput,
        trace_id: str | None = None,
    ) -> list[CharacterState]:
        """
        保存角色状态（M10 输出）。

        Args:
            project_id: 项目 ID
            character_states_output: 角色状态输出
            trace_id: 关联 Trace ID

        Returns:
            保存的角色状态列表
        """
        states = []
        for char_data in character_states_output.characters:
            state = CharacterState(
                id=str(uuid.uuid4()),
                project_id=project_id,
                character_id=char_data.character_id,
                chapter=char_data.current_chapter,
                attributes=char_data.attributes.model_dump(),
                relationships=[r.model_dump() for r in char_data.relationships],
                active_goals=char_data.active_goals,
                internal_conflicts=char_data.internal_conflicts,
                character_arc_position=char_data.character_arc_position,
                created_from_trace=trace_id,
            )
            self.db.add(state)
            states.append(state)

        await self.db.commit()

        logger.info(
            f"角色状态已保存: project_id={project_id}, count={len(states)}"
        )

        return states

    async def save_foreshadowings(
        self,
        project_id: str,
        foreshadowing_output: ForeshadowingSystemOutput,
        trace_id: str | None = None,
    ) -> list[Foreshadowing]:
        """
        保存伏笔（M11 输出）。

        Args:
            project_id: 项目 ID
            foreshadowing_output: 伏笔系统输出
            trace_id: 关联 Trace ID

        Returns:
            保存的伏笔列表
        """
        foreshadowings = []
        for fs_data in foreshadowing_output.foreshadowings:
            foreshadowing = Foreshadowing(
                id=str(uuid.uuid4()),
                project_id=project_id,
                summary=fs_data.description[:500],
                status=fs_data.status,
                related_chapters=[fs_data.plant_chapter],
                resolution_chapter=fs_data.resolution_chapter,
            )
            self.db.add(foreshadowing)
            foreshadowings.append(foreshadowing)

        await self.db.commit()

        logger.info(
            f"伏笔已保存: project_id={project_id}, count={len(foreshadowings)}"
        )

        return foreshadowings

    async def process_engine_output(
        self,
        project_id: str,
        engine_id: str,
        raw_output: dict[str, Any],
        trace_id: str | None = None,
        execution_time_ms: int | None = None,
    ) -> dict[str, Any]:
        """
        处理引擎输出：验证、回写状态、保存数据。

        Args:
            project_id: 项目 ID
            engine_id: 引擎 ID
            raw_output: 原始输出
            trace_id: 关联 Trace ID
            execution_time_ms: 执行时间（毫秒）

        Returns:
            处理结果
        """
        # 1. 验证输出
        validation = await self.validate_engine_output(engine_id, raw_output)

        if not validation.is_valid:
            # 验证失败，回写失败状态
            await self.writeback_engine_status(
                project_id=project_id,
                engine_id=engine_id,
                status="failed",
                trace_id=trace_id,
                error_message="; ".join(validation.errors),
                execution_time_ms=execution_time_ms,
            )
            return {
                "success": False,
                "errors": validation.errors,
                "saved_items": 0,
            }

        # 2. 根据引擎类型保存数据（保存成功后再更新状态为 completed）
        saved_count = 0
        try:
            # M01-M07 基础设定引擎 - 保存到 Project 模型
            if engine_id == "engine.project-positioning" and validation.validated_data:
                m01 = M01ProjectPositioningOutput(**validation.validated_data)
                await self.save_m01_output(project_id, m01)
                await self._index_project_settings(project_id)
                saved_count = 1

            elif engine_id == "engine.story-theme" and validation.validated_data:
                m02 = M02StoryThemeOutput(**validation.validated_data)
                await self.save_m02_output(project_id, m02)
                await self._index_project_settings(project_id)
                saved_count = 1

            elif engine_id == "engine.world-rules" and validation.validated_data:
                m03 = M03WorldViewOutput(**validation.validated_data)
                await self.save_m03_output(project_id, m03)
                await self._index_project_settings(project_id)
                saved_count = 1

            elif engine_id == "engine.cultivation-system" and validation.validated_data:
                m04 = M04CultivationSystemOutput(**validation.validated_data)
                await self.save_m04_output(project_id, m04)
                await self._index_project_settings(project_id)
                saved_count = 1

            elif engine_id == "engine.golden-finger" and validation.validated_data:
                m05 = M05GoldenFingerOutput(**validation.validated_data)
                await self.save_m05_output(project_id, m05)
                await self._index_project_settings(project_id)
                saved_count = 1

            elif engine_id == "engine.artifacts" and validation.validated_data:
                m06 = M06ArtifactsOutput(**validation.validated_data)
                await self.save_m06_output(project_id, m06)
                await self._index_project_settings(project_id)
                saved_count = len(m06.artifacts)

            elif engine_id == "engine.faction" and validation.validated_data:
                m07 = M07FactionsOutput(**validation.validated_data)
                await self.save_m07_output(project_id, m07)
                await self._index_project_settings(project_id)
                saved_count = len(m07.factions)

            # M08-M12 结构规划引擎 - 保存到关联表
            elif engine_id == "engine.timeline" and validation.validated_data:
                timeline = TimelineOutput(**validation.validated_data)
                await self.save_timeline_events(project_id, timeline, trace_id)
                saved_count = len(timeline.events)

            elif engine_id == "engine.volume-structure" and validation.validated_data:
                volumes = VolumeStructureOutput(**validation.validated_data)
                await self.save_volumes(project_id, volumes, trace_id)
                saved_count = len(volumes.volumes)

            elif engine_id == "engine.character-state" and validation.validated_data:
                states = CharacterStatesOutput(**validation.validated_data)
                await self.save_character_states(project_id, states, trace_id)
                saved_count = len(states.characters)

            elif engine_id == "engine.foreshadowing" and validation.validated_data:
                foreshadowings = ForeshadowingSystemOutput(**validation.validated_data)
                await self.save_foreshadowings(project_id, foreshadowings, trace_id)
                await self._index_foreshadowings(project_id)
                saved_count = len(foreshadowings.foreshadowings)

            elif engine_id == "engine.chapter-spec" and validation.validated_data:
                # M12 章节规格输出 - 保存到 Chapter.skeleton
                # 使用顶部已导入的 ChapterSpecOutput
                spec_output = ChapterSpecOutput(**validation.validated_data)

                # 字段映射：将引擎输出字段映射到文档要求的字段名
                # 引擎输出字段 -> 文档要求字段
                skeleton_mapped = self._map_chapter_spec_to_document_format(spec_output)

                # 查找对应章节（可能已存在）
                chapter_number = spec_output.chapter_number
                chapter_result = await self.db.execute(
                    select(Chapter).where(
                        Chapter.project_id == project_id,
                        Chapter.chapter_number == chapter_number,
                    )
                )
                chapter = await chapter_result.scalar_one_or_none()

                if chapter:
                    # 更新现有章节的 skeleton 字段
                    chapter.skeleton = skeleton_mapped
                    saved_count = 1
                else:
                    # 如果章节不存在，创建一个占位章节
                    chapter = Chapter(
                        id=str(uuid.uuid4()),
                        project_id=project_id,
                        chapter_number=chapter_number,
                        title=spec_output.title or f"第{chapter_number}章",
                        content="",  # 内容尚未生成
                        word_count=0,
                        skeleton=skeleton_mapped,
                    )
                    self.db.add(chapter)
                    saved_count = 1

                # 提交数据到数据库
                await self.db.commit()

            # M13-M14 生成审核引擎 - 保存到章节和版本
            elif engine_id == "engine.chapter-generation" and validation.validated_data:
                from src.services.quality_service import ChapterVersionService
                gen_output = ChapterGenerationOutput(**validation.validated_data)
                chapter_version_service = ChapterVersionService(self.db)

                # 查找或创建章节
                chapter_result = await self.db.execute(
                    select(Chapter).where(
                        Chapter.project_id == project_id,
                        Chapter.chapter_number == gen_output.chapter_number,
                    )
                )
                chapter = await chapter_result.scalar_one_or_none()

                if not chapter:
                    chapter = Chapter(
                        id=str(uuid.uuid4()),
                        project_id=project_id,
                        chapter_number=gen_output.chapter_number,
                        title=gen_output.title,
                        content=gen_output.content,
                        word_count=gen_output.word_count,
                    )
                    self.db.add(chapter)
                    await self.db.flush()
                else:
                    chapter.title = gen_output.title
                    chapter.content = gen_output.content
                    chapter.word_count = gen_output.word_count

                # 创建章节版本（create_version 内部已 commit）
                version = await chapter_version_service.create_version(
                    project_id=project_id,
                    chapter_id=chapter.id,
                    content=gen_output.content,
                    generation_method="ai_generated",
                    trace_id=trace_id,
                )
                await self._index_chapter_content(project_id, gen_output.chapter_number)
                # 注意：create_version 内部已 commit，不需要再次 commit
                saved_count = 1

            elif engine_id == "engine.quality-review" and validation.validated_data:
                review_output = QualityReviewOutput(**validation.validated_data)

                # 根据 chapter_number 反查章节 ID
                chapter_result = await self.db.execute(
                    select(Chapter).where(
                        Chapter.project_id == project_id,
                        Chapter.chapter_number == review_output.chapter_number,
                    )
                )
                chapter = await chapter_result.scalar_one_or_none()

                # 如果章节不存在，创建占位章节（与 chapter-spec 分支一致）
                if not chapter:
                    logger.warning(
                        f"质量审核时章节不存在，创建占位章节: project_id={project_id}, "
                        f"chapter_number={review_output.chapter_number}"
                    )
                    chapter = Chapter(
                        id=str(uuid.uuid4()),
                        project_id=project_id,
                        chapter_number=review_output.chapter_number,
                        title=f"第{review_output.chapter_number}章",
                        content="",
                        word_count=0,
                    )
                    self.db.add(chapter)
                    await self.db.flush()  # 获取章节 ID

                # 保存质量报告
                report = QualityReport(
                    id=str(uuid.uuid4()),
                    project_id=project_id,
                    chapter_id=chapter.id,  # 使用实际章节 ID
                    chapter_number=review_output.chapter_number,
                    overall_score=review_output.overall_score,
                    dimension_scores=review_output.dimension_scores.model_dump(),
                    issues=[i.model_dump() for i in review_output.issues],
                    violated_rules=[r.model_dump() for r in review_output.violated_rules],
                    suggestions=review_output.suggestions,
                    is_passed=review_output.is_passed,
                    needs_rewrite=review_output.needs_rewrite,
                    trace_id=trace_id,
                    version=1,
                )
                self.db.add(report)
                await self.db.commit()
                saved_count = 1


        except Exception as e:
            logger.error(f"保存引擎输出失败: engine_id={engine_id}, error={e}", exc_info=True)
            # 保存失败，回写失败状态
            await self.writeback_engine_status(
                project_id=project_id,
                engine_id=engine_id,
                status="failed",
                trace_id=trace_id,
                error_message=f"保存数据失败: {str(e)}",
                execution_time_ms=execution_time_ms,
            )
            return {
                "success": False,
                "errors": [f"保存数据失败: {str(e)}"],
                "saved_items": 0,
            }

        # 3. 保存成功，回写成功状态
        await self.writeback_engine_status(
            project_id=project_id,
            engine_id=engine_id,
            status="completed",
            trace_id=trace_id,
            output_summary={
                "items_count": saved_count,
            },
            execution_time_ms=execution_time_ms,
        )

        return {
            "success": True,
            "warnings": validation.warnings,
            "saved_items": saved_count,
            "validated_data": validation.validated_data,
        }

    async def _index_project_settings(self, project_id: str) -> None:
        """将项目设定索引到 RAG 向量库。"""
        try:
            from src.rag import IndexManager

            index_manager = IndexManager(db=self.db)
            await index_manager.index_project_settings(project_id)
        except Exception as e:
            logger.warning(f"RAG 设定索引失败: project_id={project_id}, error={e}")

    async def _index_chapter_content(self, project_id: str, chapter_number: int) -> None:
        """将章节内容索引到 RAG 向量库。"""
        try:
            from src.rag import IndexManager

            index_manager = IndexManager(db=self.db)
            await index_manager.index_chapter_content(project_id, chapter_number)
        except Exception as e:
            logger.warning(
                f"RAG 章节索引失败: project_id={project_id}, chapter={chapter_number}, error={e}"
            )

    async def _index_foreshadowings(self, project_id: str) -> None:
        """将伏笔索引到 RAG 向量库。"""
        try:
            from src.rag import IndexManager

            index_manager = IndexManager(db=self.db)
            await index_manager.index_foreshadowings(project_id)
        except Exception as e:
            logger.warning(f"RAG 伏笔索引失败: project_id={project_id}, error={e}")

    def _count_output_items(self, engine_id: str, raw_output: dict[str, Any]) -> int:
        """统计输出项数量。"""
        if engine_id == "engine.timeline":
            return len(raw_output.get("events", []))
        elif engine_id == "engine.volume-structure":
            return len(raw_output.get("volumes", []))
        elif engine_id == "engine.character-state":
            return len(raw_output.get("characters", []))
        elif engine_id == "engine.foreshadowing":
            return len(raw_output.get("foreshadowings", []))
        elif engine_id == "engine.chapter-spec":
            return 1
        elif engine_id == "engine.project-positioning":
            return 1
        elif engine_id == "engine.story-theme":
            return 1
        elif engine_id == "engine.world-rules":
            return 1
        elif engine_id == "engine.cultivation-system":
            return 1
        elif engine_id == "engine.golden-finger":
            return 1
        elif engine_id == "engine.artifacts":
            return len(raw_output.get("artifacts", []))
        elif engine_id == "engine.faction":
            return len(raw_output.get("factions", []))
        elif engine_id == "engine.chapter-generation":
            return 1
        elif engine_id == "engine.quality-review":
            return 1
        return 0

    async def save_m01_output(
        self,
        project_id: str,
        m01_output: M01ProjectPositioningOutput,
    ) -> Project:
        """
        保存 M01 项目定位输出到 Project 模型。

        Args:
            project_id: 项目 ID
            m01_output: M01 输出

        Returns:
            更新后的 Project 对象
        """
        result = await self.db.execute(
            select(Project).where(Project.id == project_id)
        )
        project = await result.scalar_one_or_none()

        if not project:
            raise AppException(
                code=ErrorCode.PROJECT_NOT_FOUND,
                message=f"项目不存在: {project_id}",
            )

        # 保存受众画像
        # 处理 dict 和 object 两种情况
        target_audience = None
        if isinstance(m01_output, dict):
            target_audience = m01_output.get("target_audience") or m01_output.get("data", {}).get("target_audience")
        else:
            target_audience = getattr(m01_output, "target_audience", None)

        if target_audience:
            if isinstance(target_audience, dict):
                project.audience_age_range = target_audience.get("age_range")
                project.audience_gender = target_audience.get("gender")
                project.audience_interests = {
                    "interests": target_audience.get("interests"),
                    "reading_habits": target_audience.get("reading_habits"),
                }
            else:
                project.audience_age_range = target_audience.age_range
                project.audience_gender = target_audience.gender
                project.audience_interests = {
                    "interests": target_audience.interests,
                    "reading_habits": target_audience.reading_habits,
                }

        # 保存创作约束
        restrictions = None
        quality_constraints = None
        if isinstance(m01_output, dict):
            restrictions = m01_output.get("restrictions") or m01_output.get("data", {}).get("restrictions")
            quality_constraints = m01_output.get("quality_constraints") or m01_output.get("data", {}).get("quality_constraints")
        else:
            restrictions = getattr(m01_output, "restrictions", None)
            quality_constraints = getattr(m01_output, "quality_constraints", None)

        if restrictions:
            if isinstance(restrictions, list):
                project.restrictions = {
                    "zones": [r if isinstance(r, dict) else r.model_dump() for r in restrictions],
                }
            else:
                project.restrictions = {"zones": restrictions}
        if quality_constraints:
            project.quality_constraints = quality_constraints

        # 保存风格模板
        style_template = None
        if isinstance(m01_output, dict):
            style_template = m01_output.get("style_template") or m01_output.get("data", {}).get("style_template")
        else:
            style_template = getattr(m01_output, "style_template", None)

        if style_template:
            if isinstance(style_template, dict):
                project.narrative_style = style_template.get("narrative_style")
                project.dialogue_style = style_template.get("dialogue_style")
                project.description_style = style_template.get("description_style")
                project.pacing_preference = style_template.get("pacing_preference")
            else:
                project.narrative_style = style_template.narrative_style
                project.dialogue_style = style_template.dialogue_style
                project.description_style = style_template.description_style
                project.pacing_preference = style_template.pacing_preference

        await self.db.commit()
        await self.db.refresh(project)

        logger.info(f"M01 输出已保存: project_id={project_id}")
        return project

    async def save_m02_output(
        self,
        project_id: str,
        m02_output: M02StoryThemeOutput,
    ) -> Project:
        """
        保存 M02 故事主题输出到 Project 模型。

        Args:
            project_id: 项目 ID
            m02_output: M02 输出

        Returns:
            更新后的 Project 对象
        """
        result = await self.db.execute(
            select(Project).where(Project.id == project_id)
        )
        project = await result.scalar_one_or_none()

        if not project:
            raise AppException(
                code=ErrorCode.PROJECT_NOT_FOUND,
                message=f"项目不存在: {project_id}",
            )

        project.theme_main = m02_output.theme_main
        project.theme_sub = m02_output.theme_sub
        project.core_conflict = m02_output.core_conflict
        project.story_tone = m02_output.story_tone

        # 保存主题元素到新字段
        if m02_output.thematic_elements:
            project.thematic_elements = m02_output.thematic_elements

        await self.db.commit()
        await self.db.refresh(project)

        logger.info(f"M02 输出已保存: project_id={project_id}")
        return project

    async def save_m03_output(
        self,
        project_id: str,
        m03_output: M03WorldViewOutput,
    ) -> Project:
        """
        保存 M03 世界观输出到 Project 模型。

        Args:
            project_id: 项目 ID
            m03_output: M03 输出

        Returns:
            更新后的 Project 对象
        """
        result = await self.db.execute(
            select(Project).where(Project.id == project_id)
        )
        project = await result.scalar_one_or_none()

        if not project:
            raise AppException(
                code=ErrorCode.PROJECT_NOT_FOUND,
                message=f"项目不存在: {project_id}",
            )

        project.world_overview = m03_output.world_overview
        project.world_rules = {"rules": [r.model_dump() for r in m03_output.world_rules]}
        project.geography = {"locations": [g.model_dump() for g in m03_output.geography]}
        project.power_system = m03_output.power_system.model_dump()

        await self.db.commit()
        await self.db.refresh(project)

        logger.info(f"M03 输出已保存: project_id={project_id}")
        return project

    async def save_m04_output(
        self,
        project_id: str,
        m04_output: M04CultivationSystemOutput,
    ) -> Project:
        """
        保存 M04 修炼体系输出到 Project 模型。

        Args:
            project_id: 项目 ID
            m04_output: M04 输出

        Returns:
            更新后的 Project 对象
        """
        result = await self.db.execute(
            select(Project).where(Project.id == project_id)
        )
        project = await result.scalar_one_or_none()

        if not project:
            raise AppException(
                code=ErrorCode.PROJECT_NOT_FOUND,
                message=f"项目不存在: {project_id}",
            )

        project.cultivation_levels = [lvl.model_dump() for lvl in m04_output.cultivation_levels]
        project.cultivation_methods = {
            k: v.model_dump() for k, v in m04_output.cultivation_methods.items()
        }
        project.cultivation_resources = m04_output.cultivation_resources

        await self.db.commit()
        await self.db.refresh(project)

        logger.info(f"M04 输出已保存: project_id={project_id}")
        return project

    async def save_m05_output(
        self,
        project_id: str,
        m05_output: M05GoldenFingerOutput,
    ) -> Project:
        """
        保存 M05 金手指输出到 Project 模型。

        Args:
            project_id: 项目 ID
            m05_output: M05 输出

        Returns:
            更新后的 Project 对象
        """
        result = await self.db.execute(
            select(Project).where(Project.id == project_id)
        )
        project = await result.scalar_one_or_none()

        if not project:
            raise AppException(
                code=ErrorCode.PROJECT_NOT_FOUND,
                message=f"项目不存在: {project_id}",
            )

        project.golden_finger_type = m05_output.type
        project.golden_finger_description = m05_output.description
        project.golden_finger_origin = m05_output.origin
        project.golden_finger_abilities = [a.model_dump() for a in m05_output.abilities]
        project.golden_finger_growth_system = m05_output.growth_system

        await self.db.commit()
        await self.db.refresh(project)

        logger.info(f"M05 输出已保存: project_id={project_id}")
        return project

    async def save_m06_output(
        self,
        project_id: str,
        m06_output: M06ArtifactsOutput,
    ) -> Project:
        """
        保存 M06 法宝输出到 Project 模型。

        Args:
            project_id: 项目 ID
            m06_output: M06 输出

        Returns:
            更新后的 Project 对象
        """
        result = await self.db.execute(
            select(Project).where(Project.id == project_id)
        )
        project = await result.scalar_one_or_none()

        if not project:
            raise AppException(
                code=ErrorCode.PROJECT_NOT_FOUND,
                message=f"项目不存在: {project_id}",
            )

        project.artifacts = [a.model_dump() for a in m06_output.artifacts]
        project.artifact_categories = m06_output.artifact_categories

        await self.db.commit()
        await self.db.refresh(project)

        logger.info(f"M06 输出已保存: project_id={project_id}")
        return project

    async def save_m07_output(
        self,
        project_id: str,
        m07_output: M07FactionsOutput,
    ) -> Project:
        """
        保存 M07 势力输出到 Project 模型。

        Args:
            project_id: 项目 ID
            m07_output: M07 输出

        Returns:
            更新后的 Project 对象
        """
        result = await self.db.execute(
            select(Project).where(Project.id == project_id)
        )
        project = await result.scalar_one_or_none()

        if not project:
            raise AppException(
                code=ErrorCode.PROJECT_NOT_FOUND,
                message=f"项目不存在: {project_id}",
            )

        project.factions = [f.model_dump() for f in m07_output.factions]
        project.power_structure = m07_output.power_structure.model_dump()

        await self.db.commit()
        await self.db.refresh(project)

        logger.info(f"M07 输出已保存: project_id={project_id}")
        return project
