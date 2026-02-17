"""M13-M14 生成层引擎。

M13 章节生成采用两阶段生成 + 后处理管线：
- Stage1: 生成章节骨架（大纲、场景分解、字数规划）
- Stage2: 基于骨架生成完整章节正文
- PostProcessor: 后处理（格式化、字数统计、引用提取）
"""

import logging
from dataclasses import dataclass
from typing import Any

from src.config import settings
from src.engines import JSONOutputEngine, EngineTask, register_engine
from src.engines.task import EngineCategory
from src.validators import DualTrackValidator, HardValidator, ConsistencyChecker
from src.engines.generation.m13_postprocessor import (
    ChapterPostProcessor,
    Stage1PostProcessor,
)

logger = logging.getLogger(__name__)


@dataclass
class ChapterContent:
    """章节内容包装类，用于传递给校验器。"""

    content: str
    chapter_number: int
    project_id: str

    def __len__(self) -> int:
        """返回内容长度（字数）。"""
        return len(self.content)


@register_engine
class M13ChapterGenerationEngine(JSONOutputEngine):
    """
    M13 章节内容生成引擎（两阶段生成）。

    功能：
    - Stage1: 生成章节骨架（大纲、场景分解、字数规划）
    - Stage2: 基于骨架生成完整章节正文
    - PostProcessor: 后处理（格式化、字数统计、引用提取）

    输入：
    - M12 章节规格
    - M10 角色状态
    - M11 伏笔系统
    - 上下文信息

    输出：
    - 章节内容（JSON 格式），包含 content、word_count、segments、citations 等
    """

    engine_id = "engine.chapter-generation"
    engine_name = "M13 章节生成引擎"
    engine_version = "2.0.0"  # 升级到两阶段生成
    engine_description = "两阶段生成章节：骨架+正文"
    category = EngineCategory.GENERATION
    dependencies = ["engine.character-state", "engine.foreshadowing", "engine.chapter-spec"]

    default_model = "qwen-plus"
    default_temperature = 0.8
    default_max_tokens = 8192

    # 两阶段生成配置
    stage1_template = "generation/m13_stage1_outline.jinja2"
    stage2_template = "generation/m13_stage2_content.jinja2"

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        """初始化两阶段生成引擎。"""
        super().__init__(*args, **kwargs)
        self.postprocessor = ChapterPostProcessor()
        self.stage1_postprocessor = Stage1PostProcessor()

    async def execute(self, task: EngineTask) -> Any:
        """
        执行两阶段生成。

        流程：
        1. Stage1: 生成章节骨架
        2. 验证骨架完整性
        3. Stage2: 基于骨架生成正文
        4. PostProcessor: 后处理
        """
        logger.info(f"M13 开始两阶段生成: chapter={task.input.get('chapter_number')}")

        # Stage1: 生成骨架
        stage1_result = await self._execute_stage1(task)
        stage1_output = stage1_result.get('data', {})

        # 验证骨架
        stage1_validated = await self.stage1_postprocessor.process_outline(
            stage1_output,
            task.input.get('chapter_number', 1),
        )

        if not stage1_validated['is_valid']:
            logger.warning(f"Stage1 骨架验证失败: {stage1_validated['issues']}")
            # 继续执行，但记录警告

        # Stage2: 生成正文
        stage2_result = await self._execute_stage2(task, stage1_output)
        stage2_output = stage2_result.get('data', {})

        # PostProcessor: 后处理
        content = stage2_output.get('content', '')
        post_result = await self.postprocessor.process(
            content,
            task.input.get('chapter_number', 1),
            stage1_output,
        )

        # 合并结果
        final_output = {
            'data': {
                'chapterNumber': task.input.get('chapter_number', 1),
                'title': stage1_output.get('title') or stage2_output.get('title'),
                'content': post_result.content,
                'wordCount': post_result.word_count,
                'segments': post_result.segments,
                'charactersAppeared': post_result.characters_appeared,
                'locationsVisited': post_result.locations_visited,
                'foreshadowingPlanted': stage2_output.get('foreshadowing_planted', []),
                'foreshadowingRevealed': stage2_output.get('foreshadowing_revealed', []),
                'citations': post_result.citations,
                'metadata': post_result.metadata,
                'outline': stage1_output,
                'postProcessIssues': post_result.issues,
            },
            'stage1_result': stage1_result,
            'stage2_result': stage2_result,
        }

        logger.info(
            f"M13 两阶段生成完成: chapter={task.input.get('chapter_number')}, "
            f"words={post_result.word_count}, issues={len(post_result.issues)}"
        )

        # 返回 EngineResult 对象，而不是字典
        from src.engines.task import EngineResult, ExecutionMetrics

        return EngineResult.success_result(
            task_id=task.task_id,
            engine_id=self.engine_id,
            output=final_output,
            metrics=ExecutionMetrics(),  # 简化版本，实际应该跟踪 metrics
        )

    async def _execute_stage1(self, task: EngineTask) -> dict[str, Any]:
        """执行 Stage1：生成章节骨架。"""
        logger.info("M13 Stage1: 开始生成骨架")

        # 构建变量
        variables = await self._get_stage1_variables(task)

        # 渲染 Prompt (使用 build_simple)
        prompt_result = self.prompt_builder.build_simple(
            system_template="system_role.jinja2",
            task_template=self.stage1_template,
            context=variables,
        )
        prompt = prompt_result.content

        # 调用 LLM
        response = await self.llm.chat(
            messages=[
                {
                    "role": "system",
                    "content": "你是专业的玄幻小说大纲设计师，擅长构建章节骨架和情节框架。",
                },
                {"role": "user", "content": prompt},
            ],
            model=self.get_model(task),
            temperature=0.7,  # 骨架生成温度稍低
            max_tokens=4096,
        )

        # 解析输出
        parsed = await self.parse_output(response.content, task)

        logger.info("M13 Stage1: 骨架生成完成")
        return parsed

    async def _execute_stage2(
        self,
        task: EngineTask,
        stage1_outline: dict[str, Any],
    ) -> dict[str, Any]:
        """执行 Stage2：基于骨架生成正文。"""
        logger.info("M13 Stage2: 开始生成正文")

        # 构建变量
        variables = await self._get_stage2_variables(task, stage1_outline)

        # 渲染 Prompt (使用 build_simple)
        prompt_result = self.prompt_builder.build_simple(
            system_template="system_role.jinja2",
            task_template=self.stage2_template,
            context=variables,
        )
        prompt = prompt_result.content

        # 调用 LLM
        response = await self.llm.chat(
            messages=[
                {
                    "role": "system",
                    "content": "你是专业的玄幻小说作家，擅长创作引人入胜的章节正文。",
                },
                {"role": "user", "content": prompt},
            ],
            model=self.get_model(task),
            temperature=self.default_temperature,
            max_tokens=self.default_max_tokens,
        )

        # 解析输出
        parsed = await self.parse_output(response.content, task)

        logger.info("M13 Stage2: 正文生成完成")
        return parsed

    async def _get_stage1_variables(self, task: EngineTask) -> dict[str, Any]:
        """获取 Stage1 模板变量。"""
        # 使用 self 而不是 super() 来调用本类重写的 get_template_variables
        # 这样可以获取 context_settings 等额外构建的变量
        variables = await self.get_template_variables(task)

        if task.context is None:
            raise ValueError("缺少任务上下文")

        # 获取章节特定参数（get_template_variables 已经设置了基础变量）
        variables['chapter_number'] = task.input.get('chapter_number', 1)
        variables['word_target'] = task.input.get('word_target', 3000)

        return variables

    async def _get_stage2_variables(
        self,
        task: EngineTask,
        stage1_outline: dict[str, Any],
    ) -> dict[str, Any]:
        """获取 Stage2 模板变量。"""
        variables = await super().get_template_variables(task)

        if task.context is None:
            raise ValueError("缺少任务上下文")

        variables['chapter_number'] = task.input.get('chapter_number', 1)
        variables['stage1_outline'] = {'data': stage1_outline}

        # 添加依赖引擎的输出（确保数据结构正确）
        character_state = task.context.get_previous_result("engine.character-state") or {}
        variables['character_state'] = character_state.get('data', character_state) if isinstance(character_state, dict) else {'data': character_state}

        return variables

    async def validate_input(self, task: EngineTask) -> None:
        """验证输入。"""
        await super().validate_input(task)

        required_deps = [
            "engine.character-state",
            "engine.foreshadowing",
            "engine.chapter-spec",
        ]

        if task.context is None:
            raise ValueError("缺少任务上下文")

        for dep in required_deps:
            if not task.context.get_previous_result(dep):
                raise ValueError(f"缺少依赖引擎的输出: {dep}")

    async def get_template_variables(self, task: EngineTask) -> dict[str, Any]:
        """获取模板变量（用于兼容）。"""
        # 两阶段生成使用独立的模板，这里返回基础变量
        variables = await super().get_template_variables(task)

        if task.context is None:
            raise ValueError("缺少任务上下文")

        variables['character_state'] = task.context.get_previous_result("engine.character-state")
        variables['foreshadowing'] = task.context.get_previous_result("engine.foreshadowing")
        variables['chapter_spec'] = task.context.get_previous_result("engine.chapter-spec")
        variables['generation_params'] = task.input

        # 构建 context_settings 用于模板
        world_rules = task.context.get_previous_result("engine.world-rules") or {}
        cultivation_system = task.context.get_previous_result("engine.cultivation-system") or {}
        story_theme = task.context.get_previous_result("engine.story-theme") or {}
        faction = task.context.get_previous_result("engine.faction") or {}

        variables['context_settings'] = {
            'world_overview': world_rules.get('data', {}).get('world_overview', ''),
            'cultivation_system': cultivation_system.get('data', {}).get('system_overview', ''),
            'current_conflict': story_theme.get('data', {}).get('core_conflict', ''),
            'faction_structure': faction.get('data', {}).get('faction_overview', ''),
        }

        return variables

    async def post_process(self, parsed: dict[str, Any], task: EngineTask) -> dict[str, Any]:
        """后处理：添加字数统计等信息。"""
        result = parsed.copy()

        # 添加字数统计
        if "data" in result and isinstance(result["data"], dict):
            content = result["data"].get("content", "")
            if isinstance(content, str):
                result["data"]["wordCount"] = len(content)
            else:
                result["data"]["wordCount"] = 0
        else:
            # 如果没有 data 字段，创建一个
            if "data" not in result:
                result["data"] = {}
            result["data"]["wordCount"] = 0

        return result


