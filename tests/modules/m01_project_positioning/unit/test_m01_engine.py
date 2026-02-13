"""M01 引擎单元测试。"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from src.engines.foundation.m01_project_positioning import M01ProjectPositioningEngine
from src.engines.task import EngineTask, EngineContext


class TestM01ProjectPositioningEngine:
    """M01 引擎单元测试。"""

    @pytest.fixture
    def engine(self):
        """创建引擎实例。"""
        return M01ProjectPositioningEngine()

    @pytest.fixture
    def mock_task(self):
        """创建模拟任务。"""
        return EngineTask(
            task_id="test-task-001",
            type="generate",
            input={
                "project_name": "测试小说",
                "genre": "玄幻",
                "target_length": 2000000,
            },
            context=EngineContext(
                project_id="test-project-001",
                chapter_number=None,
                previous_results={},
                metadata={},
            ),
            model_config={},
        )

    @pytest.mark.asyncio
    async def test_engine_metadata(self, engine):
        """测试引擎元数据。"""
        assert engine.engine_id == "engine.project-positioning"
        assert engine.engine_name == "M01 项目定位与约束定义"
        assert engine.category.value == "foundation"
        assert len(engine.dependencies) == 0

    @pytest.mark.asyncio
    async def test_get_template_variables(self, engine, mock_task):
        """测试获取模板变量。"""
        variables = await engine.get_template_variables(mock_task)

        assert "project_name" in variables
        assert variables["project_name"] == "测试小说"
        assert "genre" in variables
        assert variables["genre"] == "玄幻"

    @pytest.mark.asyncio
    async def test_parse_output_success(self, engine):
        """测试解析成功输出。"""
        raw_output = """
```json
{
  "targetAudience": "18-35岁男性读者",
  "coreAppeal": "修炼升级爽感",
  "innovationPoints": ["独特修炼体系", "新颖世界观"]
}
```
"""

        result = engine.parse_output(raw_output)

        assert result.success is True
        assert "targetAudience" in result.output
        assert result.output["targetAudience"] == "18-35岁男性读者"

    @pytest.mark.asyncio
    async def test_parse_output_invalid_json(self, engine):
        """测试解析无效 JSON。"""
        raw_output = "这不是有效的 JSON 输出"

        result = engine.parse_output(raw_output)

        assert result.success is False
        assert "JSON 解析失败" in result.error

    @pytest.mark.asyncio
    async def test_validate_output_missing_required_field(self, engine):
        """测试验证输出缺少必需字段。"""
        output = {
            # 缺少 targetAudience
            "coreAppeal": "修炼升级爽感",
        }

        errors = engine.validate_output(output)

        assert len(errors) > 0
        assert any("targetAudience" in str(e) for e in errors)

    @pytest.mark.asyncio
    async def test_execute_with_mock_llm(self, engine, mock_task):
        """测试使用模拟 LLM 执行引擎。"""
        mock_llm_response = """
```json
{
  "targetAudience": "18-35岁男性读者",
  "coreAppeal": "修炼升级爽感",
  "innovationPoints": ["独特修炼体系", "新颖世界观"],
  "constraints": ["主角不能轻易死亡", "战力体系需要自洽"]
}
```
"""

        with patch(
            "src.services.llm_client.LLMClient.generate"
        ) as mock_generate:
            mock_generate.return_value = mock_llm_response

            result = await engine.execute(mock_task)

            assert result.success is True
            assert "targetAudience" in result.output
            assert result.metrics["input_tokens"] > 0
