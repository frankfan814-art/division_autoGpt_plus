"""
M09 分卷结构引擎单元测试

测试 M09 分卷结构与模块划分生成器的核心功能：
- 分卷划分
- 卷名生成
- 章节分配
- 卷主题设定
"""

import pytest
from unittest.mock import Mock, AsyncMock

from src.engines.planning.m08_m12 import M09VolumeStructureEngine
from src.engines.base import EngineTask, EngineCategory
from src.schemas.planning import M09VolumeStructureOutput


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
        "m08_output": {
            "timeline_events": []
        },
        "m09a_output": {
            "story_arc": []
        }
    }


@pytest.fixture
def sample_llm_response():
    """示例 LLM 响应"""
    return {
        "volumes": [
            {
                "volumeNumber": 1,
                "title": "灵墟洞天篇",
                "chapter_range": [1, 5],
                "theme": "主角在灵墟洞天成长，从废柴到天才",
                "key_events": [
                    "进入灵墟洞天",
                    "获得荒古圣体传承",
                    "洞天大比夺魁"
                ],
                "main_characters": ["主角", "导师", "对手"],
                "foreshadowing_planted": ["主角身世", "神秘绿瓶"]
            },
            {
                "volumeNumber": 2,
                "title": "风云变幻篇",
                "chapter_range": [6, 12],
                "theme": "主角下山历练，踏入更广阔的世界",
                "key_events": [
                    "下山历练",
                    "遇到姜太虚",
                    "结识红颜知己"
                ],
                "main_characters": ["主角", "姜太虚", "红颜"],
                "foreshadowing_planted": ["异域入侵", "大帝传承"]
            },
            {
                "volumeNumber": 3,
                "title": "举教飞升篇",
                "chapter_range": [13, 20],
                "theme": "主角建立势力，对抗强敌",
                "key_events": [
                    "建立天庭",
                    "举教飞升",
                    "终极一战"
                ],
                "main_characters": ["主角", "众弟子", "最终BOSS"],
                "foreshadowing_paid_off": ["主角身世揭晓", "绿瓶秘密"]
            }
        ],
        "volume_count": 3,
        "overall_structure": "三卷结构，分别对应成长、冒险、高潮三个阶段"
    }


class TestM09VolumeStructureEngine:
    """M09 分卷结构引擎测试类"""

    @pytest.fixture
    def engine(self, mock_llm_client):
        """创建引擎实例"""
        return M09VolumeStructureEngine(llm_client=mock_llm_client)

    def test_engine_metadata(self, engine):
        """测试引擎元数据"""
        assert engine.engine_id == "engine.m09-volume-structure"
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

        # 验证分卷结构
        output = M09VolumeStructureOutput(**result.output)
        assert output.volume_count == 3
        assert len(output.volumes) == 3

        # 验证第一卷
        assert output.volumes[0].volume_number == 1
        assert output.volumes[0].title == "灵墟洞天篇"
        assert output.volumes[0].chapter_range == [1, 5]

        # 验证主题
        assert output.volumes[0].theme is not None
        assert len(output.volumes[0].theme) > 10

        # 验证关键事件
        assert len(output.volumes[0].key_events) >= 2

    @pytest.mark.asyncio
    async def test_validate_output_valid(self, engine, sample_llm_response):
        """测试输出验证"""
        engine.validate_output(sample_llm_response)

    def test_validate_output_invalid_empty_volumes(self, engine):
        """测试输出验证 - 分卷列表为空"""
        invalid_output = {
            "volumes": [],
            "volume_count": 0
        }

        with pytest.raises(ValueError):
            engine.validate_output(invalid_output)


@pytest.mark.integration
class TestM09VolumeStructureEngineIntegration:
    """M09 分卷结构引擎集成测试"""

    @pytest.mark.skip(reason="需要真实 LLM API")
    @pytest.mark.asyncio
    async def test_real_llm_execution(self):
        """测试真实 LLM 执行"""
        pass
