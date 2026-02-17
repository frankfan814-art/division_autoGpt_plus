"""并行生成流水线服务 - 支持深度为 3 的并行章节生成。

核心设计：
1. 流水线深度为 3，可同时处理 3 个连续章节
2. 每个章节经过 M12→M13→M14→M10 完整流程
3. 流水线各阶段并行执行，最大化资源利用率
4. 支持依赖管理和错误隔离

流水线示例：
    时间轴 →  [章1:M12] [章1:M13] [章1:M14]
                ↓          ↓          ↓
              [章2:M12] [章2:M13] [章2:M14]
                ↓          ↓          ↓
              [章3:M12] [章3:M13] [章3:M14]
"""

import asyncio
import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable
from uuid import uuid4
from enum import Enum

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


class PipelineStage(str, Enum):
    """流水线阶段。"""

    M12_SPEC = "m12_spec"
    M13_GENERATE = "m13_generate"
    M14_QUALITY = "m14_quality"
    M10_STATE = "m10_state"
    COMPLETE = "complete"


@dataclass
class ChapterTask:
    """章节生成任务。"""

    chapter_number: int
    project_id: str
    context: dict[str, Any]
    config: dict[str, Any]
    include_quality: bool = True
    status: PipelineStage = PipelineStage.M12_SPEC
    spec: dict[str, Any] = field(default_factory=dict)
    content: str = ""
    quality_report: dict[str, Any] = field(default_factory=dict)
    rewrite_count: int = 0
    error: str | None = None
    chapter_id: str | None = None
    trace_id: str = field(default_factory=lambda: str(uuid4()))
    started_at: datetime = field(default_factory=datetime.now)
    completed_at: datetime | None = None

    def to_dict(self) -> dict[str, Any]:
        """转换为字典。"""
        return {
            "chapter_number": self.chapter_number,
            "status": self.status,
            "rewrite_count": self.rewrite_count,
            "error": self.error,
            "word_count": len(self.content),
        }


@dataclass
class PipelineStats:
    """流水线统计。"""

    total_chapters: int = 0
    completed_chapters: int = 0
    failed_chapters: int = 0
    total_words: int = 0
    total_tokens: int = 0
    total_duration_seconds: float = 0.0
    average_quality_score: float = 0.0
    total_rewrites: int = 0
    started_at: datetime = field(default_factory=datetime.now)
    completed_at: datetime | None = None

    def calculate_average_quality(self) -> float:
        """计算平均质量分。"""
        if self.completed_chapters == 0:
            return 0.0
        return self.average_quality_score / self.completed_chapters


class ParallelPipelineError(Exception):
    """并行流水线错误。"""

    def __init__(self, message: str, chapter_number: int | None = None, stage: PipelineStage | None = None):
        super().__init__(message)
        self.chapter_number = chapter_number
        self.stage = stage