# M14 引擎保持不变（已在下方定义）
@register_engine
class M14QualityReviewEngine(JSONOutputEngine):
    """
    M14 质量审核与迭代修正引擎。

    功能：
    - 多维度质量评分（剧情、人物、文笔、伏笔、节奏）
    - 双轨一致性检查（规则引擎 + LLM 审核）
    - 重写决策与建议

    输入：
    - M13 生成的章节内容
    - 上下文事实库

    输出：
    - 质量报告（JSON 格式）
    """

    engine_id = "engine.quality-review"
    engine_name = "M14 质量审核引擎"
    engine_version = "1.0.1"
    engine_description = "审核章节质量，执行双轨一致性检查，决定是否重写"
    category = EngineCategory.GENERATION
    dependencies = ["engine.chapter-generation"]

    default_model = "qwen-plus"
    default_temperature = 0.5  # 审核任务温度降低
    default_max_tokens = 4096

    template_name = "generation/m14_quality_review.jinja2"

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        """初始化质量审核引擎。"""
        super().__init__(*args, **kwargs)

        # 从配置获取质量阈值（支持动态配置）
        self.quality_threshold = settings.QUALITY_THRESHOLD
        self.conflict_threshold = settings.CONFLICT_THRESHOLD
        self.max_rewrite_count = settings.MAX_REWRITE_COUNT

        # 初始化双轨校验器
        self.hard_validator = HardValidator()
        self.soft_checker = ConsistencyChecker(llm_client=self.llm)
        self.dual_validator = DualTrackValidator(self.hard_validator, self.soft_checker)

    async def validate_input(self, task: EngineTask) -> None:
        await super().validate_input(task)
        if task.context is None:
            raise ValueError("缺少任务上下文")
        if not task.context.get_previous_result("engine.chapter-generation"):
            raise ValueError("缺少 M13 引擎的输出")

    async def get_template_variables(self, task: EngineTask) -> dict[str, Any]:
        variables = await super().get_template_variables(task)
        if task.context is None:
            raise ValueError("缺少任务上下文")
        variables["chapter_content"] = task.context.get_previous_result("engine.chapter-generation")
        variables["review_params"] = task.input
        return variables

    async def post_process(self, parsed: dict[str, Any], task: EngineTask) -> dict[str, Any]:
        data = parsed.get("data", {})

        # 执行双轨一致性检查
        chapter_data = task.context.get_previous_result("engine.chapter-generation") if task.context else {}
        chapter_content = chapter_data.get("data", {}) if isinstance(chapter_data, dict) else chapter_data

        # 提取章节信息
        chapter_number = chapter_content.get("chapter_number", 1)
        content_text = chapter_content.get("content", "")
        project_id = task.context.project_id if task.context else "unknown"

        # 创建章节内容包装对象
        chapter_wrapper = ChapterContent(
            content=content_text,
            chapter_number=chapter_number,
            project_id=project_id,
        )

        # 获取已知角色和物品列表（用于硬校验）
        known_characters = self._get_known_characters(task.context)
        known_items = self._get_known_items(task.context)

        # 执行双轨校验
        # 从上下文获取事实库（如果 RAG 可用）
        fact_store = self._get_fact_store(task.context, project_id)

        consistency_result = await self.dual_validator.validate(
            chapter_content=chapter_wrapper,
            fact_store=fact_store,
            chapter_number=chapter_number,
            project_id=project_id,
            known_characters=known_characters,
            known_items=known_items,
        )

        # 合并校验结果
        data["consistency_check"] = {
            "total_facts": consistency_result.total_facts,
            "conflicts": [c.to_dict() if hasattr(c, "to_dict") else c for c in consistency_result.conflicts],
            "conflict_rate": consistency_result.conflict_rate,
            "has_critical_conflict": consistency_result.has_critical_conflict,
        }

        # 决定是否需要重写
        quality_score = data.get("overall_score", 0)
        has_critical = consistency_result.has_critical_conflict
        conflict_rate = consistency_result.conflict_rate

        need_rewrite = (
            quality_score < self.quality_threshold or
            has_critical or
            conflict_rate > self.conflict_threshold
        )

        # 获取当前重写次数
        rewrite_count = task.context.get_shared_state("rewrite_count", 0) if task.context else 0

        # 决定审核结果
        if has_critical:
            decision = "rewrite"
        elif rewrite_count >= self.max_rewrite_count:
            decision = "manual_review"
        elif need_rewrite:
            decision = "rewrite"
        else:
            decision = "approve"

        data["rewrite_decision"] = {
            "decision": decision,
            "need_rewrite": need_rewrite,
            "reason": self._generate_decision_reason(quality_score, consistency_result),
            "rewrite_count": rewrite_count,
            "max_rewrite_count": self.max_rewrite_count,
        }

        logger.info(
            f"M14 质量审核完成: score={quality_score:.2f}, "
            f"conflicts={len(consistency_result.conflicts)}, "
            f"conflict_rate={conflict_rate:.3f}, decision={decision}"
        )

        return parsed

    def _get_fact_store(self, context: Any, project_id: str) -> Any:
        """从上下文中获取事实库（RAG）和数据库事实。"""
        # 获取或创建 RAG 检索协调器
        if not hasattr(self, "_retrieval_coordinator"):
            from src.rag import RetrievalCoordinator

            # 使用项目的 LLM 客户端创建检索协调器
            self._retrieval_coordinator = RetrievalCoordinator(llm_client=self.llm)

        # 创建一个包装的事实库对象，同时支持 RAG 检索和数据库查询
        class FactStoreWrapper:
            def __init__(self, retrieval_coordinator, project_id):
                self.retrieval_coordinator = retrieval_coordinator
                self.project_id = project_id
                self._db_facts = None

            async def get_recent_facts(self, limit: int = 50) -> list[dict]:
                """从数据库获取最近的事实记录。"""
                if self._db_facts is None:
                    from src.db.session import SessionLocal
                    from src.models.fact import Fact as FactModel
                    from sqlalchemy import select

                    async with SessionLocal() as session:
                        result = await session.execute(
                            select(FactModel)
                            .where(
                                FactModel.project_id == self.project_id,
                                FactModel.is_active.is_(True),
                            )
                            .order_by(FactModel.chapter.desc())
                            .limit(limit)
                        )
                        scalars_result = await result.scalars()

                        facts = await scalars_result.all()
                        self._db_facts = [
                            {
                                "id": f.id,
                                "type": f.fact_type,
                                "entities": f.entities or [],
                                "chapter": f.chapter,
                                "content": f.content,
                            }
                            for f in facts
                        ]
                return self._db_facts

        return FactStoreWrapper(self._retrieval_coordinator, project_id)

    def _get_known_characters(self, context: Any) -> list[str]:
        """从上下文中获取已知角色列表。"""
        if context is None:
            return ["主角"]

        # 从 M10 人物状态引擎输出中获取角色列表
        character_state_result = context.get_previous_result("engine.character-state")
        if not character_state_result:
            return ["主角"]

        # 解析角色状态数据
        data = character_state_result.get("data", {})
        characters = data.get("characters", [])

        if characters:
            return [c.get("name", "未知角色") for c in characters if c.get("name")]

        # 如果有角色状态列表，提取角色名
        character_states = data.get("character_states", [])
        if character_states:
            return [s.get("name", "未知角色") for s in character_states if s.get("name")]

        return ["主角"]  # 默认值

    def _get_known_items(self, context: Any) -> list[str]:
        """从上下文中获取已知物品列表。"""
        if context is None:
            return []

        # 从 M06 功法法宝引擎输出中获取物品列表
        artifacts_result = context.get_previous_result("engine.artifacts")
        if not artifacts_result:
            return []

        data = artifacts_result.get("data", {})
        items = []

        # 提取功法名称
        techniques = data.get("techniques", [])
        if techniques:
            items.extend([t.get("name", "") for t in techniques if t.get("name")])

        # 提取法宝名称
        artifacts = data.get("artifacts", [])
        if artifacts:
            items.extend([a.get("name", "") for a in artifacts if a.get("name")])

        # 提取材料名称
        materials = data.get("materials", [])
        if materials:
            items.extend([m.get("name", "") for m in materials if m.get("name")])

        return items

    def _generate_decision_reason(
        self,
        quality_score: float,
        consistency_result: Any,
    ) -> str:
        """生成决策原因说明。"""
        reasons = []

        if quality_score < self.quality_threshold:
            reasons.append(f"质量评分 {quality_score:.2f} 低于阈值 {self.quality_threshold}")

        if consistency_result.has_critical_conflict:
            critical_count = sum(
                1 for c in consistency_result.conflicts
                if hasattr(c, "severity") and c.severity.value == "critical"
            )
            reasons.append(f"发现 {critical_count} 个致命冲突")

        if consistency_result.conflict_rate > self.conflict_threshold:
            reasons.append(
                f"冲突率 {consistency_result.conflict_rate:.3f} 超过阈值 {self.conflict_threshold}"
            )

        if not reasons:
            reasons.append("质量合格，一致性检查通过")

        return "；".join(reasons)
