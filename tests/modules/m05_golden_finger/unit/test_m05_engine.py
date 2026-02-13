"""
M05 金手指系统引擎单元测试

测试 M05 金手指系统生成器的核心功能：
- 金手指类型生成
- 获得方式设定
- 成长路径设定
- 限制条件设定
"""

import pytest
from unittest.mock import Mock, AsyncMock

from src.engines.foundation.m04_m07 import M05GoldenFingerEngine
from src.engines.base import EngineTask, EngineCategory
from src.schemas.engine_output_foundation import M05GoldenFingerOutput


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
            "project_type": "玄幻修仙"
        },
        "m02_output": {
            "core_conflict": "正邪大战"
        },
        "m04_output": {
            "realms": [
                {"level": 1, "name": "炼气期"}
            ]
        }
    }


@pytest.fixture
def sample_llm_response():
    """示例 LLM 响应"""
    return {
        "golden_finger_type": "神秘法宝",
        "name": "神秘小绿瓶",
        "description": "能够催熟灵药的神秘绿瓶",
        "acquisition_method": "在禁地中偶然获得",
        "abilities": [
            {
                "name": "催熟灵药",
                "description": "可以加快灵药生长速度",
                "growth_stages": [
                    {"stage": 1, "ability": "加速2倍"},
                    {"stage": 2, "ability": "加速5倍"}
                ]
            }
        ],
        "limitations": [
            "需要消耗灵液",
            "无法催活死物"
        ],
        "mystery_background": "与上古文明有关"
    }


class TestM05GoldenFingerEngine:
    """M05 金手指系统引擎测试类"""

    @pytest.fixture
    def engine(self, mock_llm_client):
        """创建引擎实例"""
        return M05GoldenFingerEngine(llm_client=mock_llm_client)

    def test_engine_metadata(self, engine):
        """测试引擎元数据"""
        assert engine.engine_id == "engine.m05-golden-finger"
        assert engine.category == EngineCategory.FOUNDATION

    @pytest.mark.asyncio
    async def test_execute_success(self, engine, sample_engine_input, sample_llm_response):
        """测试成功执行引擎"""
        engine.llm_client.call.return_value = sample_llm_response

        task = EngineTask(
            task_id="test-task-123",
            engine_id=engine.engine_id,
            input_data=sample_engine_input
        )

        result = await engine.execute(task)

        assert result.status == "success"
        assert result.output is not None

        # 验证金手指类型
        output = M05GoldenFingerOutput(**result.output)
        assert output.golden_finger_type is not None
        assert output.name is not None
        assert len(output.description) > 20

        # 验证能力列表
        assert len(output.abilities) > 0
        assert output.abilities[0].name is not None

        # 验证限制条件
        assert len(output.limitations) > 0

    @pytest.mark.asyncio
    async def test_validate_output_valid(self, engine, sample_llm_response):
        """测试输出验证"""
        engine.validate_output(sample_llm_response)

    def test_validate_output_invalid_missing_abilities(self, engine):
        """测试输出验证 - 缺少能力列表"""
        invalid_output = {
            "golden_finger_type": "神秘法宝",
            "name": "测试",
            # 缺少 abilities
        }

        with pytest.raises(ValueError):
            engine.validate_output(invalid_output)


@pytest.mark.integration
class TestM05GoldenFingerEngineIntegration:
    """M05 金手指系统引擎集成测试"""

    @pytest.mark.skip(reason="需要真实 LLM API")
    @pytest.mark.asyncio
    async def test_real_llm_execution(self):
        """测试真实 LLM 执行"""
        pass
