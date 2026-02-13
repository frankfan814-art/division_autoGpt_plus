"""M13 章节生成引擎单元测试。

测试两阶段生成流程和核心功能。
覆盖当前缺失的 141 行代码。
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from src.engines.generation.m13_m14 import (
    M13ChapterGenerationEngine,
    M14QualityReviewEngine,
    ChapterContent,
)
from src.engines.task import EngineTask, TaskContext, EngineCategory
from src.services.llm_client import LLMClient, LLMResponse


class TestChapterContent:
    """ChapterContent 数据类测试。"""

    def test_create_chapter_content(self):
        """测试创建章节内容。"""
        content = ChapterContent(
            content="这是章节内容",
            chapter_number=1,
            project_id="proj123",
        )

        assert content.content == "这是章节内容"
        assert content.chapter_number == 1
        assert content.project_id == "proj123"

    def test_chapter_content_length(self):
        """测试章节内容长度。"""
        content = ChapterContent(
            content="这是章节内容",
            chapter_number=1,
            project_id="proj123",
        )

        assert len(content) == 6

    def test_chapter_content_length_empty(self):
        """测试空章节内容长度。"""
        content = ChapterContent(
            content="",
            chapter_number=1,
            project_id="proj123",
        )

        assert len(content) == 0


class TestM13ChapterGenerationEngine:
    """M13 章节生成引擎测试。"""

    @pytest.fixture
    def mock_llm(self):
        """创建模拟 LLM 客户端。"""
        llm = MagicMock(spec=LLMClient)
        llm.chat = AsyncMock(return_value=LLMResponse(
            content='{"data": {"content": "生成的章节内容"}}',
            model="qwen-plus",
            prompt_tokens=100,
            completion_tokens=200,
            total_tokens=300,
        ))
        return llm

    @pytest.fixture
    def mock_prompt_builder(self):
        """创建模拟 Prompt 构建器。"""
        from src.engines.task import PromptResult

        builder = MagicMock()
        builder.build_simple = MagicMock(return_value=PromptResult(
            messages=[{"role": "system", "content": "test"}]
        ))
        return builder

    @pytest.fixture
    def engine(self, mock_llm, mock_prompt_builder):
        """创建 M13 引擎实例。"""
        return M13ChapterGenerationEngine(
            llm_client=mock_llm,
            prompt_builder=mock_prompt_builder,
        )

    def test_engine_metadata(self, engine):
        """测试引擎元数据。"""
        assert engine.engine_id == "engine.chapter-generation"
        assert engine.engine_name == "M13 章节生成引擎"
        assert engine.category == EngineCategory.GENERATION
        assert engine.default_model == "qwen-plus"
        assert engine.default_temperature == 0.8
        assert engine.default_max_tokens == 8192
        assert engine.stage1_template == "generation/m13_stage1_outline.jinja2"
        assert engine.stage2_template == "generation/m13_stage2_content.jinja2"

    def test_engine_dependencies(self, engine):
        """测试引擎依赖。"""
        deps = engine.dependencies
        assert "engine.character-state" in deps
        assert "engine.foreshadowing" in deps
        assert "engine.chapter-spec" in deps

    def test_postprocessor_initialization(self, engine):
        """测试后处理器初始化。"""
        assert engine.postprocessor is not None
        assert engine.stage1_postprocessor is not None

    @pytest.mark.asyncio
    async def test_execute_two_stage_generation(self, engine, mock_llm):
        """测试执行两阶段生成。"""
        # 设置 Stage1 响应
        stage1_response = LLMResponse(
            content='{"data": {"outline": ["场景1", "场景2"], "segments": [{"section": "开篇", "target_words": 500}]}}',
            model="qwen-plus",
            prompt_tokens=50,
            completion_tokens=100,
            total_tokens=150,
        )

        # 设置 Stage2 响应
        stage2_response = LLMResponse(
            content='{"data": {"content": "这是生成的章节内容" * 100}}',
            model="qwen-plus",
            prompt_tokens=100,
            completion_tokens=200,
            total_tokens=300,
        )

        mock_llm.chat.side_effect = [stage1_response, stage2_response]

        context = TaskContext(project_id="proj123", chapter_number=1)
        context.set_previous_result("engine.chapter-spec", {
            "data": {"title": "第一章", "skeleton": []}
        })
        context.set_previous_result("engine.character-state", {"data": {}})
        context.set_previous_result("engine.foreshadowing", {"data": {}})

        task = EngineTask(task_id="task1", type="chapter_generation", input={}, context=context)

        result = await engine.execute(task)

        assert result.success
        assert "content" in result.output.get("data", {})

    @pytest.mark.asyncio
    async def test_execute_with_missing_dependencies(self, engine):
        """测试执行 - 缺少依赖。"""
        context = TaskContext(project_id="proj123", chapter_number=1)
        # 不设置依赖结果
        task = EngineTask(task_id="task1", type="chapter_generation", input={}, context=context)

        result = await engine.execute(task)

        assert not result.success
        assert "缺少依赖引擎的输出" in result.error

    @pytest.mark.asyncio
    async def test_post_process_with_content(self, engine):
        """测试后处理 - 有内容。"""
        context = TaskContext(project_id="proj123")
        task = EngineTask(task_id="task1", type="chapter_generation", input={}, context=context)

        parsed = {
            "data": {
                "content": "这是章节内容" * 100,
            }
        }

        result = await engine.post_process(parsed, task)

        assert "wordCount" in result["data"]
        assert result["data"]["wordCount"] > 0

    @pytest.mark.asyncio
    async def test_post_process_without_content(self, engine):
        """测试后处理 - 无内容。"""
        context = TaskContext(project_id="proj123")
        task = EngineTask(task_id="task1", type="chapter_generation", input={}, context=context)

        parsed = {"data": {}}

        result = await engine.post_process(parsed, task)

        assert "data" in result

    @pytest.mark.asyncio
    async def test_get_template_variables(self, engine):
        """测试获取模板变量。"""
        context = TaskContext(project_id="proj123", chapter_number=5)
        context.set_previous_result("engine.chapter-spec", {
            "data": {"title": "第五章", "key_points": ["高潮1"]}
        })
        context.set_previous_result("engine.character-state", {
            "data": {"characters": [{"name": "张三", "location": "山门"}]}
        })
        context.set_previous_result("engine.foreshadowing", {
            "data": {"foreshadowings": []}
        })

        task = EngineTask(task_id="task1", type="chapter_generation", input={}, context=context)

        variables = await engine.get_template_variables(task)

        assert variables["chapter_number"] == 5
        assert "chapter_spec" in variables
        assert "character_states" in variables
        assert "foreshadowing" in variables


class TestM14QualityReviewEngine:
    """M14 质量审核引擎测试。"""

    @pytest.fixture
    def mock_llm(self):
        """创建模拟 LLM 客户端。"""
        llm = MagicMock(spec=LLMClient)
        llm.chat = AsyncMock(return_value=LLMResponse(
            content='{"data": {"quality_score": 0.8, "decision": "approved", "reason": "质量良好"}}',
            model="qwen-plus",
            prompt_tokens=100,
            completion_tokens=100,
            total_tokens=200,
        ))
        return llm

    @pytest.fixture
    def mock_prompt_builder(self):
        """创建模拟 Prompt 构建器。"""
        from src.engines.task import PromptResult

        builder = MagicMock()
        builder.build_simple = MagicMock(return_value=PromptResult(
            messages=[{"role": "system", "content": "test"}]
        ))
        return builder

    @pytest.fixture
    def engine(self, mock_llm, mock_prompt_builder):
        """创建 M14 引擎实例。"""
        return M14QualityReviewEngine(
            llm_client=mock_llm,
            prompt_builder=mock_prompt_builder,
        )

    def test_engine_metadata(self, engine):
        """测试引擎元数据。"""
        assert engine.engine_id == "engine.quality-review"
        assert engine.engine_name == "M14 质量审核引擎"
        assert engine.category == EngineCategory.GENERATION
        assert engine.default_temperature == 0.5
        assert engine.QUALITY_THRESHOLD == 0.75
        assert engine.CONFLICT_THRESHOLD == 0.01
        assert engine.MAX_REWRITE_COUNT == 3

    def test_generate_decision_reason_all_good(self, engine):
        """测试生成决策原因 - 全部合格。"""
        consistency_result = MagicMock()
        consistency_result.has_critical_conflict = False
        consistency_result.conflict_rate = 0.005
        consistency_result.conflicts = []

        reason = engine._generate_decision_reason(0.8, consistency_result)

        assert "合格" in reason or "通过" in reason

    def test_generate_decision_reason_low_score(self, engine):
        """测试生成决策原因 - 分数低。"""
        consistency_result = MagicMock()
        consistency_result.has_critical_conflict = False
        consistency_result.conflict_rate = 0.005
        consistency_result.conflicts = []

        reason = engine._generate_decision_reason(0.6, consistency_result)

        assert "低于阈值" in reason or "不达标" in reason

    def test_generate_decision_reason_critical_conflict(self, engine):
        """测试生成决策原因 - 有致命冲突。"""
        consistency_result = MagicMock()
        consistency_result.has_critical_conflict = True
        consistency_result.conflict_rate = 0.01
        consistency_result.conflicts = [
            MagicMock(severity=MagicMock(value="critical"))
        ]

        reason = engine._generate_decision_reason(0.8, consistency_result)

        assert "冲突" in reason or "致命" in reason

    def test_generate_decision_reason_high_conflict_rate(self, engine):
        """测试生成决策原因 - 冲突率高。"""
        consistency_result = MagicMock()
        consistency_result.has_critical_conflict = False
        consistency_result.conflict_rate = 0.05
        consistency_result.conflicts = []

        reason = engine._generate_decision_reason(0.8, consistency_result)

        assert "冲突率" in reason or "超过" in reason

    def test_get_known_characters_default(self, engine):
        """测试获取已知角色 - 默认值。"""
        context = TaskContext(project_id="proj123")
        characters = engine._get_known_characters(context)

        assert isinstance(characters, list)
        assert "主角" in characters

    def test_get_known_characters_from_context(self, engine):
        """测试获取已知角色 - 从上下文。"""
        context = TaskContext(project_id="proj123")
        context.set_previous_result("engine.characters", {
            "data": {"characters": [{"name": "张三"}, {"name": "李四"}]}
        })

        characters = engine._get_known_characters(context)

        assert "张三" in characters or len(characters) > 0

    def test_get_known_items_default(self, engine):
        """测试获取已知物品 - 默认值。"""
        context = TaskContext(project_id="proj123")
        items = engine._get_known_items(context)

        assert isinstance(items, list)

    @pytest.mark.asyncio
    async def test_execute_approved(self, engine, mock_llm):
        """测试执行 - 审核通过。"""
        from src.validators.consistency_checker import ConsistencyResult

        # 设置 LLM 响应
        mock_llm.chat.return_value = LLMResponse(
            content='{"data": {"quality_score": 0.85, "decision": "approved", "issues": []}}',
            model="qwen-plus",
            prompt_tokens=100,
            completion_tokens=50,
            total_tokens=150,
        )

        context = TaskContext(project_id="proj123", chapter_number=1)

        # Mock consistency checker
        with patch.object(engine, '_run_consistency_check', new_callable=AsyncMock) as mock_check:
            mock_check.return_value = ConsistencyResult(
                conflicts=[],
                conflict_rate=0.005,
                has_critical_conflict=False,
            )

            task = EngineTask(
                task_id="task1",
                type="quality_review",
                input={"chapter_content": ChapterContent(
                    content="测试章节内容",
                    chapter_number=1,
                    project_id="proj123"
                )},
                context=context,
            )

            result = await engine.execute(task)

            assert result.success
            assert result.output["data"]["decision"] == "approved"

    @pytest.mark.asyncio
    async def test_execute_rewrite_needed(self, engine, mock_llm):
        """测试执行 - 需要重写。"""
        # 设置 LLM 响应 - 质量低
        mock_llm.chat.return_value = LLMResponse(
            content='{"data": {"quality_score": 0.6, "decision": "rewrite", "issues": ["逻辑不连贯"]}}',
            model="qwen-plus",
            prompt_tokens=100,
            completion_tokens=50,
            total_tokens=150,
        )

        context = TaskContext(project_id="proj123", chapter_number=1)

        from src.validators.consistency_checker import ConsistencyResult

        with patch.object(engine, '_run_consistency_check', new_callable=AsyncMock) as mock_check:
            mock_check.return_value = ConsistencyResult(
                conflicts=[],
                conflict_rate=0.005,
                has_critical_conflict=False,
            )

            task = EngineTask(
                task_id="task1",
                type="quality_review",
                input={"chapter_content": ChapterContent(
                    content="测试章节内容",
                    chapter_number=1,
                    project_id="proj123"
                )},
                context=context,
            )

            result = await engine.execute(task)

            # 应该触发重写逻辑
            assert "decision" in result.output["data"]

    @pytest.mark.asyncio
    async def test_execute_max_rewrites_exceeded(self, engine, mock_llm):
        """测试执行 - 超过最大重写次数。"""
        # 设置 LLM 响应 - 持续低质量
        mock_llm.chat.return_value = LLMResponse(
            content='{"data": {"quality_score": 0.5, "decision": "rewrite", "issues": ["持续问题"]}}',
            model="qwen-plus",
            prompt_tokens=100,
            completion_tokens=50,
            total_tokens=150,
        )

        context = TaskContext(project_id="proj123", chapter_number=1)

        from src.validators.consistency_checker import ConsistencyResult

        with patch.object(engine, '_run_consistency_check', new_callable=AsyncMock) as mock_check:
            mock_check.return_value = ConsistencyResult(
                conflicts=[],
                conflict_rate=0.005,
                has_critical_conflict=False,
            )

            task = EngineTask(
                task_id="task1",
                type="quality_review",
                input={
                    "chapter_content": ChapterContent(
                        content="测试章节内容",
                        chapter_number=1,
                        project_id="proj123"
                    ),
                    "rewrite_count": 3,  # 已达到最大重写次数
                },
                context=context,
            )

            result = await engine.execute(task)

            # 应该强制接受
            assert "decision" in result.output["data"]

    def test_calculate_final_score(self, engine):
        """测试计算最终得分。"""
        # 质量分高，冲突率低
        score1 = engine._calculate_final_score(0.85, 0.005)
        assert score1 > 0.8

        # 质量分中等，冲突率高
        score2 = engine._calculate_final_score(0.75, 0.05)
        assert score2 < 0.75

        # 有致命冲突
        score3 = engine._calculate_final_score_with_critical(0.9, True)
        assert score3 < 0.5
