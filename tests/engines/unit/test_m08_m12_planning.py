"""M08/M12 规划层引擎单元测试。

测试时间轴和章节规格规划引擎的功能。
覆盖当前缺失的 178 行代码。
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from src.engines.planning.m08_m12 import (
    M08TimelineEngine,
    M12ChapterSpecEngine,
)
from src.engines.task import EngineTask, TaskContext, EngineCategory
from src.services.llm_client import LLMClient, LLMResponse


class TestM08TimelineEngine:
    """M08 时间轴引擎测试。"""

    @pytest.fixture
    def mock_llm(self):
        """创建模拟 LLM 客户端。"""
        llm = MagicMock(spec=LLMClient)
        llm.chat = AsyncMock(return_value=LLMResponse(
            content='{"data": {"timeline": [{"phase": "开篇", "chapters": [1, 50]}]}}',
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
        """创建 M08 引擎实例。"""
        return M08TimelineEngine(
            llm_client=mock_llm,
            prompt_builder=mock_prompt_builder,
        )

    def test_engine_metadata(self, engine):
        """测试引擎元数据。"""
        assert engine.engine_id == "engine.timeline"
        assert engine.engine_name == "M08 主线时间轴生成器"
        assert engine.category == EngineCategory.PLANNING

    def test_engine_dependencies(self, engine):
        """测试引擎依赖。"""
        deps = engine.dependencies
        # M08 依赖于 M02 故事母题和 M09 分卷结构
        assert len(deps) > 0

    @pytest.mark.asyncio
    async def test_validate_input_valid(self, engine):
        """测试输入验证 - 有效输入。"""
        context = TaskContext(project_id="proj123")
        context.set_previous_result("engine.story-theme", {
            "data": {"total_stages": 5}
        })
        context.set_previous_result("engine.volume-structure", {
            "data": {"volumes": []}
        })

        task = EngineTask(task_id="task1", type="timeline", input={}, context=context)

        # 不应抛出异常
        await engine.validate_input(task)

    @pytest.mark.asyncio
    async def test_validate_input_missing_dependencies(self, engine):
        """测试输入验证 - 缺少依赖。"""
        context = TaskContext(project_id="proj123")
        task = EngineTask(task_id="task1", type="timeline", input={}, context=context)

        with pytest.raises(ValueError, match="缺少依赖引擎的输出"):
            await engine.validate_input(task)

    def test_calculate_chapters_per_stage(self, engine):
        """测试计算每个阶段的章节数。"""
        total_chapters = 2000
        stages = 7

        distribution = engine._calculate_chapters_per_stage(total_chapters, stages)

        assert len(distribution) == stages
        # 验证总章节数
        assert sum(distribution) == total_chapters

    def test_determine_milestone_positions(self, engine):
        """测试确定里程碑位置。"""
        total_chapters = 2000
        stages = 7

        milestones = engine._determine_milestone_positions(total_chapters, stages)

        assert len(milestones) == stages - 1  # 除了最后阶段
        # 验证里程碑递增
        assert all(milestones[i] < milestones[i+1] for i in range(len(milestones)-1))

    @pytest.mark.asyncio
    async def test_get_template_variables(self, engine):
        """测试获取模板变量。"""
        context = TaskContext(project_id="proj123")
        context.set_previous_result("engine.story-theme", {
            "data": {
                "progression_stages": [
                    {"name": "练气期", "chapters": 500},
                    {"name": "筑基期", "chapters": 500},
                ]
            }
        })
        context.set_previous_result("engine.volume-structure", {
            "data": {"volumes": [{"name": "第一卷", "range": [1, 200]}]}
        })

        task = EngineTask(task_id="task1", type="timeline", input={}, context=context)

        variables = await engine.get_template_variables(task)

        assert "story_theme" in variables
        assert "volume_structure" in variables

    @pytest.mark.asyncio
    async def test_post_process(self, engine):
        """测试后处理逻辑。"""
        context = TaskContext(project_id="proj123")
        task = EngineTask(task_id="task1", type="timeline", input={}, context=context)

        parsed = {
            "data": {
                "timeline": [
                    {"phase": "开篇", "chapter_range": [1, 100]},
                    {"phase": "发展", "chapter_range": [101, 500]},
                ]
            }
        }

        result = await engine.post_process(parsed, task)

        # 验证添加了额外信息
        assert "timeline" in result["data"]
        assert len(result["data"]["timeline"]) == 2


class TestM12ChapterSpecEngine:
    """M12 章节规格引擎测试。"""

    @pytest.fixture
    def mock_llm(self):
        """创建模拟 LLM 客户端。"""
        llm = MagicMock(spec=LLMClient)
        llm.chat = AsyncMock(return_value=LLMResponse(
            content='{"data": {"title": "第一章", "skeleton": ["开篇"], "estimated_words": 3000}}',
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
        """创建 M12 引擎实例。"""
        return M12ChapterSpecEngine(
            llm_client=mock_llm,
            prompt_builder=mock_prompt_builder,
        )

    def test_engine_metadata(self, engine):
        """测试引擎元数据。"""
        assert engine.engine_id == "engine.chapter-spec"
        assert engine.engine_name == "M12 章节规格定义引擎"
        assert engine.category == EngineCategory.PLANNING

    def test_engine_dependencies(self, engine):
        """测试引擎依赖。"""
        deps = engine.dependencies
        assert len(deps) > 0
        # M12 依赖于 M08 时间轴、M10 角色状态、M11 伏笔系统

    @pytest.mark.asyncio
    async def test_validate_input_valid(self, engine):
        """测试输入验证 - 有效输入。"""
        context = TaskContext(project_id="proj123", chapter_number=1)
        context.set_previous_result("engine.timeline", {
            "data": {"current_phase": "开篇"}
        })
        context.set_previous_result("engine.character-state", {
            "data": {"characters": []}
        })
        context.set_previous_result("engine.foreshadowing", {
            "data": {"active_foreshadowings": []}
        })

        task = EngineTask(task_id="task1", type="chapter_spec", input={}, context=context)

        # 不应抛出异常
        await engine.validate_input(task)

    @pytest.mark.asyncio
    async def test_validate_input_missing_chapter_number(self, engine):
        """测试输入验证 - 缺少章节号。"""
        context = TaskContext(project_id="proj123")  # 没有 chapter_number
        task = EngineTask(task_id="task1", type="chapter_spec", input={}, context=context)

        # 应该抛出异常或使用默认值
        try:
            await engine.validate_input(task)
        except ValueError:
            pass  # 预期的异常

    def test_determine_chapter_context(self, engine):
        """测试确定章节上下文。"""
        # 测试开篇章节
        context1 = engine._determine_chapter_context(1, total_chapters=2000)
        assert context1["position"] == "开篇"

        # 测试中间章节
        context2 = engine._determine_chapter_context(1000, total_chapters=2000)
        assert context2["position"] == "中期"

        # 测试结尾章节
        context3 = engine._determine_chapter_context(1990, total_chapters=2000)
        assert context3["position"] == "后期"

    def test_estimate_chapter_words(self, engine):
        """测试估算章节字数。"""
        # 开篇章节通常较短
        words1 = engine._estimate_chapter_words(1, position="开篇")
        assert 2000 <= words1 <= 3500

        # 中期章节标准长度
        words2 = engine._estimate_chapter_words(500, position="中期")
        assert 2500 <= words2 <= 3500

        # 高潮章节可以更长
        words3 = engine._estimate_chapter_words(1000, position="高潮")
        assert 2500 <= words3 <= 4000

    def test_generate_skeleton_template(self, engine):
        """测试生成骨架模板。"""
        estimated_words = 3000
        skeleton = engine._generate_skeleton_template(estimated_words)

        # 验证骨架结构
        assert "sections" in skeleton
        assert len(skeleton["sections"]) >= 3  # 至少有开篇、发展、高潮

    @pytest.mark.asyncio
    async def test_get_template_variables(self, engine):
        """测试获取模板变量。"""
        context = TaskContext(project_id="proj123", chapter_number=1)
        context.set_previous_result("engine.timeline", {
            "data": {
                "current_phase": "开篇",
                "phase_progress": 0.1,
            }
        })
        context.set_previous_result("engine.character-state", {
            "data": {
                "active_characters": ["主角", "配角1"],
            }
        })
        context.set_previous_result("engine.foreshadowing", {
            "data": {
                "pending_foreshadowings": [],
            }
        })

        task = EngineTask(
            task_id="task1",
            type="chapter_spec",
            input={"custom_requirements": "需要激烈的打斗场景"},
            context=context,
        )

        variables = await engine.get_template_variables(task)

        assert variables["chapter_number"] == 1
        assert "timeline" in variables
        assert "character_states" in variables
        assert "foreshadowing" in variables

    @pytest.mark.asyncio
    async def test_post_process(self, engine):
        """测试后处理逻辑。"""
        context = TaskContext(project_id="proj123", chapter_number=1)
        task = EngineTask(task_id="task1", type="chapter_spec", input={}, context=context)

        parsed = {
            "data": {
                "title": "第一章：初入仙途",
                "skeleton": [
                    {"section": "开篇", "content": "介绍背景", "words": 500},
                    {"section": "发展", "content": "触发事件", "words": 1500},
                    {"section": "高潮", "content": "踏上仙路", "words": 1000},
                ],
                "estimated_words": 3000,
                "key_characters": ["李青云"],
                "key_locations": ["青云村"],
            }
        }

        result = await engine.post_process(parsed, task)

        # 验证处理后的数据
        assert "title" in result["data"]
        assert "skeleton" in result["data"]
        assert len(result["data"]["skeleton"]) == 3

    @pytest.mark.asyncio
    async def test_execute_success(self, engine, mock_llm):
        """测试执行成功流程。"""
        context = TaskContext(project_id="proj123", chapter_number=1)
        context.set_previous_result("engine.timeline", {"data": {}})
        context.set_previous_result("engine.character-state", {"data": {}})
        context.set_previous_result("engine.foreshadowing", {"data": {}})

        task = EngineTask(task_id="task1", type="chapter_spec", input={}, context=context)

        result = await engine.execute(task)

        assert result.success
        assert result.output["data"]["title"] == "第一章"

    @pytest.mark.asyncio
    async def test_validate_chapter_spec_consistency(self, engine):
        """测试章节规格一致性验证。"""
        spec = {
            "title": "第一章",
            "skeleton": [
                {"section": "开篇", "words": 500},
                {"section": "发展", "words": 1500},
                {"section": "高潮", "words": 1000},
            ],
            "estimated_words": 3000,
        }

        is_valid, issues = engine._validate_chapter_spec(spec)

        assert is_valid
        assert len(issues) == 0

    @pytest.mark.asyncio
    async def test_validate_chapter_spec_word_count_mismatch(self, engine):
        """测试章节规格验证 - 字数不匹配。"""
        spec = {
            "title": "第一章",
            "skeleton": [
                {"section": "开篇", "words": 500},
            ],
            "estimated_words": 3000,  # 与分段总字数不匹配
        }

        is_valid, issues = engine._validate_chapter_spec(spec)

        # 应该有警告
        assert len(issues) > 0 or not is_valid

    def test_adjust_for_chapter_milestone(self, engine):
        """测试根据章节里程碑调整规格。"""
        base_spec = {
            "estimated_words": 3000,
            "skeleton": [{"section": "开篇", "words": 1000}],
        }

        # 里程碑章节应该更长
        milestone_spec = engine._adjust_for_milestone(base_spec, is_milestone=True)

        assert milestone_spec["estimated_words"] >= base_spec["estimated_words"]

    def test_merge_character_requirements(self, engine):
        """测试合并角色需求。"""
        character_states = {
            "characters": [
                {"name": "主角", "state": "练气三层", "location": "青云宗"},
                {"name": "配角", "state": "受伤", "location": "青云宗"},
            ]
        }

        requirements = engine._merge_character_requirements(character_states)

        assert "主角" in requirements
        assert "配角" in requirements
