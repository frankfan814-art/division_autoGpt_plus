"""引擎模块单元测试。"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from src.engines import EngineTask, TaskContext, EngineResult
from src.engines.foundation.m01_project_positioning import M01ProjectPositioningEngine
from src.engines.foundation.m02_story_theme import M02StoryThemeEngine
from src.engines.generation.m13_m14 import (
    ChapterContent,
    M13ChapterGenerationEngine,
    M14QualityReviewEngine,
)


class TestEngineTask:
    """EngineTask 测试。"""

    @pytest.fixture
    def sample_context(self):
        """创建示例任务上下文。"""
        context = TaskContext(
            project_id="project_123",
            chapter_number=1,
        )
        context.set_previous_result("engine.test", {"data": "test"})
        return context

    def test_create_task(self, sample_context):
        """测试创建任务。"""
        task = EngineTask(
            task_id="task_123",
            type="test",
            input={"key": "value"},
            context=sample_context,
        )

        assert task.task_id == "task_123"
        assert task.type == "test"
        assert task.input["key"] == "value"
        assert task.context.project_id == "project_123"


class TestM01ProjectPositioningEngine:
    """M01 项目定位引擎测试。"""

    @pytest.fixture
    def engine(self, mock_llm_client):
        """创建 M01 引擎实例。"""
        from src.prompts.builder import PromptBuilder

        return M01ProjectPositioningEngine(
            llm_client=mock_llm_client,
            prompt_builder=PromptBuilder(),
        )

    @pytest.fixture
    def sample_task(self):
        """创建示例任务。"""
        context = TaskContext(project_id="project_123")
        return EngineTask(
            task_id="task_001",
            type="project_positioning",
            input={
                "genre": "东方玄幻",
                "target_audience": {"age_range": "18-30", "gender": "男性"},
                "scale": {"total_chapters": 2000, "words_per_chapter": 3000},
            },
            context=context,
        )

    def test_engine_metadata(self, engine):
        """测试引擎元数据。"""
        assert engine.engine_id == "engine.project-positioning"
        assert engine.engine_name == "M01 项目定位引擎"
        assert engine.category.value == "foundation"
        assert len(engine.dependencies) == 0

    @pytest.mark.asyncio
    async def test_validate_input_valid(self, engine, sample_task):
        """测试输入验证 - 合法输入。"""
        # 不应抛出异常
        await engine.validate_input(sample_task)

    @pytest.mark.asyncio
    async def test_validate_input_invalid_chapters(self, engine):
        """测试输入验证 - 非法章节数。"""
        context = TaskContext(project_id="project_123")
        task = EngineTask(
            task_id="task_002",
            type="project_positioning",
            input={
                "scale": {"total_chapters": 50, "words_per_chapter": 3000},  # 章节数太少
            },
            context=context,
        )

        with pytest.raises(ValueError, match="章节数必须在"):
            await engine.validate_input(task)

    @pytest.mark.asyncio
    async def test_validate_input_invalid_words(self, engine):
        """测试输入验证 - 非法字数。"""
        context = TaskContext(project_id="project_123")
        task = EngineTask(
            task_id="task_003",
            type="project_positioning",
            input={
                "scale": {"total_chapters": 2000, "words_per_chapter": 500},  # 字数太少
            },
            context=context,
        )

        with pytest.raises(ValueError, match="单章字数必须在"):
            await engine.validate_input(task)

    def test_get_template_variables(self, engine, sample_task):
        """测试获取模板变量 - 同步方法。"""
        # 由于是异步方法，使用同步运行
        import asyncio

        async def _test():
            variables = await engine.get_template_variables(sample_task)
            assert "user_preferences" in variables
            assert variables["user_preferences"]["genre"] == "东方玄幻"

        asyncio.run(_test())

    def test_post_process(self, engine):
        """测试后处理逻辑。"""
        import asyncio

        async def _test():
            context = TaskContext(project_id="project_123")
            task = EngineTask(
                task_id="task_004",
                type="project_positioning",
                input={},
                context=context,
            )

            parsed = {
                "data": {
                    "genre": {"primary": "东方玄幻", "tags": []},
                    "scale": {
                        "total_chapters": 2000,
                        "words_per_chapter": 3000,
                        "update_schedule": {"chapters_per_day": 2},
                    },
                }
            }

            result = await engine.post_process(parsed, task)

            # 检查计算的字数
            assert result["data"]["scale"]["total_words"] == 6000000
            # 检查计算的天数
            assert result["data"]["scale"]["update_schedule"]["expected_duration_days"] == 1000
            # 检查默认标签
            assert len(result["data"]["genre"]["tags"]) > 0

        asyncio.run(_test())


class TestM02StoryThemeEngine:
    """M02 故事母题引擎测试。"""

    @pytest.fixture
    def engine(self, mock_llm_client):
        """创建 M02 引擎实例。"""
        from src.prompts.builder import PromptBuilder

        return M02StoryThemeEngine(
            llm_client=mock_llm_client,
            prompt_builder=PromptBuilder(),
        )

    @pytest.fixture
    def sample_task(self):
        """创建示例任务。"""
        context = TaskContext(project_id="project_123")
        # 添加 M01 引擎的输出
        context.set_previous_result(
            "engine.project-positioning",
            {
                "data": {
                    "genre": {"primary": "东方玄幻", "secondary": "修真"},
                    "scale": {"total_chapters": 2000},
                }
            },
        )
        return EngineTask(
            task_id="task_002",
            type="story_theme",
            input={},
            context=context,
        )

    def test_engine_metadata(self, engine):
        """测试引擎元数据。"""
        assert engine.engine_id == "engine.story-theme"
        assert len(engine.dependencies) == 1
        assert "engine.project-positioning" in engine.dependencies

    def test_determine_stage_count(self, engine):
        """测试确定阶段数量。"""
        assert engine._determine_stage_count(500) == 4
        assert engine._determine_stage_count(1000) == 5
        assert engine._determine_stage_count(1500) == 6
        assert engine._determine_stage_count(2000) == 7

    def test_post_process(self, engine):
        """测试后处理逻辑。"""
        import asyncio

        async def _test():
            context = TaskContext(project_id="project_123")
            context.set_previous_result(
                "engine.project-positioning",
                {"data": {"scale": {"total_chapters": 2000}}},
            )
            task = EngineTask(
                task_id="task_003",
                type="story_theme",
                input={},
                context=context,
            )

            parsed = {
                "data": {
                    "theme_set": {
                        "primary": {"name": "逆天改命"},
                        "consistency": {},
                    },
                    "conflict_structure": {},
                    "protagonist_arc": {},
                    "final_boss": {},
                    "progression_stages": [],
                }
            }

            result = await engine.post_process(parsed, task)

            # 检查一致性评分被添加
            assert "score" in result["data"]["theme_set"]["consistency"]

        asyncio.run(_test())


class TestChapterContent:
    """ChapterContent 测试。"""

    def test_create_chapter_content(self):
        """测试创建章节内容。"""
        content = ChapterContent(
            content="这是章节内容",
            chapter_number=1,
            project_id="project_123",
        )

        assert content.content == "这是章节内容"
        assert content.chapter_number == 1
        assert content.project_id == "project_123"

    def test_chapter_content_length(self):
        """测试章节内容长度。"""
        content = ChapterContent(
            content="这是章节内容",
            chapter_number=1,
            project_id="project_123",
        )

        assert len(content) == 6


class TestM13ChapterGenerationEngine:
    """M13 章节生成引擎测试。"""

    @pytest.fixture
    def engine(self, mock_llm_client):
        """创建 M13 引擎实例。"""
        from src.prompts.builder import PromptBuilder

        return M13ChapterGenerationEngine(
            llm_client=mock_llm_client,
            prompt_builder=PromptBuilder(),
        )

    def test_engine_metadata(self, engine):
        """测试引擎元数据。"""
        assert engine.engine_id == "engine.chapter-generation"
        assert engine.default_temperature == 0.8  # 创意类任务温度稍高
        assert engine.default_max_tokens == 8192

    def test_post_process_with_content(self, engine):
        """测试后处理 - 有内容。"""
        import asyncio

        async def _test():
            context = TaskContext(project_id="project_123")
            task = EngineTask(
                task_id="task_013",
                type="chapter_generation",
                input={},
                context=context,
            )

            parsed = {
                "data": {
                    "content": "这是章节内容" * 100,  # 约 700 字
                }
            }

            result = await engine.post_process(parsed, task)

            assert "wordCount" in result["data"]
            assert result["data"]["wordCount"] > 0

        asyncio.run(_test())

    def test_post_process_without_content(self, engine):
        """测试后处理 - 无内容。"""
        import asyncio

        async def _test():
            context = TaskContext(project_id="project_123")
            task = EngineTask(
                task_id="task_014",
                type="chapter_generation",
                input={},
                context=context,
            )

            parsed = {"data": {}}

            result = await engine.post_process(parsed, task)

            # 应该有警告，但不抛出异常
            assert "data" in result

        asyncio.run(_test())


class TestM14QualityReviewEngine:
    """M14 质量审核引擎测试。"""

    @pytest.fixture
    def engine(self, mock_llm_client):
        """创建 M14 引擎实例。"""
        from src.prompts.builder import PromptBuilder

        return M14QualityReviewEngine(
            llm_client=mock_llm_client,
            prompt_builder=PromptBuilder(),
        )

    def test_engine_metadata(self, engine):
        """测试引擎元数据。"""
        assert engine.engine_id == "engine.quality-review"
        assert engine.default_temperature == 0.5  # 审核任务温度降低
        # 质量阈值现在从配置文件读取，作为实例属性
        assert engine.quality_threshold == 0.75
        assert engine.conflict_threshold == 0.01
        assert engine.max_rewrite_count == 3

    def test_generate_decision_reason_all_good(self, engine):
        """测试生成决策原因 - 全部合格。"""
        consistency_result = MagicMock()
        consistency_result.has_critical_conflict = False
        consistency_result.conflict_rate = 0.005
        consistency_result.conflicts = []

        reason = engine._generate_decision_reason(0.8, consistency_result)

        assert "合格" in reason
        assert "通过" in reason

    def test_generate_decision_reason_low_score(self, engine):
        """测试生成决策原因 - 分数低。"""
        consistency_result = MagicMock()
        consistency_result.has_critical_conflict = False
        consistency_result.conflict_rate = 0.005
        consistency_result.conflicts = []

        reason = engine._generate_decision_reason(0.6, consistency_result)

        assert "低于阈值" in reason

    def test_generate_decision_reason_critical_conflict(self, engine):
        """测试生成决策原因 - 有致命冲突。"""
        consistency_result = MagicMock()
        consistency_result.has_critical_conflict = True
        consistency_result.conflict_rate = 0.01
        consistency_result.conflicts = [
            MagicMock(severity=MagicMock(value="critical"))
        ]

        reason = engine._generate_decision_reason(0.8, consistency_result)

        assert "致命冲突" in reason

    def test_generate_decision_reason_high_conflict_rate(self, engine):
        """测试生成决策原因 - 冲突率高。"""
        consistency_result = MagicMock()
        consistency_result.has_critical_conflict = False
        consistency_result.conflict_rate = 0.05
        consistency_result.conflicts = []

        reason = engine._generate_decision_reason(0.8, consistency_result)

        assert "冲突率" in reason
        assert "超过阈值" in reason

    def test_get_known_characters(self, engine):
        """测试获取已知角色。"""
        context = TaskContext(project_id="project_123")
        characters = engine._get_known_characters(context)

        assert isinstance(characters, list)
        assert "主角" in characters  # 默认值

    def test_get_known_items(self, engine):
        """测试获取已知物品。"""
        context = TaskContext(project_id="project_123")
        items = engine._get_known_items(context)

        assert isinstance(items, list)