class ParallelGenerationPipeline:
    """
    并行生成流水线。

    核心特性：
    1. 深度为 3 的流水线并行
    2. 依赖管理：章节 N 依赖章节 N-1 完成 M12
    3. 错误隔离：单章节失败不影响其他章节
    4. 资源控制：限制并发 LLM 调用数
    """

    def __init__(
        self,
        db: AsyncSession,
        project_id: str,
        pipeline_depth: int = 3,
        max_concurrent_llm: int = 5,
    ):
        """
        初始化并行流水线。

        Args:
            db: 数据库会话
            project_id: 项目 ID
            pipeline_depth: 流水线深度（同时处理的章节数）
            max_concurrent_llm: 最大并发 LLM 调用数
        """
        self.db = db
        self.project_id = project_id
        self.pipeline_depth = pipeline_depth
        self.max_concurrent_llm = max_concurrent_llm

        # 核心组件
        self.registry = get_registry()
        self.llm_client = get_llm_client()
        self.prompt_builder = get_prompt_builder()
        self.retrieval_coordinator = get_retrieval_coordinator() if RAG_AVAILABLE else None

        # 并发控制
        self.semaphore = asyncio.Semaphore(max_concurrent_llm)

        # 任务队列和状态
        self.tasks: dict[int, ChapterTask] = {}
        self.stats = PipelineStats()

        # 进度回调
        self.progress_callback: Callable[[int, ChapterTask], None] | None = None

    def set_progress_callback(self, callback: Callable[[int, ChapterTask], None]) -> None:
        """设置进度回调函数。"""
        self.progress_callback = callback

    async def generate_batch(
        self,
        start_chapter: int,
        end_chapter: int,
        context: dict[str, Any] | None = None,
        config: dict[str, Any] | None = None,
        include_quality: bool = True,
    ) -> list[dict[str, Any]]:
        """
        批量生成章节（并行流水线）。

        Args:
            start_chapter: 起始章节
            end_chapter: 结束章节
            context: 上下文信息
            config: 配置参数
            include_quality: 是否包含质量审核

        Returns:
            生成结果列表
        """
        context = context or {}
        config = config or {}
        self.stats.total_chapters = end_chapter - start_chapter + 1
        self.stats.started_at = datetime.now()

        logger.info(
            f"并行流水线启动: chapters={start_chapter}-{end_chapter}, "
            f"depth={self.pipeline_depth}, max_concurrent={self.max_concurrent_llm}"
        )

        # 创建批量任务记录
        batch_task = await self._create_batch_task(
            start_chapter, end_chapter, context, config, include_quality
        )

        try:
            # 初始化任务队列
            for chapter_number in range(start_chapter, end_chapter + 1):
                self.tasks[chapter_number] = ChapterTask(
                    chapter_number=chapter_number,
                    project_id=self.project_id,
                    context=context.copy(),
                    config=config.copy(),
                    include_quality=include_quality,
                )

            # 执行并行流水线
            results = await self._execute_pipeline(start_chapter, end_chapter)

            # 更新批量任务状态
            await self._finalize_batch_task(batch_task, results)

            return results

        except Exception as e:
            logger.error(f"并行流水线执行失败: {e}")
            batch_task.status = "failed"
            batch_task.error_message = str(e)
            batch_task.completed_at = datetime.now()
            await self.db.commit()
            raise

    async def _execute_pipeline(
        self,
        start_chapter: int,
        end_chapter: int,
    ) -> list[dict[str, Any]]:
        """
        执行并行流水线。

        策略：使用滑动窗口，确保每个章节按顺序完成各个阶段，
        但不同章节可以在不同阶段并行执行。
        """
        results = []
        active_tasks: list[asyncio.Task] = []

        # 创建所有章节的主任务
        for chapter_number in range(start_chapter, end_chapter + 1):
            task = asyncio.create_task(
                self._process_chapter(chapter_number, start_chapter, end_chapter)
            )
            active_tasks.append(task)

        # 等待所有任务完成
        completed = await asyncio.gather(*active_tasks, return_exceptions=True)

        # 收集结果
        for i, result in enumerate(completed):
            chapter_number = start_chapter + i
            if isinstance(result, Exception):
                logger.error(f"章节 {chapter_number} 生成失败: {result}")
                results.append({
                    "chapter_number": chapter_number,
                    "error": str(result),
                    "is_passed": False,
                })
                self.stats.failed_chapters += 1
            elif isinstance(result, dict):
                results.append(result)
                if result.get("is_passed", False):
                    self.stats.completed_chapters += 1
                    self.stats.total_words += result.get("word_count", 0)
                    self.stats.total_rewrites += result.get("rewrite_count", 0)
                else:
                    self.stats.failed_chapters += 1

        self.stats.completed_at = datetime.now()
        self.stats.total_duration_seconds = (
            self.stats.completed_at - self.stats.started_at
        ).total_seconds()

        # 计算平均质量分
        quality_scores = [
            r.get("quality_score", 0)
            for r in results
            if r.get("quality_score") is not None
        ]
        if quality_scores:
            self.stats.average_quality_score = sum(quality_scores) / len(quality_scores)

        logger.info(
            f"并行流水线完成: completed={self.stats.completed_chapters}, "
            f"failed={self.stats.failed_chapters}, "
            f"duration={self.stats.total_duration_seconds:.2f}s"
        )

        return results

    async def _process_chapter(
        self,
        chapter_number: int,
        start_chapter: int,
        end_chapter: int,
    ) -> dict[str, Any]:
        """
        处理单个章节的完整流程。

        依赖管理：
        - M12 等待前一章 M12 完成
        - M13 等待本章 M12 完成
        - M14 等待本章 M13 完成
        - M10 等待本章 M14 完成
        """
        task = self.tasks[chapter_number]

        try:
            # 等待前一章的 M12 完成（依赖管理）
            if chapter_number > start_chapter:
                prev_task = self.tasks[chapter_number - 1]
                await self._wait_for_stage(prev_task, PipelineStage.M12_SPEC)
                # 更新上下文，加入前一章的摘要
                task.context["previous_summary"] = prev_task.content[:500] if prev_task.content else ""

            # 获取项目信息
            project = await self._get_project()
            if not project:
                raise EngineExecutionException(
                    "chapter-generation",
                    f"项目不存在: {self.project_id}",
                )

            # 构建任务上下文
            task_context = await self._build_context(chapter_number, project, task.context)

            # 执行完整流程
            max_rewrites = task.config.get("max_rewrites", 3)
            min_quality_score = task.config.get("min_quality_score", 60)

            # M12: 章节规格
            await self._run_with_semaphore(
                self._m12_chapter_spec, task, task_context
            )

            # 重写循环：M13→M14→M10
            rewrite_count = 0
            while rewrite_count <= max_rewrites:
                task.rewrite_count = rewrite_count

                # M13: 内容生成
                content, trace_id = await self._run_with_semaphore(
                    self._m13_generate_chapter, task, task_context
                )
                task.content = content
                task.trace_id = trace_id

                # 保存章节
                chapter = await self._save_chapter(
                    chapter_number, task.spec, task.content
                )
                task.chapter_id = str(chapter.id)

                if not task.include_quality:
                    break

                # M14: 质量审核
                task.quality_report = await self._run_with_semaphore(
                    self._m14_quality_check, task, chapter
                )

                # 保存质量报告
                await self._save_quality_report_and_version(
                    chapter, task.quality_report, task.trace_id, task.content
                )

                # 检查是否通过
                passed = (
                    task.quality_report.get("is_passed", False) and
                    task.quality_report.get("overall_score", 0) >= min_quality_score
                )

                if passed:
                    # M10: 状态更新
                    await self._run_with_semaphore(
                        self._m10_update_character_states, task, task_context
                    )
                    break
                else:
                    if rewrite_count >= max_rewrites:
                        # 标记需要人工复核
                        chapter.needs_manual_review = True
                        chapter.quality_passed = False
                        await self.db.commit()
                        break
                    rewrite_count += 1
                    # 更新规格，添加质量反馈
                    task.spec["quality_feedback"] = {
                        "previous_score": task.quality_report.get("overall_score", 0),
                        "issues": task.quality_report.get("issues", []),
                    }

            # 更新任务状态
            task.status = PipelineStage.COMPLETE
            task.completed_at = datetime.now()

            # RAG 索引
            await self._index_chapter_content(chapter, task.content)
            await self._index_facts_and_foreshadowings(chapter_number)

            # 进度回调
            if self.progress_callback:
                self.progress_callback(chapter_number, task)

            # 更新批量任务进度
            await self._update_batch_progress(chapter_number)

            return {
                "chapter_number": chapter_number,
                "chapter_id": task.chapter_id,
                "title": task.spec.get("title", f"第{chapter_number}章"),
                "word_count": len(task.content),
                "quality_score": task.quality_report.get("overall_score", 0),
                "is_passed": task.quality_report.get("is_passed", False),
                "rewrite_count": task.rewrite_count,
                "needs_manual_review": bool(chapter.needs_manual_review),
            }

        except Exception as e:
            task.error = str(e)
            task.status = PipelineStage.COMPLETE  # 标记完成（即使失败）
            logger.error(f"章节 {chapter_number} 处理失败: {e}", exc_info=True)
            raise ParallelPipelineError(
                str(e),
                chapter_number=chapter_number,
                stage=task.status,
            ) from e

    async def _wait_for_stage(
        self,
        task: ChapterTask,
        stage: PipelineStage,
        timeout: float = 300.0,
    ) -> None:
        """等待任务到达指定阶段。"""
        start_time = asyncio.get_event_loop().time()
        while task.status != stage:
            if asyncio.get_event_loop().time() - start_time > timeout:
                raise TimeoutError(f"等待章节 {task.chapter_number} 到达阶段 {stage} 超时")
            await asyncio.sleep(0.1)

    async def _run_with_semaphore(
        self,
        func: Callable,
        task: ChapterTask,
        *args: Any,
    ) -> Any:
        """在信号量控制下执行函数。"""
        async with self.semaphore:
            return await func(task, *args)

    async def _m12_chapter_spec(
        self,
        task: ChapterTask,
        context: TaskContext,
    ) -> dict[str, Any]:
        """M12: 章节规格规划。"""
        task.status = PipelineStage.M12_SPEC
        logger.info(f"[M12] 生成第 {task.chapter_number} 章节规格")

        engine_id = "engine.chapter-spec"
        engine = self.registry.get_instance(
            engine_id,
            llm_client=self.llm_client,
            prompt_builder=self.prompt_builder,
        )

        input_data = {
            "chapter_number": task.chapter_number,
            "volume_outline": context.get_shared_state("current_volume_outline"),
            "previous_summary": task.context.get("previous_summary"),
            "plot_requirements": context.get_shared_state("plot_requirements"),
            "word_target": context.get_shared_state("target_words", 3000),
            "key_characters": context.get_shared_state("active_characters", []),
            "key_locations": context.get_shared_state("active_locations", []),
        }

        engine_task = EngineTask(
            task_id=str(uuid4()),
            type="chapter-spec",
            input=input_data,
            context=context,
        )

        result = await engine.execute(engine_task)

        if not result.success:
            raise EngineExecutionException(
                engine_id,
                f"M12 章节规格生成失败: {result.error}",
            )

        task.spec = result.output or {}
        context.set_shared_state("chapter_spec", task.spec)
        return task.spec

    async def _m13_generate_chapter(
        self,
        task: ChapterTask,
        context: TaskContext,
    ) -> tuple[str, str]:
        """M13: 章节内容生成。"""
        task.status = PipelineStage.M13_GENERATE
        logger.info(f"[M13] 生成第 {task.chapter_number} 章节内容")

        engine_id = "engine.chapter-generation"
        engine = self.registry.get_instance(
            engine_id,
            llm_client=self.llm_client,
            prompt_builder=self.prompt_builder,
        )

        # 获取 RAG 上下文
        rag_context = await self._retrieve_context_for_generation(
            task.chapter_number, task.spec
        )

        input_data = {
            "chapter_number": task.chapter_number,
            "chapter_spec": task.spec,
            "context_data": {
                "previous_summary": task.context.get("previous_summary"),
                "active_characters": context.get_shared_state("active_characters", []),
                "current_location": context.get_shared_state("current_location"),
                "rag_retrieval": rag_context,
            },
        }

        engine_task = EngineTask(
            task_id=str(uuid4()),
            type="chapter-generation",
            input=input_data,
            context=context,
        )

        result = await engine.execute(engine_task)

        if not result.success:
            raise EngineExecutionException(
                engine_id,
                f"M13 章节生成失败: {result.error}",
            )

        content = result.output.get("content", "") if result.output else ""
        trace_id = str(uuid4())
        return content, trace_id

    async def _m14_quality_check(
        self,
        task: ChapterTask,
        chapter: Chapter,
    ) -> dict[str, Any]:
        """M14: 质量审核。"""
        task.status = PipelineStage.M14_QUALITY
        logger.info(f"[M14] 审核第 {task.chapter_number} 章节质量")

        from src.services.quality_service import QualityScoringService

        scoring_service = QualityScoringService(self.db)

        score_result = await scoring_service.calculate_score(
            chapter_id=str(chapter.id),
            content=task.content,
            context={
                "chapter_number": task.chapter_number,
                "chapter_spec": task.spec,
            },
        )

        min_score = task.config.get("min_quality_score", 60)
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
        task: ChapterTask,
        context: TaskContext,
    ) -> list[dict[str, Any]]:
        """M10: 人物状态更新。"""
        task.status = PipelineStage.M10_STATE
        logger.info(f"[M10] 更新第 {task.chapter_number} 章节人物状态")

        engine_id = "engine.character-state"
        engine = self.registry.get_instance(
            engine_id,
            llm_client=self.llm_client,
            prompt_builder=self.prompt_builder,
        )

        input_data = {
            "chapter_number": task.chapter_number,
            "chapter_content": task.content,
            "previous_states": context.get_shared_state("character_states", {}),
            "active_characters": context.get_shared_state("active_characters", []),
        }

        engine_task = EngineTask(
            task_id=str(uuid4()),
            type="character-state-update",
            input=input_data,
            context=context,
        )

        result = await engine.execute(engine_task)

        if result.success and result.output:
            updated_states = result.output.get("characters", [])
            if isinstance(updated_states, list):
                await self._save_character_states(updated_states)

                # 更新上下文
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
        """使用 RAG 检索生成上下文。"""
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
        from sqlalchemy import select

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
        trace_id: str | None,
        chapter_content: str,
    ) -> QualityReport:
        """保存质量报告和章节版本。"""
        from sqlalchemy import select, func

        # 保存质量报告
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

        # 获取当前最大版本号
        version_result = await self.db.execute(
            select(func.max(ChapterVersion.version_number)).where(
                ChapterVersion.chapter_id == str(chapter.id)
            )
        )
        max_version = (await version_result.scalar_one()) or 0
        new_version = max_version + 1

        # 创建章节版本
        chapter_version = ChapterVersion(
            id=str(uuid4()),
            project_id=self.project_id,
            chapter_id=str(chapter.id),
            version_number=new_version,
            content=chapter_content,
            word_count=len(chapter_content),
            generation_method="ai_generated",
            trace_id=trace_id,
            quality_report_id=str(report.id),
            is_current=1,
        )
        self.db.add(chapter_version)

        # 将其他版本设为非当前
        other_versions = await self.db.execute(
            select(ChapterVersion).where(
                ChapterVersion.chapter_id == str(chapter.id),
                ChapterVersion.id != str(chapter_version.id),
            )
        )
        for v in other_versions.scalars():
            v.is_current = 0

        await self.db.commit()
        await self.db.refresh(report)
        return report

    async def _save_character_states(
        self,
        updated_states: list[dict[str, Any]],
    ) -> None:
        """保存人物状态。"""
        from sqlalchemy import select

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

    async def _get_project(self) -> Project | None:
        """获取项目。"""
        from sqlalchemy import select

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

        # 添加用户提供的上下文
        for key, value in user_context.items():
            context.set_shared_state(key, value)

        return context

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

    async def _create_batch_task(
        self,
        start_chapter: int,
        end_chapter: int,
        context: dict[str, Any],
        config: dict[str, Any],
        include_quality: bool,
    ) -> BatchGenerationTask:
        """创建批量任务记录。"""
        from sqlalchemy import select

        # 检查是否已有进行中的任务
        task_id = f"batch_{self.project_id}_{start_chapter}_{end_chapter}"
        existing_result = await self.db.execute(
            select(BatchGenerationTask).where(
                BatchGenerationTask.task_id == task_id,
                BatchGenerationTask.status == "running",
            )
        )
        existing = await existing_result.scalar_one_or_none()

        if existing:
            logger.warning(f"批量任务 {task_id} 已在运行中")
            return existing

        # 创建新任务
        total_chapters = end_chapter - start_chapter + 1
        batch_task = BatchGenerationTask(
            id=str(uuid4()),
            project_id=self.project_id,
            task_id=task_id,
            task_name=f"并行批量生成 第{start_chapter}-{end_chapter}章",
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
        self.db.add(batch_task)
        await self.db.commit()
        await self.db.refresh(batch_task)

        return batch_task

    async def _update_batch_progress(self, chapter_number: int) -> None:
        """更新批量任务进度。"""
        from sqlalchemy import select

        # 查找进行中的批量任务
        result = await self.db.execute(
            select(BatchGenerationTask).where(
                BatchGenerationTask.project_id == self.project_id,
                BatchGenerationTask.status == "running",
            )
        )
        batch_task = await result.scalar_one_or_none()

        if batch_task:
            completed = batch_task.completed_chapters + 1
            batch_task.completed_chapters = completed
            batch_task.progress = int(completed / batch_task.total_chapters * 100)
            await self.db.commit()

    async def _finalize_batch_task(
        self,
        batch_task: BatchGenerationTask,
        results: list[dict[str, Any]],
    ) -> None:
        """完成批量任务。"""
        batch_task.status = "completed" if self.stats.failed_chapters == 0 else "partial"
        batch_task.completed_at = datetime.now()
        batch_task.total_words = self.stats.total_words
        batch_task.results = results
        batch_task.average_quality_score = self.stats.average_quality_score
        batch_task.summary = (
            f"并行批量生成完成: {self.stats.completed_chapters}/{batch_task.total_chapters} 章成功"
            f", {self.stats.failed_chapters} 章失败"
            f", 总字数 {batch_task.total_words}"
            f", 耗时 {self.stats.total_duration_seconds:.1f} 秒"
        )
        await self.db.commit()

        logger.info(f"批量任务 {batch_task.task_id} 完成: {batch_task.summary}")


# 公共接口函数


async def parallel_generate_chapters(
    db: AsyncSession,
    project_id: str,
    start_chapter: int,
    end_chapter: int,
    context: dict[str, Any] | None = None,
    config: dict[str, Any] | None = None,
    include_quality: bool = True,
    pipeline_depth: int = 3,
    max_concurrent_llm: int = 5,
    progress_callback: Callable[[int, ChapterTask], None] | None = None,
) -> list[dict[str, Any]]:
    """
    并行批量生成章节（公共接口）。

    Args:
        db: 数据库会话
        project_id: 项目 ID
        start_chapter: 起始章节
        end_chapter: 结束章节
        context: 上下文信息
        config: 配置参数
        include_quality: 是否包含质量审核
        pipeline_depth: 流水线深度
        max_concurrent_llm: 最大并发 LLM 调用数
        progress_callback: 进度回调函数

    Returns:
        生成结果列表
    """
    pipeline = ParallelGenerationPipeline(
        db=db,
        project_id=project_id,
        pipeline_depth=pipeline_depth,
        max_concurrent_llm=max_concurrent_llm,
    )

    if progress_callback:
        pipeline.set_progress_callback(progress_callback)

    return await pipeline.generate_batch(
        start_chapter=start_chapter,
        end_chapter=end_chapter,
        context=context,
        config=config,
        include_quality=include_quality,
    )
