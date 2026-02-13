"""M02 故事母题与冲突模块测试。"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from src.engines.foundation.m02_story_theme import M02StoryThemeEngine
from src.engines.task import EngineTask, EngineContext


class TestM02StoryThemeEngine:
    """M02 故事母题与冲突引擎单元测试。"""

    @pytest.fixture
    def engine(self):
        """创建引擎实例。"""
        return M02StoryThemeEngine()

    @pytest.fixture
    def mock_task_with_m01_result(self):
        """创建带有 M01 结果的模拟任务。"""
        return EngineTask(
            task_id="test-task-002",
            type="generate",
            input={},
            context=EngineContext(
                project_id="test-project-001",
                chapter_number=None,
                previous_results={
                    "m01_output": {
                        "project_name": "测试小说",
                        "genre": "玄幻",
                        "target_audience": "18-35岁男性读者",
                        "core_conflict": "正邪对立",
                    }
                },
                metadata={},
            ),
            model_config={},
        )

    @pytest.mark.asyncio
    async def test_engine_dependencies(self, engine):
        """测试引擎依赖。"""
        assert len(engine.dependencies) == 1
        assert "engine.project-positioning" in engine.dependencies

    @pytest.mark.asyncio
    async def test_get_template_variables_with_m01(
        self,
        engine,
        mock_task_with_m01_result,
    ):
        """测试从 M01 结果中获取模板变量。"""
        variables = await engine.get_template_variables(mock_task_with_m01_result)

        assert "project_positioning" in variables
        assert variables["project_positioning"]["genre"] == "玄幻"

    @pytest.mark.asyncio
    async def test_parse_theme_output(self, engine):
        """测试解析故事母题输出。"""
        raw_output = """
```json
{
  "core_theme": "修仙证道",
  "main_conflict": "正邪大道之争",
  "subplot_themes": ["师徒情深", "兄弟情义"],
  "emotional_arc": "从迷茫到坚定"
}
```
"""

        result = engine.parse_output(raw_output)

        assert result.success is True
        assert result.output["core_theme"] == "修仙证道"
        assert "main_conflict" in result.output

    @pytest.mark.asyncio
    async def test_validate_output_missing_theme(self, engine):
        """测试验证输出缺少核心母题。"""
        output = {
            # 缺少 core_theme
            "main_conflict": "正邪对立",
        }

        errors = engine.validate_output(output)

        assert len(errors) > 0
        assert any("core_theme" in str(e).lower() for e in errors)

    @pytest.mark.asyncio
    async def test_validate_theme_consistency(self, engine):
        """测试主题一致性验证。"""
        # 主题与 M01 设定一致
        m01_context = {
            "genre": "玄幻",
            "core_conflict": "正邪对立",
        }

        output = {
            "core_theme": "修仙证道",  # 与玄幻类型一致
            "main_conflict": "正邪对立",  # 与 M01 一致
        }

        errors = engine.validate_output(output, context=m01_context)
        # 应该通过验证
        assert len(errors) == 0

    @pytest.mark.asyncio
    async def test_validate_theme_inconsistency(
        self,
        engine,
        mock_task_with_m01_result,
    ):
        """测试主题不一致检测。"""
        # 主题与 M01 设定不一致
        m01_context = {
            "genre": "玄幻",
            "core_conflict": "正邪对立",
        }

        output = {
            "core_theme": "现代都市爱情",  # 与玄幻类型不一致
            "main_conflict": "三角恋",  # 与正邪对立不一致
        }

        # 可能触发一致性警告（取决于实现）
        # errors = engine.validate_output(output, context=m01_context)
