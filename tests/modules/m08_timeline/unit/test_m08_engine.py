"""
M08 时间轴引擎单元测试

测试 M08 主线时间轴生成器的核心功能：
- 时间线事件生成
- 事件排序
- 事件关联章节
- 主线事件识别
"""

import pytest
from unittest.mock import Mock, AsyncMock

from src.engines.planning.m08_m12 import M08TimelineEngine
from src.engines.base import EngineTask, EngineCategory
from src.schemas.planning import M08TimelineOutput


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
            "core_conflict": "正邪大战"
        },
        "m09a_output": {
            "story_arc": [
                {"phase": "开端", "chapter_range": [1, 3]},
                {"phase": "发展", "chapter_range": [4, 15]},
                {"phase": "高潮", "chapter_range": [16, 18]},
                {"phase": "结局", "chapter_range": [19, 20]}
            ]
        }
    }


@pytest.fixture
def sample_llm_response():
    """示例 LLM 响应"""
    return {
        "timeline_events": [
            {
                "event_id": "event-001",
                "timestamp": "第一章",
                "description": "主角出生，展现出荒古圣体的特征",
                "importance": "high",
                "related_chapters": [1],
                "characters_involved": ["主角"],
                "impact": "为主角后续的成长埋下伏笔"
            },
            {
                "event_id": "event-002",
                "timestamp": "第三章",
                "description": "主角进入灵墟洞天，开始修行之路",
                "importance": "high",
                "related_chapters": [3],
                "characters_involved": ["主角", "导师"],
                "impact": "正式开启修仙之路"
            },
            {
                "event_id": "event-003",
                "timestamp": "第十章",
                "description": "主角初次下山历练，遇到妖兽",
                "importance": "medium",
                "related_chapters": [10],
                "characters_involved": ["主角", "妖兽"],
                "impact": "主角第一次实战"
            }
        ],
        "main_plot_points": [
            "第一章：主角出生",
            "第三章：开始修行",
            "第十章：初次历练"
        ]
    }


class TestM08TimelineEngine:
    """M08 时间轴引擎测试类"""

    @pytest.fixture
    def engine(self, mock_llm_client):
        """创建引擎实例"""
        return M08TimelineEngine(llm_client=mock_llm_client)

    def test_engine_metadata(self, engine):
        """测试引擎元数据"""
        assert engine.engine_id == "engine.m08-timeline"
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

        # 验证时间线事件
        output = M08TimelineOutput(**result.output)
        assert len(output.timeline_events) >= 3
        assert output.timeline_events[0].event_id is not None
        assert output.timeline_events[0].description is not None

        # 验证重要性标记
        assert output.timeline_events[0].importance in ["high", "medium", "low"]

        # 验证关联章节
        assert len(output.timeline_events[0].related_chapters) > 0

    @pytest.mark.asyncio
    async def test_validate_output_valid(self, engine, sample_llm_response):
        """测试输出验证"""
        engine.validate_output(sample_llm_response)

    def test_validate_output_invalid_empty_events(self, engine):
        """测试输出验证 - 事件列表为空"""
        invalid_output = {
            "timeline_events": [],
            "main_plot_points": []
        }

        with pytest.raises(ValueError):
            engine.validate_output(invalid_output)


@pytest.mark.integration
class TestM08TimelineEngineIntegration:
    """M08 时间轴引擎集成测试"""

    @pytest.mark.skip(reason="需要真实 LLM API")
    @pytest.mark.asyncio
    async def test_real_llm_execution(self):
        """测试真实 LLM 执行"""
        pass
