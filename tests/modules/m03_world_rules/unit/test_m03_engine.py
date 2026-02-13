"""
M03 世界观规则引擎单元测试

测试 M03 世界观底层规则生成器的核心功能：
- 世界背景设定生成
- 物理法则/魔法体系设定
- 地理环境设定
- 社会结构设定
"""

import pytest
from unittest.mock import Mock, AsyncMock, patch

from src.engines.foundation.m03_world_rules import M03WorldRulesEngine
from src.engines.base import EngineTask, EngineCategory
from src.schemas.engine_output_foundation import M03WorldViewOutput


@pytest.fixture
def mock_llm_client():
    """模拟 LLM 客户端"""
    client = Mock()
    client.call = AsyncMock()
    return client


@pytest.fixture
def sample_engine_input():
    """示例引擎输入"""
    return {
        "projectId": "test-project-123",
        "project_name": "测试修仙小说",
        "m01_output": {
            "project_type": "玄幻修仙",
            "target_readers": "15-25岁男性",
            "core_elements": ["修仙", "法宝", "宗门"]
        },
        "m02_output": {
            "core_conflict": "正邪大战，主角身世之谜",
            "theme": "逆天改命",
            "tone": "热血"
        }
    }


@pytest.fixture
def sample_llm_response():
    """示例 LLM 响应"""
    return {
        "world_background": "太古时期，天地灵气充裕，修仙文明繁荣...",
        "magic_system": {
            "name": "灵气修炼体系",
            "source": "天地灵气",
            "levels": [
                {"level": "炼气期", "description": "引气入体"},
                {"level": "筑基期", "description": "筑基道成"}
            ]
        },
        "geography": {
            "continents": ["东荒", "南疆", "西漠", "北原", "中州"],
            "special_locations": [
                {"name": "荒古禁地", "description": "神秘禁地"}
            ]
        },
        "social_structure": {
            "powers": ["宗门", "世家", "皇朝"],
            "power_levels": ["一洞天", "二洞天", "三洞天"]
        }
    }


class TestM03WorldRulesEngine:
    """M03 世界观规则引擎测试类"""

    @pytest.fixture
    def engine(self, mock_llm_client):
        """创建引擎实例"""
        return M03WorldRulesEngine(llm_client=mock_llm_client)

    def test_engine_metadata(self, engine):
        """测试引擎元数据"""
        assert engine.engine_id == "engine.m03-world-rules"
        assert engine.engine_name == "世界观底层规则生成器"
        assert engine.category == EngineCategory.FOUNDATION
        assert engine.template_name == "foundation/m03_world_rules.jinja2"

    def test_engine_dependencies(self, engine):
        """测试引擎依赖"""
        assert engine.dependencies == ["engine.m01-project-position", "engine.m02-story-theme"]

    @pytest.mark.asyncio
    async def test_execute_success(self, engine, sample_engine_input, sample_llm_response):
        """测试成功执行引擎"""
        # Mock LLM 响应
        engine.llm_client.call.return_value = sample_llm_response

        # 创建任务
        task = EngineTask(
            task_id="test-task-123",
            engine_id=engine.engine_id,
            input_data=sample_engine_input
        )

        # 执行引擎
        result = await engine.execute(task)

        # 验证结果
        assert result.status == "success"
        assert result.output is not None

        # 验证输出结构
        output = M03WorldViewOutput(**result.output)
        assert output.world_background is not None
        assert len(output.world_background) > 50

        # 验证魔法体系
        assert output.magic_system is not None
        assert output.magic_system.name is not None
        assert len(output.magic_system.levels) > 0

        # 验证地理环境
        assert output.geography is not None
        assert len(output.geography.continents) > 0

        # 验证社会结构
        assert output.social_structure is not None
        assert len(output.social_structure.powers) > 0

        # 验证 LLM 被调用
        engine.llm_client.call.assert_called_once()

    @pytest.mark.asyncio
    async def test_execute_with_invalid_input(self, engine):
        """测试无效输入"""
        task = EngineTask(
            task_id="test-task-123",
            engine_id=engine.engine_id,
            input_data={}  # 缺少必要字段
        )

        with pytest.raises(ValueError):
            await engine.execute(task)

    @pytest.mark.asyncio
    async def test_execute_with_llm_error(self, engine, sample_engine_input):
        """测试 LLM 错误处理"""
        # Mock LLM 抛出异常
        engine.llm_client.call.side_effect = Exception("LLM API error")

        task = EngineTask(
            task_id="test-task-123",
            engine_id=engine.engine_id,
            input_data=sample_engine_input
        )

        result = await engine.execute(task)

        # 验证错误处理
        assert result.status == "failed"
        assert "LLM API error" in result.error_message

    def test_validate_output_valid(self, engine, sample_llm_response):
        """测试输出验证 - 有效输出"""
        # 应该不抛出异常
        engine.validate_output(sample_llm_response)

    def test_validate_output_invalid_missing_field(self, engine):
        """测试输出验证 - 缺少必要字段"""
        invalid_output = {
            "world_background": "测试",
            # 缺少 magic_system
        }

        with pytest.raises(ValueError):
            engine.validate_output(invalid_output)

    def test_validate_output_invalid_empty_background(self, engine):
        """测试输出验证 - 世界背景为空"""
        invalid_output = {
            "world_background": "",  # 空字符串
            "magic_system": {},
            "geography": {},
            "social_structure": {}
        }

        with pytest.raises(ValueError):
            engine.validate_output(invalid_output)

    @pytest.mark.asyncio
    async def test_get_template_variables(self, engine, sample_engine_input):
        """测试获取模板变量"""
        task = EngineTask(
            task_id="test-task-123",
            engine_id=engine.engine_id,
            input_data=sample_engine_input
        )

        variables = await engine.get_template_variables(task)

        # 验证变量包含必要字段
        assert "project_name" in variables
        assert "m01_output" in variables
        assert "m02_output" in variables
        assert variables["project_name"] == "测试修仙小说"


@pytest.mark.integration
class TestM03WorldRulesEngineIntegration:
    """M03 世界观规则引擎集成测试（需要真实 LLM）"""

    @pytest.mark.skip(reason="需要真实 LLM API，仅在集成测试环境中运行")
    @pytest.mark.asyncio
    async def test_real_llm_execution(self):
        """测试真实 LLM 执行"""
        from src.services.llm_client import LLMClient

        llm_client = LLMClient()
        engine = M03WorldRulesEngine(llm_client=llm_client)

        task = EngineTask(
            task_id="integration-test-123",
            engine_id=engine.engine_id,
            input_data={
                "projectId": "integration-test-project",
                "project_name": "集成测试修仙小说",
                "m01_output": {
                    "project_type": "玄幻修仙",
                    "target_readers": "15-25岁男性"
                },
                "m02_output": {
                    "core_conflict": "正邪大战",
                    "theme": "逆天改命"
                }
            }
        )

        result = await engine.execute(task)

        assert result.status == "success"
        assert result.output is not None
