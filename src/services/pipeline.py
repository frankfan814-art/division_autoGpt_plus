"""生成流水线服务 - M12→M13→M14→M10 管道。

处理章节生成的完整流程：
1. M12: 章节规格规划
2. M13: 章节内容生成
3. M14: 质量审核
4. M10: 人物状态更新
5. 双轨校验（内容连贯性 + 人物一致性）
"""

import logging
import json
from datetime import datetime
from typing import Any
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from src.engines import get_registry, EngineTask, TaskContext
from src.prompts import get_prompt_builder
from src.services import get_llm_client
from src.models.project import Project
from src.models.chapter import Chapter
from src.models.character import Character
from src.models.character_state import CharacterState
from src.models.quality_report import QualityReport, ChapterVersion
from src.models.batch_task import BatchGenerationTask
from src.core.exceptions import EngineExecutionException, QualityCheckException

logger = logging.getLogger(__name__)

# RAG 系统是可选的
try:
    from src.rag import get_retrieval_coordinator, RetrievalOptions, MemoryLevel
    RAG_AVAILABLE = True
except ImportError:
    RAG_AVAILABLE = False
    logger.warning("RAG system not available, retrieval features will be disabled")


class DualTrackValidationService:
    """
    双轨校验服务。

    轨1: 内容连贯性校验（Coherence Check）
    - 检查章节内部逻辑连贯性
    - 检查与前置章节的情节连续性
    - 检查伏笔埋设与回收

    轨2: 人物一致性校验（Character Consistency Check）
    - 检查人物属性变化合理性
    - 检查人物行为与性格一致性
    - 检查人物位置移动合理性
    """

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def validate_chapter(
        self,
        chapter: Chapter,
        chapter_content: str,
        quality_report: dict[str, Any],
    ) -> dict[str, Any]:
        """
        执行双轨校验。

        Args:
            chapter: 章节对象
            chapter_content: 章节内容
            quality_report: 质量报告

        Returns:
            校验结果
        """
        results = {
            "track1_coherence": {"passed": True, "issues": []},
            "track2_character_consistency": {"passed": True, "issues": []},
            "overall_passed": True,
        }

        # 轨1: 内容连贯性校验
        coherence_result = await self._coherence_check(chapter, chapter_content)
        results["track1_coherence"] = coherence_result

        # 轨2: 人物一致性校验
        character_result = await self._character_consistency_check(
            chapter, chapter_content
        )
        results["track2_character_consistency"] = character_result

        # 综合判断
        results["overall_passed"] = (
            coherence_result["passed"] and character_result["passed"]
        )

        return results

    async def _coherence_check(
        self, chapter: Chapter, chapter_content: str
    ) -> dict[str, Any]:
        """
        轨1: 内容连贯性校验。

        检查项：
        - 章节内部逻辑连贯性
        - 与前置章节的情节连续性
        - 伏笔埋设与回收
        """
        issues = []

        # 1. 检查与前置章节的连续性
        if chapter.chapter_number > 1:
            continuity_issues = await self._check_plot_continuity(chapter)
            issues.extend(continuity_issues)

        # 2. 检查章节内部连贯性
        coherence_issues = await self._check_internal_coherence(
            chapter, chapter_content
        )
        issues.extend(coherence_issues)

        # 3. 检查伏笔一致性
        foreshadowing_issues = await self._check_foreshadowing_consistency(
            chapter, chapter_content
        )
        issues.extend(foreshadowing_issues)

        return {
            "passed": len(issues) == 0,
            "issues": issues,
            "check_count": 3,
        }

    async def _character_consistency_check(
        self, chapter: Chapter, chapter_content: str
    ) -> dict[str, Any]:
        """
        轨2: 人物一致性校验。

        检查项：
        - 人物属性变化合理性
        - 人物行为与性格一致性
        - 人物位置移动合理性
        - 技能/物品使用合法性
        """
        issues = []

        # 获取本章出现的人物
        characters = await self._get_chapter_characters(chapter)

        for character in characters:
            # 1. 检查属性变化合理性
            attr_issues = await self._check_attribute_changes(character, chapter)
            issues.extend(attr_issues)

            # 2. 检查行为一致性
            behavior_issues = await self._check_behavior_consistency(
                character, chapter, chapter_content
            )
            issues.extend(behavior_issues)

            # 3. 检查位置移动
            location_issues = await self._check_location_movement(
                character, chapter, chapter_content
            )
            issues.extend(location_issues)

        return {
            "passed": len(issues) == 0,
            "issues": issues,
            "characters_checked": len(characters),
        }

    async def _check_plot_continuity(
        self, chapter: Chapter
    ) -> list[dict[str, Any]]:
        """检查情节连续性。"""
        issues = []

        # 获取前置章节
        if chapter.chapter_number > 1:
            result = await self.db.execute(
                select(Chapter)
                .where(
                    Chapter.project_id == chapter.project_id,
                    Chapter.chapter_number == chapter.chapter_number - 1,
                )
            )
            prev_chapter = await result.scalar_one_or_none()

            if prev_chapter:
                # 检查情节连续性：比较前后章节的关键要素
                # 1. 检查内容长度是否异常
                if prev_chapter.word_count and chapter.word_count:
                    length_diff = abs(chapter.word_count - prev_chapter.word_count)
                    if length_diff > prev_chapter.word_count * 0.8:
                        issues.append({
                            "type": "plot_continuity",
                            "severity": "warning",
                            "description": f"章节字数变化过大: 前章 {prev_chapter.word_count} 字, 本章 {chapter.word_count} 字",
                            "prev_chapter": prev_chapter.chapter_number,
                            "prev_words": prev_chapter.word_count,
                            "current_words": chapter.word_count,
                        })

                # 2. 检查标题连贯性（如果有标题）
                if prev_chapter.title and chapter.title:
                    # 简单检查：标题格式是否一致
                    prev_has_part = "第" in prev_chapter.title and "章" in prev_chapter.title
                    curr_has_part = "第" in chapter.title and "章" in chapter.title
                    if prev_has_part != curr_has_part:
                        issues.append({
                            "type": "plot_continuity",
                            "severity": "info",
                            "description": "章节标题格式不一致",
                            "prev_title": prev_chapter.title,
                            "current_title": chapter.title,
                        })

        return issues

    async def _check_internal_coherence(
        self, chapter: Chapter, chapter_content: str
    ) -> list[dict[str, Any]]:
        """检查章节内部连贯性。"""
        issues = []

        # 检查章节长度
        if chapter.word_count and chapter.word_count < 500:
            issues.append({
                "type": "coherence",
                "severity": "warning",
                "description": "章节字数过少，可能影响情节完整性",
                "word_count": chapter.word_count,
            })

        # 检查内容结构
        if chapter_content:
            # 简单检查：是否有明显的分段
            paragraph_count = len([p for p in chapter_content.split("\n") if p.strip()])
            if paragraph_count < 3:
                issues.append({
                    "type": "coherence",
                    "severity": "info",
                    "description": "章节分段较少，建议增加段落划分",
                    "paragraph_count": paragraph_count,
                })

        return issues

    async def _check_foreshadowing_consistency(
        self, chapter: Chapter, chapter_content: str
    ) -> list[dict[str, Any]]:
        """检查伏笔一致性。"""
        issues = []

        # 获取项目所有伏笔
        from src.models.foreshadowing import Foreshadowing

        result = await self.db.execute(
            select(Foreshadowing).where(
                Foreshadowing.project_id == chapter.project_id
            )
        )
        scalars_result = await result.scalars()

        foreshadowings = await scalars_result.all()

        # 检查是否有需要在本章回收但未回收的伏笔
        for foreshadowing in foreshadowings:
            if (
                foreshadowing.resolution_chapter == chapter.chapter_number
                and foreshadowing.status != "resolved"
            ):
                # 检查章节内容中是否包含伏笔回收的迹象
                # 这里简化处理，实际应该使用更复杂的NLP
                if foreshadowing.title and foreshadowing.title not in chapter_content:
                    issues.append({
                        "type": "foreshadowing",
                        "severity": "warning",
                        "description": f"伏笔 '{foreshadowing.title}' 应在本章回收但未发现",
                        "foreshadowing_id": str(foreshadowing.id),
                    })

        return issues

    async def _get_chapter_characters(self, chapter: Chapter) -> list[Character]:
        """获取章节中出现的人物。"""
        # 从章节的 skeleton 中提取人物信息
        if chapter.skeleton and isinstance(chapter.skeleton, dict):
            character_ids = chapter.skeleton.get("required_characters", [])
            if character_ids:
                result = await self.db.execute(
                    select(Character).where(
                        Character.id.in_(character_ids),
                        Character.project_id == chapter.project_id,
                    )
                )
                scalars_result = await result.scalars()
        return list(await scalars_result.all())

        # 如果没有明确指定，获取项目所有人物
        result = await self.db.execute(
            select(Character).where(
                Character.project_id == chapter.project_id
            )
        )
        scalars_result = await result.scalars()
        return list(await scalars_result.all())

    async def _check_attribute_changes(
        self, character: Character, chapter: Chapter
    ) -> list[dict[str, Any]]:
        """检查属性变化合理性。"""
        issues = []

        # 获取人物上一章的状态
        result = await self.db.execute(
            select(CharacterState)
            .where(
                CharacterState.project_id == chapter.project_id,
                CharacterState.character_id == str(character.id),
                CharacterState.last_appeared_chapter == chapter.chapter_number - 1,
            )
            .order_by(CharacterState.created_at.desc())
            .limit(1)
        )
        prev_state = await result.scalar_one_or_none()

        # 获取当前状态
        result = await self.db.execute(
            select(CharacterState)
            .where(
                CharacterState.project_id == chapter.project_id,
                CharacterState.character_id == str(character.id),
                CharacterState.last_appeared_chapter == chapter.chapter_number,
            )
        )
        curr_state = await result.scalar_one_or_none()

        if prev_state and curr_state:
            # 检查修为变化是否合理
            if prev_state.realm and curr_state.realm:
                # 常见修炼等级排序
                realm_order = [
                    "凡人", "炼气", "筑基", "金丹", "元婴", "化神", "炼虚", "合体", "大乘", "渡劫"
                ]

                def get_realm_level(realm: str) -> int:
                    for i, r in enumerate(realm_order):
                        if r in realm:
                            return i
                    return 999

                prev_level = get_realm_level(prev_state.realm)
                curr_level = get_realm_level(curr_state.realm)

                # 检查是否倒退（同一章内不应该倒退）
                if curr_level < prev_level and curr_level < 900:
                    issues.append({
                        "type": "character_consistency",
                        "severity": "warning",
                        "description": f"角色 {character.name} 修为可能倒退: {prev_state.realm} -> {curr_state.realm}",
                        "character_id": str(character.id),
                        "prev_realm": prev_state.realm,
                        "curr_realm": curr_state.realm,
                    })

                # 检查跨度过大（同一章内跨度过大可能不合理）
                if curr_level > prev_level and curr_level - prev_level > 3:
                    issues.append({
                        "type": "character_consistency",
                        "severity": "info",
                        "description": f"角色 {character.name} 修为跨度过大: {prev_state.realm} -> {curr_state.realm}",
                        "character_id": str(character.id),
                        "prev_realm": prev_state.realm,
                        "curr_realm": curr_state.realm,
                    })

        return issues

    async def _check_behavior_consistency(
        self, character: Character, chapter: Chapter, chapter_content: str
    ) -> list[dict[str, Any]]:
        """检查行为一致性。"""
        issues = []

        # 这里可以添加更复杂的人物行为分析
        # 例如：检查人物行为是否与其性格设定一致

        return issues

    async def _check_location_movement(
        self, character: Character, chapter: Chapter, chapter_content: str
    ) -> list[dict[str, Any]]:
        """检查位置移动合理性。"""
        issues = []

        # 获取上一章的位置
        result = await self.db.execute(
            select(CharacterState)
            .where(
                CharacterState.project_id == chapter.project_id,
                CharacterState.character_id == str(character.id),
                CharacterState.last_appeared_chapter == chapter.chapter_number - 1,
            )
            .order_by(CharacterState.created_at.desc())
            .limit(1)
        )
        prev_state = await result.scalar_one_or_none()

        # 获取当前位置
        result = await self.db.execute(
            select(CharacterState)
            .where(
                CharacterState.project_id == chapter.project_id,
                CharacterState.character_id == str(character.id),
                CharacterState.last_appeared_chapter == chapter.chapter_number,
            )
        )
        curr_state = await result.scalar_one_or_none()

        if prev_state and curr_state:
            if (
                prev_state.location
                and curr_state.location
                and prev_state.location != curr_state.location
            ):
                # 检查位置变化是否合理（瞬移是否合理）
                # 简单检查：如果位置完全不同且在同一章内，可能不合理
                prev_location = prev_state.location.strip()
                curr_location = curr_state.location.strip()

                # 检查是否是明显的瞬移（位置名称完全不相关）
                if prev_location and curr_location:
                    # 提取地点关键词进行简单比较
                    prev_keywords = set(prev_location.split())
                    curr_keywords = set(curr_location.split())
                    overlap = prev_keywords & curr_keywords

                    # 如果没有共同关键词且两个位置看起来是不同地点
                    if not overlap and len(prev_location) > 2 and len(curr_location) > 2:
                        issues.append({
                            "type": "character_consistency",
                            "severity": "info",
                            "description": f"角色 {character.name} 位置发生明显变化: {prev_location} -> {curr_location}",
                            "character_id": str(character.id),
                            "prev_location": prev_location,
                            "curr_location": curr_location,
                        })

        return issues


