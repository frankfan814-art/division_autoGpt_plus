"""
M06 功法法宝引擎单元测试

测试 M06 功法与法宝体系生成器的核心功能：
- 功法分类生成
- 法宝体系设定
- 品级划分设定
- 获取方式设定
"""

import pytest
from unittest.mock import Mock, AsyncMock

from src.engines.foundation.m04_m07 import M06ArtifactsEngine
from src.engines.base import EngineTask, EngineCategory
from src.schemas.engine_output_foundation import M06ArtifactsOutput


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
        "technique_categories": [
            {
                "category": "功法",
                "description": "修炼心法",
                "grades": ["凡级", "灵级", "玄级", "地级", "天级", "帝级"]
            },
            {
                "category": "武技",
                "description": "战斗技能",
                "grades": ["凡级", "灵级", "玄级", "地级", "天级"]
            }
        ],
        "artifact_categories": [
            {
                "category": "武器",
                "types": ["剑", "刀", "枪", "戟", "杖", "鼎"]
            },
            {
                "category": "防具",
                "types": ["甲", "盾", "袍"]
            }
        ],
        "grade_system": {
            "grades": ["凡级", "灵级", "玄级", "地级", "天级", "仙级", "神级", "帝级"],
            "description": "品级越高，威力越大"
        },
        "acquisition_methods": [
            "传承获得",
            "禁地探索",
            "宗门兑换",
            "拍卖购买",
            "击杀夺宝"
        ],
        "special_artifacts": [
            {
                "name": "万物母气鼎",
                "grade": "帝级",
                "description": "太古至尊的传承之鼎",
                "abilities": ["炼丹", "炼器", "镇压敌人"]
            }
        ]
    }


class TestM06ArtifactsEngine:
    """M06 功法法宝引擎测试类"""

    @pytest.fixture
    def engine(self, mock_llm_client):
        """创建引擎实例"""
        return M06ArtifactsEngine(llm_client=mock_llm_client)

    def test_engine_metadata(self, engine):
        """测试引擎元数据"""
        assert engine.engine_id == "engine.m06-artifacts"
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

        # 验证功法分类
        output = M06ArtifactsOutput(**result.output)
        assert len(output.technique_categories) >= 2
        assert output.technique_categories[0].category is not None

        # 验证法宝分类
        assert len(output.artifact_categories) >= 1

        # 验证品级系统
        assert output.grade_system is not None
        assert len(output.grade_system.grades) >= 5

        # 验证获取方式
        assert len(output.acquisition_methods) >= 3

    @pytest.mark.asyncio
    async def test_validate_output_valid(self, engine, sample_llm_response):
        """测试输出验证"""
        engine.validate_output(sample_llm_response)

    def test_validate_output_invalid_missing_categories(self, engine):
        """测试输出验证 - 缺少分类"""
        invalid_output = {
            "technique_categories": [],
            "artifact_categories": [],
            "grade_system": {},
            "acquisition_methods": []
        }

        with pytest.raises(ValueError):
            engine.validate_output(invalid_output)


@pytest.mark.integration
class TestM06ArtifactsEngineIntegration:
    """M06 功法法宝引擎集成测试"""

    @pytest.mark.skip(reason="需要真实 LLM API")
    @pytest.mark.asyncio
    async def test_real_llm_execution(self):
        """测试真实 LLM 执行"""
        pass
