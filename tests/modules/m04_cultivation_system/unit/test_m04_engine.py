"""
M04 修炼体系引擎单元测试

测试 M04 修炼体系生成器的核心功能：
- 境界划分生成
- 突破条件设定
- 功法体系设定
- 资源体系设定
"""

import pytest
from unittest.mock import Mock, AsyncMock

from src.engines.foundation.m04_m07 import M04CultivationSystemEngine
from src.engines.base import EngineTask, EngineCategory
from src.schemas.engine_output_foundation import M04CultivationSystemOutput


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
        "m03_output": {
            "magic_system": {
                "name": "灵气修炼体系",
                "source": "天地灵气"
            }
        }
    }


@pytest.fixture
def sample_llm_response():
    """示例 LLM 响应"""
    return {
        "realms": [
            {
                "level": 1,
                "name": "炼气期",
                "stages": ["初期", "中期", "后期", "圆满"],
                "breakthrough_condition": "吸纳天地灵气，压缩成气旋"
            },
            {
                "level": 2,
                "name": "筑基期",
                "stages": ["初期", "中期", "后期", "圆满"],
                "breakthrough_condition": "气旋化为液态，筑成道基"
            }
        ],
        "techniques": [
            {
                "category": "功法",
                "examples": [
                    {"name": "吞天魔功", "grade": "帝级", "description": "可吞噬万物"}
                ]
            }
        ],
        "resources": [
            {"name": "灵石", "description": "蕴含灵气的石头"},
            {"name": "丹药", "description": "辅助修行的药物"}
        ],
        "special_features": [
            "渡劫飞升",
            "天劫压制"
        ]
    }


class TestM04CultivationSystemEngine:
    """M04 修炼体系引擎测试类"""

    @pytest.fixture
    def engine(self, mock_llm_client):
        """创建引擎实例"""
        return M04CultivationSystemEngine(llm_client=mock_llm_client)

    def test_engine_metadata(self, engine):
        """测试引擎元数据"""
        assert engine.engine_id == "engine.m04-cultivation-system"
        assert engine.category == EngineCategory.FOUNDATION

    def test_engine_dependencies(self, engine):
        """测试引擎依赖"""
        assert "engine.m03-world-rules" in engine.dependencies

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

        # 验证境界划分
        output = M04CultivationSystemOutput(**result.output)
        assert len(output.realms) >= 2
        assert output.realms[0].name == "炼气期"
        assert len(output.realms[0].stages) == 4

        # 验证功法体系
        assert len(output.techniques) > 0

        # 验证资源体系
        assert len(output.resources) > 0

    @pytest.mark.asyncio
    async def test_validate_output_valid(self, engine, sample_llm_response):
        """测试输出验证"""
        # 应该不抛出异常
        engine.validate_output(sample_llm_response)

    def test_validate_output_invalid_empty_realms(self, engine):
        """测试输出验证 - 境界列表为空"""
        invalid_output = {
            "realms": [],  # 空列表
            "techniques": [],
            "resources": []
        }

        with pytest.raises(ValueError):
            engine.validate_output(invalid_output)


@pytest.mark.integration
class TestM04CultivationSystemEngineIntegration:
    """M04 修炼体系引擎集成测试"""

    @pytest.mark.skip(reason="需要真实 LLM API")
    @pytest.mark.asyncio
    async def test_real_llm_execution(self):
        """测试真实 LLM 执行"""
        pass