class GenerationPipeline:
    """
    生成流水线 - M12→M13→M14→M10。

    支持单章节生成和批量生成。
    """

    def __init__(self, db: AsyncSession, project_id: str):
        """
        初始化流水线。

        Args:
            db: 数据库会话
            project_id: 项目 ID
        """
        self.db = db
        self.project_id = project_id
        self.registry = get_registry()
        self.llm_client = get_llm_client()
        self.prompt_builder = get_prompt_builder()
        self.retrieval_coordinator = get_retrieval_coordinator() if RAG_AVAILABLE else None
        self.dual_track_validator = DualTrackValidationService(db)

    async def generate_chapter(
        self,
        chapter_number: int,
        context: dict[str, Any] | None = None,
        config: dict[str, Any] | None = None,
        include_quality: bool = True,
    ) -> dict[str, Any]:
        """
        生成单个章节 - 完整的 M12→M13→M14→M10 流程。

        支持重写循环：
        - M12→M13→M14→M10 最多重写 3 次
        - 超过重写次数进入人工复核队列

        Args:
            chapter_number: 章节号
            context: 上下文信息（卷纲、前置摘要等）
            config: 配置参数（模型、温度、重试次数等）
            include_quality: 是否包含质量审核

        Returns:
            生成结果字典，包含章节、质量报告、状态更新等
        """
        config = config or {}
        context = context or {}

        # 重写循环配置
        max_rewrites = config.get("max_rewrites", 3)
        min_quality_score = config.get("min_quality_score", 60)

        logger.info(f"开始生成第 {chapter_number} 章（最大重写次数: {max_rewrites}）")

        # 1. 获取项目信息
        project = await self._get_project()
        if not project:
            raise EngineExecutionException(
                "chapter-generation",
                f"项目不存在: {self.project_id}",
            )

        # 2. 创建任务上下文
        task_context = await self._build_context(chapter_number, project, context)

        # 3. M12: 章节规格规划（只执行一次）
        logger.info(f"[M12] 生成第 {chapter_number} 章节规格")
        chapter_spec = await self._m12_chapter_spec(
            chapter_number, task_context, config
        )

        # 重写循环变量
        rewrite_count = 0
        chapter_content = None
        trace_id_m13 = None
        quality_report = {
            "overall_score": 0,
            "is_passed": False,
            "needs_rewrite": False,
        }
        dual_track_result = {
            "overall_passed": False,
        }

        # 重写循环：M13→M14→M10
        while rewrite_count <= max_rewrites:
            current_attempt = rewrite_count + 1
            logger.info(f"[重写循环] 第 {current_attempt} 次尝试（最大: {max_rewrites + 1}）")

            # 4. M13: 章节内容生成
            logger.info(f"[M13] 生成第 {chapter_number} 章节内容（尝试 {current_attempt}）")
            chapter_content, trace_id_m13 = await self._m13_generate_chapter(
                chapter_number, chapter_spec, task_context, config
            )

            # 5. 创建/更新章节记录
            chapter = await self._save_chapter(
                chapter_number, chapter_spec, chapter_content
            )

            if not include_quality:
                # 不需要质量审核，直接跳出循环
                break

            # 6. M14: 质量审核
            logger.info(f"[M14] 审核第 {chapter_number} 章节质量（尝试 {current_attempt}）")
            quality_report = await self._m14_quality_check(
                chapter, chapter_spec, chapter_content, config
            )

            # 7. 保存质量报告和版本
            await self._save_quality_report_and_version(
                chapter, quality_report, trace_id_m13, chapter_content
            )

            # 8. 双轨校验（内容连贯性 + 人物一致性）
            logger.info(f"[双轨校验] 执行第 {chapter_number} 章节双轨校验（尝试 {current_attempt}）")
            dual_track_result = await self.dual_track_validator.validate_chapter(
                chapter, chapter_content, quality_report
            )

            # 保存双轨校验结果到章节元数据
            if not chapter.meta:
                chapter.meta = {}
            chapter.meta["dual_track_validation"] = dual_track_result

            # 更新重写计数
            chapter.rewrite_count = rewrite_count
            await self.db.commit()

            # 检查是否通过
            passed = (
                quality_report["is_passed"] and
                dual_track_result["overall_passed"] and
                quality_report["overall_score"] >= min_quality_score
            )

            if passed:
                logger.info(f"[重写循环] 第 {current_attempt} 次尝试通过质量检查")
                # 9. M10: 人物状态更新
                logger.info(f"[M10] 更新第 {chapter_number} 章节人物状态")
                await self._m10_update_character_states(
                    chapter_number, chapter_content, task_context
                )
                break
            else:
                logger.warning(
                    f"[重写循环] 第 {current_attempt} 次尝试未通过: "
                    f"quality_passed={quality_report['is_passed']}, "
                    f"dual_track_passed={dual_track_result['overall_passed']}, "
                    f"score={quality_report['overall_score']}"
                )

                # 检查是否达到最大重写次数
                if rewrite_count >= max_rewrites:
                    logger.error(f"[重写循环] 达到最大重写次数 {max_rewrites}，进入人工复核队列")
                    # 标记需要人工复核
                    chapter.needs_manual_review = True
                    chapter.quality_passed = False
                    chapter.quality_score = quality_report["overall_score"]
                    await self.db.commit()

                    # 添加到人工复核队列（通过元数据标记）
                    if not chapter.meta:
                        chapter.meta = {}
                    chapter.meta["manual_review"] = {
                        "status": "pending",
                        "reason": "max_rewrites_exceeded",
                        "rewrite_count": rewrite_count,
                        "final_quality_score": quality_report["overall_score"],
                        "final_dual_track_passed": dual_track_result["overall_passed"],
                        "quality_issues": quality_report.get("issues", []),
                        "dual_track_issues": dual_track_result.get("track1_coherence", {}).get("issues", []) +
                                           dual_track_result.get("track2_character_consistency", {}).get("issues", []),
                    }
                    await self.db.commit()
                    break

                # 增加重写计数，继续循环
                rewrite_count += 1
                # 在下次生成前更新章节规格，添加质量反馈
                chapter_spec["quality_feedback"] = {
                    "previous_score": quality_report["overall_score"],
                    "issues": quality_report.get("issues", []),
                    "suggestions": quality_report.get("suggestions", []),
                    "dual_track_issues": dual_track_result.get("track1_coherence", {}).get("issues", []) +
                                       dual_track_result.get("track2_character_consistency", {}).get("issues", []),
                }

        # 10. 更新项目统计
        await self._update_project_stats()

        # 11. RAG 索引
        await self._index_chapter_content(chapter, chapter_content)
        await self._index_facts_and_foreshadowings(chapter_number)

        return {
            "chapter_number": chapter_number,
            "chapter_id": str(chapter.id),
            "title": chapter.title,
            "word_count": chapter.word_count,
            "quality_score": quality_report["overall_score"],
            "is_passed": quality_report["is_passed"],
            "needs_rewrite": quality_report.get("needs_rewrite", False),
            "rewrite_count": rewrite_count,
            "needs_manual_review": bool(chapter.needs_manual_review),
            "dual_track_validation": dual_track_result,
            "character_states_updated": quality_report["is_passed"] and dual_track_result["overall_passed"],
        }

    async def _m12_chapter_spec(
        self,
        chapter_number: int,
        context: TaskContext,
        config: dict[str, Any],
    ) -> dict[str, Any]:
        """M12: 章节规格规划。"""
        engine_id = "engine.chapter-spec"
        engine = self.registry.get_instance(
            engine_id,
            llm_client=self.llm_client,
            prompt_builder=self.prompt_builder,
        )

        # 构建输入
        input_data = {
            "chapter_number": chapter_number,
            "volume_outline": context.get_shared_state("current_volume_outline"),
            "previous_summary": context.get_shared_state("previous_summary"),
            "plot_requirements": context.get_shared_state("plot_requirements"),
            "word_target": context.get_shared_state("target_words", 3000),
            "key_characters": context.get_shared_state("active_characters", []),
            "key_locations": context.get_shared_state("active_locations", []),
        }

        task = EngineTask(
            task_id=str(uuid4()),
            type="chapter-spec",
            input=input_data,
            context=context,
        )

        result = await engine.execute(task)

        if not result.success:
            raise EngineExecutionException(
                engine_id,
                f"M12 章节规格生成失败: {result.error}",
            )

        # 提取章节规格
        chapter_spec = result.output or {}

        # 保存到上下文供后续使用
        context.set_shared_state("chapter_spec", chapter_spec)

        return chapter_spec

    async def _m13_generate_chapter(
        self,
        chapter_number: int,
        chapter_spec: dict[str, Any],
        context: TaskContext,
        config: dict[str, Any],
    ) -> tuple[str, str]:
        """M13: 章节内容生成。"""
        engine_id = "engine.chapter-generation"
        engine = self.registry.get_instance(
            engine_id,
            llm_client=self.llm_client,
            prompt_builder=self.prompt_builder,
        )

        # 构建输入
        input_data = {
            "chapter_number": chapter_number,
            "chapter_spec": chapter_spec,
            "context_data": {
                "previous_summary": context.get_shared_state("previous_summary"),
                "active_characters": context.get_shared_state("active_characters", []),
                "current_location": context.get_shared_state("current_location"),
                "rag_retrieval": await self._retrieve_context_for_generation(
                    chapter_number, chapter_spec
                ),
            },
        }

        task = EngineTask(
            task_id=str(uuid4()),
            type="chapter-generation",
            input=input_data,
            context=context,
        )

        result = await engine.execute(task)

        if not result.success:
            raise EngineExecutionException(
                engine_id,
                f"M13 章节生成失败: {result.error}",
            )

        chapter_content = result.output.get("content", "") if result.output else ""
        trace_id = str(uuid4())

        return chapter_content, trace_id

    async def _m14_quality_check(
        self,
        chapter: Chapter,
        chapter_spec: dict[str, Any],
        chapter_content: str,
        config: dict[str, Any],
    ) -> dict[str, Any]:
        """M14: 质量审核。"""
        # 使用 QualityScoringService
        from src.services.quality_service import QualityScoringService

        scoring_service = QualityScoringService(self.db)

        score_result = await scoring_service.calculate_score(
            chapter_id=str(chapter.id),
            content=chapter_content,
            context={
                "chapter_number": chapter.chapter_number,
                "chapter_spec": chapter_spec,
            },
        )

        # 检查是否需要重写
        min_score = config.get("min_quality_score", 60)
        needs_rewrite = score_result.get("overall_score", 0) < min_score

        return {
            "overall_score": score_result.get("overall_score", 0),
            "dimension_scores": score_result.get("dimension_scores", {}),
            "issues": score_result.get("issues", []),
            "violated_rules": score_result.get("violated_rules", []),
            "suggestions": score_result.get("suggestions", []),
            "is_passed": not needs_rewrite,
            "needs_rewrite": needs_rewrite,
        }

    async def _m10_update_character_states(
        self,
        chapter_number: int,
        chapter_content: str,
        context: TaskContext,
    ) -> list[dict[str, Any]]:
        """M10: 人物状态更新。"""
        engine_id = "engine.character-state"
        engine = self.registry.get_instance(
            engine_id,
            llm_client=self.llm_client,
            prompt_builder=self.prompt_builder,
        )

        # 构建输入
        input_data = {
            "chapter_number": chapter_number,
            "chapter_content": chapter_content,
            "previous_states": context.get_shared_state("character_states", {}),
            "active_characters": context.get_shared_state("active_characters", []),
        }

        task = EngineTask(
            task_id=str(uuid4()),
            type="character-state-update",
            input=input_data,
            context=context,
        )

        result = await engine.execute(task)

        if result.success and result.output:
            # 更新人物状态到数据库
            updated_states = result.output.get("characters", [])
            if isinstance(updated_states, list):
                await self._save_character_states(updated_states)

                # 保存到上下文
                all_states = context.get_shared_state("character_states", {})
                for state in updated_states:
                    if isinstance(state, dict):
                        character_id = state.get("character_id")
                        if character_id:
                            all_states[character_id] = state
                context.set_shared_state("character_states", all_states)

                return updated_states

        return []

    async def _retrieve_context_for_generation(
        self,
        chapter_number: int,
        chapter_spec: dict[str, Any],
    ) -> dict[str, Any]:
        """
        使用 RAG 检索生成上下文。

        Args:
            chapter_number: 章节号
            chapter_spec: 章节规格

        Returns:
            检索结果
        """
        retrieval_results = {
            "recent_facts": [],
            "character_states": [],
            "plot_context": [],
        }

        if not RAG_AVAILABLE or not self.retrieval_coordinator:
            return retrieval_results

        try:
            options = RetrievalOptions(
                level=MemoryLevel.L2,
                top_k=10,
                chapter_range=(max(1, chapter_number - 10), chapter_number),
            )

            # 检索人物相关
            for char_name in chapter_spec.get("key_characters", []):
                result = await self.retrieval_coordinator.retrieve(
                    query=f"{char_name} 当前状态",
                    project_id=self.project_id,
                    options=options,
                )
                retrieval_results["character_states"].extend(
                    [{"name": char_name, "content": c.content} for c in result.chunks]
                )

            # 检索情节相关
            plot_query = " ".join(chapter_spec.get("skeleton", []))
            if plot_query:
                result = await self.retrieval_coordinator.retrieve(
                    query=plot_query,
                    project_id=self.project_id,
                    options=options,
                )
                retrieval_results["plot_context"] = [
                    {"content": c.content} for c in result.chunks
                ]

        except Exception as e:
            logger.warning(f"RAG 检索失败: {e}")

        return retrieval_results

    async def _save_chapter(
        self,
        chapter_number: int,
        chapter_spec: dict[str, Any],
        chapter_content: str,
    ) -> Chapter:
        """保存章节。"""
        # 检查是否已存在
        result = await self.db.execute(
            select(Chapter).where(
                Chapter.project_id == self.project_id,
                Chapter.chapter_number == chapter_number,
            )
        )
        chapter = await result.scalar_one_or_none()

        if chapter:
            # 更新现有章节
            chapter.title = chapter_spec.get("title", f"第{chapter_number}章")
            chapter.content = chapter_content
            chapter.word_count = len(chapter_content)
            chapter.skeleton = chapter_spec
            chapter.status = "completed"
        else:
            # 创建新章节
            chapter = Chapter(
                id=str(uuid4()),
                project_id=self.project_id,
                chapter_number=chapter_number,
                title=chapter_spec.get("title", f"第{chapter_number}章"),
                content=chapter_content,
                word_count=len(chapter_content),
                skeleton=chapter_spec,
                meta={"chapter_spec": chapter_spec},
                status="completed",
            )
            self.db.add(chapter)

        await self.db.commit()
        await self.db.refresh(chapter)

        return chapter

    async def _save_quality_report_and_version(
        self,
        chapter: Chapter,
        quality_report: dict[str, Any],
        trace_id_m13: str | None,
        chapter_content: str,
    ) -> QualityReport:
        """
        保存质量报告和章节版本。

        同时创建 QualityReport 和 ChapterVersion 记录。
        """
        # 1. 保存质量报告
        report = QualityReport(
            id=str(uuid4()),
            project_id=self.project_id,
            chapter_id=str(chapter.id),
            chapter_number=chapter.chapter_number,
            overall_score=quality_report["overall_score"],
            dimension_scores=quality_report.get("dimension_scores", {}),
            issues=quality_report.get("issues", []),
            violated_rules=quality_report.get("violated_rules", []),
            suggestions=quality_report.get("suggestions", []),
            is_passed=int(quality_report["is_passed"]),
            needs_rewrite=int(quality_report.get("needs_rewrite", False)),
        )
        self.db.add(report)
        await self.db.flush()

        # 2. 获取当前最大版本号
        from sqlalchemy import select, func
        version_result = await self.db.execute(
            select(func.max(ChapterVersion.version_number)).where(
                ChapterVersion.chapter_id == str(chapter.id)
            )
        )
        max_version = (await version_result.scalar_one()) or 0
        new_version = max_version + 1

        # 3. 创建章节版本
        chapter_version = ChapterVersion(
            id=str(uuid4()),
            project_id=self.project_id,
            chapter_id=str(chapter.id),
            version_number=new_version,
            content=chapter_content,
            word_count=len(chapter_content),
            generation_method="ai_generated",
            trace_id=trace_id_m13,
            quality_report_id=str(report.id),
            is_current=1,  # 设为当前版本
        )
        self.db.add(chapter_version)

        # 4. 将其他版本设为非当前
        await self.db.execute(
            select(ChapterVersion).where(
                ChapterVersion.chapter_id == str(chapter.id),
                ChapterVersion.id != str(chapter_version.id),
            )
        )
        other_versions = await self.db.execute(
            select(ChapterVersion).where(
                ChapterVersion.chapter_id == str(chapter.id),
                ChapterVersion.id != str(chapter_version.id),
            )
        )
        scalars_result = await other_versions.scalars()
        versions = await scalars_result.all()
        for v in versions:
            v.is_current = 0

        await self.db.commit()
        await self.db.refresh(report)

        return report

    async def _save_character_states(
        self,
        updated_states: list[dict[str, Any]],
    ) -> None:
        """保存人物状态。"""
        for state in updated_states:
            character_id = state.get("character_id")
            if not character_id:
                continue

            # 查找或创建人物状态记录
            result = await self.db.execute(
                select(CharacterState).where(
                    CharacterState.project_id == self.project_id,
                    CharacterState.character_id == character_id,
                    CharacterState.last_appeared_chapter == state.get("last_appeared_chapter"),
                )
            )
            existing_state = await result.scalar_one_or_none()

            if existing_state:
                # 更新
                for key, value in state.items():
                    if hasattr(existing_state, key):
                        setattr(existing_state, key, value)
            else:
                # 创建新状态
                new_state = CharacterState(
                    id=str(uuid4()),
                    project_id=self.project_id,
                    character_id=character_id,
                    name=state.get("name", ""),
                    realm=state.get("realm"),
                    sub_realm=state.get("sub_realm"),
                    location=state.get("location"),
                    health_status=state.get("health_status"),
                    techniques=state.get("techniques"),
                    inventory=state.get("inventory"),
                    last_appeared_chapter=state.get("last_appeared_chapter"),
                )
                self.db.add(new_state)

        await self.db.commit()

    async def _index_chapter_content(
        self,
        chapter: Chapter,
        chapter_content: str,
    ) -> None:
        """将章节内容索引到 RAG 系统。"""
        if not RAG_AVAILABLE or not self.retrieval_coordinator:
            return

        try:
            from src.rag import ChapterChunker

            chunker = ChapterChunker()
            chunks = chunker.chunk_chapter(
                content=chapter_content,
                project_id=self.project_id,
                chapter_number=chapter.chapter_number,
            )

            for chunk in chunks:
                await self.retrieval_coordinator.index_chunk(chunk, self.project_id)
        except Exception as e:
            logger.warning(f"RAG 索引失败: {e}")

    async def _index_facts_and_foreshadowings(self, chapter_number: int) -> None:
        """将事实与伏笔索引到 RAG 系统。"""
        if not RAG_AVAILABLE or not self.retrieval_coordinator:
            return

        try:
            from src.rag import IndexManager

            index_manager = IndexManager(db=self.db)
            await index_manager.index_facts(self.project_id, chapter_number)
            await index_manager.index_foreshadowings(self.project_id, chapter_number)
        except Exception as e:
            logger.warning(f"RAG 事实/伏笔索引失败: {e}")

    async def _update_project_stats(self) -> None:
        """更新项目统计信息。"""
        # 更新已完成章节数和字数
        from sqlalchemy import func, select

        chapter_count_result = await self.db.execute(
            select(func.count(Chapter.id)).where(
                Chapter.project_id == self.project_id,
                Chapter.deleted_at.is_(None),
            )
        )
        chapter_count = (await chapter_count_result.scalar_one()) or 0

        word_count_result = await self.db.execute(
            select(func.sum(Chapter.word_count)).where(
                Chapter.project_id == self.project_id,
                Chapter.deleted_at.is_(None),
            )
        )
        total_words = (await word_count_result.scalar_one()) or 0

        # 更新项目
        result = await self.db.execute(
            select(Project).where(Project.id == self.project_id)
        )
        project = await result.scalar_one_or_none()
        if project:
            project.actual_chapters = chapter_count
            project.actual_words = total_words
            project.completion_percentage = (
                chapter_count / project.target_chapters * 100
                if project.target_chapters > 0
                else 0
            )
            await self.db.commit()

    async def _get_project(self) -> Project | None:
        """获取项目。"""
        result = await self.db.execute(
            select(Project).where(Project.id == self.project_id)
        )
        return await result.scalar_one_or_none()

    async def _build_context(
        self,
        chapter_number: int,
        project: Project,
        user_context: dict[str, Any],
    ) -> TaskContext:
        """构建任务上下文。"""
        context = TaskContext(project_id=self.project_id)

        # 从数据库加载所有之前成功执行的引擎输出
        await self._load_engine_outputs(context)

        # 设置共享状态
        context.set_shared_state("project", project)
        context.set_shared_state("target_words", project.target_words_per_chapter)

        # 获取前置章节摘要
        if chapter_number > 1:
            previous_summary = await self._get_previous_summary(chapter_number - 1)
            context.set_shared_state("previous_summary", previous_summary)

        # 添加用户提供的上下文
        for key, value in user_context.items():
            context.set_shared_state(key, value)

        return context

    async def _get_previous_summary(self, chapter_number: int) -> str:
        """获取前置章节摘要。"""
        result = await self.db.execute(
            select(Chapter)
            .where(
                Chapter.project_id == self.project_id,
                Chapter.chapter_number == chapter_number,
            )
        )
        chapter = await result.scalar_one_or_none()

        if chapter and chapter.content:
            # 简单的摘要：取前500字
            return chapter.content[:500] + "..."
        return ""

    async def _load_engine_outputs(self, context: TaskContext) -> None:
        """从数据库加载所有之前成功执行的引擎输出到上下文中。"""
        from src.models.engine_trace import EngineTrace
        from sqlalchemy import select

        result = await self.db.execute(
            select(EngineTrace)
            .where(
                EngineTrace.project_id == self.project_id,
                EngineTrace.status == "success",
            )
            .order_by(EngineTrace.created_at)
        )
        scalars_result = await result.scalars()

        traces = await scalars_result.all()

        for trace in traces:
            if trace.output_data:
                context.set_previous_result(trace.engine_id, trace.output_data)
                logger.debug(f"加载引擎输出: {trace.engine_id}")


