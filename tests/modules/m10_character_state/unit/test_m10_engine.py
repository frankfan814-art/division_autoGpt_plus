"""
M10 人物状态机引擎单元测试

测试 M10 人物状态机生成器的核心功能：
- 角色状态定义
- 状态转换规则
- 初始状态设定
- 成长路径规划
"""

import pytest
from unittest.mock import Mock, AsyncMock

from src.engines.planning.m08_m12 import M10CharacterStateEngine
from src.engines.base import EngineTask, EngineCategory
from src.schemas.planning import M10CharacterStateOutput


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
                {"level": 1, "name": "炼气期"},
                {"level": 2, "name": "筑基期"}
            ]
        },
        "m09a_output": {
            "main_character": {
                "name": "叶凡",
                "role": "protagonist"
            }
        }
    }


@pytest.fixture
def sample_llm_response():
    """示例 LLM 响应"""
    return {
        "character_states": [
            {
                "characterId": "char-001",
                "characterName": "叶凡",
                "role": "protagonist",
                "initial_state": {
                    "cultivation_level": "炼气期初期",
                    "age": 16,
                    "location": "灵墟洞天",
                    "status": "修行中",
                    "relationships": [
                        {"target": "导师", "type": "师徒", "strength": "strong"}
                    ],
                    "possessions": [
                        {"name": "神秘绿瓶", "type": "金手指"}
                    ]
                },
                "state_transitions": [
                    {
                        "trigger_chapter": 3,
                        "new_state": {
                            "cultivation_level": "炼气期中期",
                            "status": "出师历练"
                        },
                        "reason": "修炼有成，获得出师许可"
                    },
                    {
                        "trigger_chapter": 10,
                        "new_state": {
                            "cultivation_level": "筑基期初期",
                            "location": "东荒"
                        },
                        "reason": "历练归来，突破境界"
                    }
                ],
                "growth_path": {
                    "final_cultivation": "红尘仙",
                    "key_milestones": [
                        {"chapter": 1, "achievement": "开始修行"},
                        {"chapter": 5, "achievement": "洞天大比第一"},
                        {"chapter": 20, "achievement": "飞升成仙"}
                    ]
                }
            }
        ],
        "state_validation_rules": {
            "cultivation_order": "strict",  # 境界必须按顺序提升
            "age_progression": "natural",  # 年龄自然增长
            "relationship_changes": "gradual"  # 关系变化渐进
        }
    }


class TestM10CharacterStateEngine:
    """M10 人物状态机引擎测试类"""

    @pytest.fixture
    def engine(self, mock_llm_client):
        """创建引擎实例"""
        return M10CharacterStateEngine(llm_client=mock_llm_client)

    def test_engine_metadata(self, engine):
        """测试引擎元数据"""
        assert engine.engine_id == "engine.m10-character-state"
        assert engine.category == EngineCategory.PLANNING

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

        # 验证角色状态
        output = M10CharacterStateOutput(**result.output)
        assert len(output.character_states) >= 1

        # 验证主角状态
        protagonist = output.character_states[0]
        assert protagonist.character_name == "叶凡"
        assert protagonist.role == "protagonist"

        # 验证初始状态
        assert protagonist.initial_state.cultivation_level == "炼气期初期"
        assert protagonist.initial_state.age == 16

        # 验证状态转换
        assert len(protagonist.state_transitions) >= 2
        assert protagonist.state_transitions[0].trigger_chapter == 3

        # 验证成长路径
        assert protagonist.growth_path is not None
        assert protagonist.growth_path.final_cultivation == "红尘仙"

    @pytest.mark.asyncio
    async def test_validate_output_valid(self, engine, sample_llm_response):
        """测试输出验证"""
        engine.validate_output(sample_llm_response)

    def test_validate_output_invalid_missing_transitions(self, engine):
        """测试输出验证 - 缺少状态转换"""
        invalid_output = {
            "character_states": [
                {
                    "characterName": "测试",
                    "initial_state": {},
                    # 缺少 state_transitions
                }
            ]
        }

        with pytest.raises(ValueError):
            engine.validate_output(invalid_output)


@pytest.mark.integration
class TestM10CharacterStateEngineIntegration:
    """M10 人物状态机引擎集成测试"""

    @pytest.mark.skip(reason="需要真实 LLM API")
    @pytest.mark.asyncio
    async def test_real_llm_execution(self):
        """测试真实 LLM 执行"""
        pass
