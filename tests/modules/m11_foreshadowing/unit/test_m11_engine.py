"""
M11 伏笔系统引擎单元测试

测试 M11 伏笔埋设与回收系统的核心功能：
- 伏笔生成
- 伏笔分类
- 埋设章节规划
- 回收章节规划
"""

import pytest
from unittest.mock import Mock, AsyncMock

from src.engines.planning.m08_m12 import M11ForeshadowingEngine
from src.engines.base import EngineTask, EngineCategory
from src.schemas.planning import M11ForeshadowingOutput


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
        "targetChapters": 20,
        "m02_output": {
            "core_conflict": "正邪大战，主角身世之谜"
        },
        "m09a_output": {
            "story_arc": []
        }
    }


@pytest.fixture
def sample_llm_response():
    """示例 LLM 响应"""
    return {
        "foreshadowing_items": [
            {
                "foreshadowingId": "foreshadow-001",
                "type": "身世",
                "content": "主角的真实身份是荒古圣体拥有者",
                "importance": "high",
                "planted_chapter": 1,
                "planting_method": "通过长辈对话暗示",
                "payoff_chapter": 15,
                "payoff_method": "完全揭示身份，引发各方势力争夺",
                "status": "planted",
                "related_characters": ["主角", "神秘长辈"]
            },
            {
                "foreshadowingId": "foreshadow-002",
                "type": "能力",
                "content": "神秘绿瓶的真正来历",
                "importance": "high",
                "planted_chapter": 2,
                "planting_method": "主角获得绿瓶，对其用途产生疑问",
                "payoff_chapter": 18,
                "payoff_method": "揭示绿瓶是仙器碎片，与上古文明有关",
                "status": "planted",
                "related_characters": ["主角"]
            },
            {
                "foreshadowingId": "foreshadow-003",
                "type": "关系",
                "content": "红颜知己的身世与主角有关",
                "importance": "medium",
                "planted_chapter": 5,
                "planting_method": "初次见面时的异常反应",
                "payoff_chapter": 12,
                "payoff_method": "揭示两人是青梅竹马",
                "status": "planted",
                "related_characters": ["主角", "红颜知己"]
            },
            {
                "foreshadowingId": "foreshadow-004",
                "type": "宝物",
                "content": "异域的入侵计划",
                "importance": "high",
                "planted_chapter": 8,
                "planting_method": "通过反派密信透露",
                "payoff_chapter": 19,
                "payoff_method": "异域大举入侵，引发最终大战",
                "status": "planted",
                "related_characters": ["反派", "异域强者"]
            },
            {
                "foreshadowingId": "foreshadow-005",
                "type": "身世",
                "content": "导师的真实身份",
                "importance": "medium",
                "planted_chapter": 3,
                "planting_method": "导师展现出的不凡实力",
                "payoff_chapter": 10,
                "payoff_method": "揭示导师是大能转世",
                "status": "planted",
                "related_characters": ["主角", "导师"]
            }
        ],
        "foreshadowing_stats": {
            "total_count": 5,
            "by_type": {
                "身世": 2,
                "能力": 1,
                "关系": 1,
                "宝物": 1
            },
            "by_importance": {
                "high": 3,
                "medium": 2
            },
            "distribution": {
                "early": 3,  # 1-5章
                "middle": 2,  # 6-15章
                "late": 0     # 16-20章
            }
        },
        "payoff_schedule": [
            {"chapter": 10, "foreshadowing_count": 1},
            {"chapter": 12, "foreshadowing_count": 1},
            {"chapter": 15, "foreshadowing_count": 1},
            {"chapter": 18, "foreshadowing_count": 1},
            {"chapter": 19, "foreshadowing_count": 1}
        ]
    }


class TestM11ForeshadowingEngine:
    """M11 伏笔系统引擎测试类"""

    @pytest.fixture
    def engine(self, mock_llm_client):
        """创建引擎实例"""
        return M11ForeshadowingEngine(llm_client=mock_llm_client)

    def test_engine_metadata(self, engine):
        """测试引擎元数据"""
        assert engine.engine_id == "engine.m11-foreshadowing"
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

        # 验证伏笔列表
        output = M11ForeshadowingOutput(**result.output)
        assert len(output.foreshadowing_items) >= 5

        # 验证第一个伏笔
        first_foreshadow = output.foreshadowing_items[0]
        assert first_foreshadow.type == "身世"
        assert first_foreshadow.planted_chapter == 1
        assert first_foreshadow.payoff_chapter == 15
        assert first_foreshadow.status == "planted"

        # 验证埋设方法
        assert first_foreshadow.planting_method is not None
        assert len(first_foreshadow.planting_method) > 5

        # 验证回收方法
        assert first_foreshadow.payoff_method is not None

        # 验证统计信息
        assert output.foreshadowing_stats.total_count == 5
        assert output.foreshadowing_stats.by_type["身世"] == 2

        # 验证回收计划
        assert len(output.payoff_schedule) >= 3

    @pytest.mark.asyncio
    async def test_validate_output_valid(self, engine, sample_llm_response):
        """测试输出验证"""
        engine.validate_output(sample_llm_response)

    def test_validate_output_invalid_missing_payoff(self, engine):
        """测试输出验证 - 缺少回收章节"""
        invalid_foreshadow = {
            "foreshadowingId": "test",
            "type": "身世",
            "content": "测试",
            "planted_chapter": 1,
            # 缺少 payoff_chapter
        }

        invalid_output = {
            "foreshadowing_items": [invalid_foreshadow],
            "foreshadowing_stats": {}
        }

        with pytest.raises(ValueError):
            engine.validate_output(invalid_output)

    def test_validate_output_invalid_chapter_order(self, engine):
        """测试输出验证 - 回收章节在埋设章节之前"""
        invalid_foreshadow = {
            "foreshadowingId": "test",
            "type": "身世",
            "content": "测试",
            "planted_chapter": 10,
            "payoff_chapter": 5  # 回收在埋设之前
        }

        invalid_output = {
            "foreshadowing_items": [invalid_foreshadow],
            "foreshadowing_stats": {}
        }

        with pytest.raises(ValueError):
            engine.validate_output(invalid_output)


@pytest.mark.integration
class TestM11ForeshadowingEngineIntegration:
    """M11 伏笔系统引擎集成测试"""

    @pytest.mark.skip(reason="需要真实 LLM API")
    @pytest.mark.asyncio
    async def test_real_llm_execution(self):
        """测试真实 LLM 执行"""
        pass