async def generate_chapter_pipeline(
    db: AsyncSession,
    project_id: str,
    chapter_number: int,
    context: dict[str, Any] | None = None,
    config: dict[str, Any] | None = None,
    include_quality: bool = True,
) -> dict[str, Any]:
    """
    章节生成流水线入口函数。

    Args:
        db: 数据库会话
        project_id: 项目 ID
        chapter_number: 章节号
        context: 上下文信息
        config: 配置参数

    Returns:
        生成结果
    """
    pipeline = GenerationPipeline(db, project_id)
    return await pipeline.generate_chapter(chapter_number, context, config, include_quality=include_quality)


async def batch_generate_chapters(
    db: AsyncSession,
    project_id: str,
    start_chapter: int,
    end_chapter: int,
    context: dict[str, Any] | None = None,
    config: dict[str, Any] | None = None,
    include_quality: bool = True,
) -> list[dict[str, Any]]:
    """
    批量生成章节。

    Args:
        db: 数据库会话
        project_id: 项目 ID
        start_chapter: 起始章节号
        end_chapter: 结束章节号
        context: 上下文信息
        config: 配置参数
        include_quality: 是否包含质量审核

    Returns:
        生成结果列表
    """
    pipeline = GenerationPipeline(db, project_id)
    results = []
    total_chapters = end_chapter - start_chapter + 1

    # 创建批量任务记录
    task_id = f"batch_{project_id}_{start_chapter}_{end_chapter}"
    batch_task = BatchGenerationTask(
        id=str(uuid4()),
        project_id=project_id,
        task_id=task_id,
        task_name=f"批量生成 第{start_chapter}-{end_chapter}章",
        start_chapter=start_chapter,
        end_chapter=end_chapter,
        total_chapters=total_chapters,
        status="running",
        progress=0,
        completed_chapters=0,
        failed_chapters=0,
        config=config,
        context=context,
        include_quality=include_quality,
        started_at=datetime.now(),
    )
    db.add(batch_task)
    await db.commit()

    try:
        # 生成各章节
        for i, chapter_number in enumerate(range(start_chapter, end_chapter + 1)):
            try:
                result = await pipeline.generate_chapter(
                    chapter_number, context, config, include_quality=include_quality
                )
                results.append(result)
                batch_task.completed_chapters += 1

                # 更新进度
                batch_task.progress = int((i + 1) / total_chapters * 100)
                await db.commit()

                logger.info(
                    f"批量任务 {task_id}: 进度 {batch_task.progress}% "
                    f"({batch_task.completed_chapters}/{total_chapters})"
                )

            except Exception as e:
                logger.error(f"生成第 {chapter_number} 章节失败: {e}")
                batch_task.failed_chapters += 1
                results.append({
                    "chapter_number": chapter_number,
                    "error": str(e),
                    "is_passed": False,
                })
                await db.commit()

        # 更新任务统计信息
        batch_task.status = "completed" if batch_task.failed_chapters == 0 else "partial"
        batch_task.completed_at = datetime.now()
        batch_task.total_words = sum(
            r.get("word_count", 0) for r in results if "word_count" in r
        )
        batch_task.results = results

        # 计算平均质量分数
        quality_scores = [
            r.get("quality_score", 0)
            for r in results
            if "quality_score" in r and r.get("quality_score") is not None
        ]
        if quality_scores:
            batch_task.average_quality_score = sum(quality_scores) / len(quality_scores)

        # 生成任务摘要
        batch_task.summary = (
            f"批量生成完成: {batch_task.completed_chapters}/{total_chapters} 章成功"
            f", {batch_task.failed_chapters} 章失败"
            f", 总字数 {batch_task.total_words}"
            f", 耗时 {batch_task.duration_seconds} 秒"
        )

        await db.commit()
        logger.info(f"批量任务 {task_id} 完成: {batch_task.summary}")

    except Exception as e:
        # 任务异常终止
        batch_task.status = "failed"
        batch_task.completed_at = datetime.now()
        batch_task.error_message = str(e)
        batch_task.results = results
        await db.commit()
        logger.error(f"批量任务 {task_id} 失败: {e}")
        raise

    return results
