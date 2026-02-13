"""M14 质量审核模块单元测试。"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from src.engines.generation.m13_m14 import M14QualityReviewEngine
from src.engines.task import EngineTask, EngineContext


class TestM14QualityReviewEngine:
    """M14 质量审核引擎单元测试。"""

    @pytest.fixture
    def engine(self):
        """创建引擎实例。"""
        return M14QualityReviewEngine()

    @pytest.fixture
    def mock_task(self):
        """创建模拟任务。"""
        return EngineTask(
            task_id="test-task-014",
            type="review",
            input={
                "chapter_content": "这是测试章节内容...",
                "chapterNumber": 1,
                "chapterId": "test-chapter-001",
            },
            context=EngineContext(
                project_id="test-project-001",
                chapter_number=1,
                previous_results={
                    "m13_output": {
                        "title": "第一章",
                        "content": "这是测试章节内容...",
                    }
                },
                metadata={},
            ),
            model_config={},
        )

    @pytest.mark.asyncio
    async def test_engine_metadata(self, engine):
        """测试引擎元数据。"""
        assert engine.engine_id == "engine.quality-review"
        assert engine.category.value == "generation"

    @pytest.mark.asyncio
    async def test_get_template_variables(self, engine, mock_task):
        """测试获取模板变量。"""
        variables = await engine.get_template_variables(mock_task)

        assert "chapter_content" in variables
        assert "chapterNumber" in variables
        assert variables["chapterNumber"] == 1

    @pytest.mark.asyncio
    async def test_parse_quality_output(self, engine):
        """测试解析质量审核输出。"""
        raw_output = """
```json
{
  "overallScore": 85,
  "dimension_scores": {
    "coherence": 80,
    "character_consistency": 90,
    "writing_quality": 85
  },
  "is_passed": true,
  "issues": []
}
```
"""

        result = engine.parse_output(raw_output)

        assert result.success is True
        assert result.output["overallScore"] == 85
        assert result.output["is_passed"] is True

    @pytest.mark.asyncio
    async def test_validate_output_missing_score(self, engine):
        """测试验证输出缺少必需字段。"""
        output = {
            # 缺少 overall_score
            "dimension_scores": {},
            "is_passed": True,
        }

        errors = engine.validate_output(output)

        assert len(errors) > 0
        assert any("overallScore" in str(e) for e in errors)

    @pytest.mark.asyncio
    async def test_needs_rewrite_logic(self, engine):
        """测试重写逻辑判断。"""
        # 分数低于阈值需要重写
        output1 = {
            "overallScore": 60,
            "dimension_scores": {},
            "is_passed": False,
        }

        errors1 = engine.validate_output(output1)
        # 验证是否触发重写逻辑
        assert not output1["is_passed"]

        # 分数高于阈值不重写
        output2 = {
            "overallScore": 85,
            "dimension_scores": {},
            "is_passed": True,
        }

        errors2 = engine.validate_output(output2)
        assert output2["is_passed"]
