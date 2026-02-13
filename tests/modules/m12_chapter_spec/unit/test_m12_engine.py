"""
M12 章节规格引擎单元测试

测试 M12 章节生成规格定义引擎的核心功能：
- 章节规格生成
- 章节概要编写
- 出场角色规划
- 预计冲突设定
- 伏笔关联标记
"""

import pytest
from unittest.mock import Mock, AsyncMock

from src.engines.planning.m08_m12 import M12ChapterSpecEngine
from src.engines.base import EngineTask, EngineCategory
from src.schemas.planning import M12ChapterSpecOutput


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
        "m09_output": {
            "volumes": []
        },
        "m09a_output": {
            "story_arc": []
        },
        "m10_output": {
            "character_states": []
        },
        "m11_output": {
            "foreshadowing_items": []
        }
    }


@pytest.fixture
def sample_llm_response():
    """示例 LLM 响应"""
    return {
        "chapter_specs": [
            {
                "chapterNumber": 1,
                "title": "荒古圣体",
                "estimated_word_count": 3000,
                "plot_summary": "叶凡出生在荒古禁地边缘的小村庄，从小展现出不凡的天赋。六岁那年，一位路过的修仙者发现他拥有罕见的荒古圣体，将他带入灵墟洞天修行。",
                "scene_settings": [
                    {"location": "小村庄", "time": "白天", "atmosphere": "宁静"},
                    {"location": "灵墟洞天", "time": "傍晚", "atmosphere": "庄严"}
                ],
                "characters_appearing": [
                    {"name": "叶凡", "role": "protagonist", "importance": "high"},
                    {"name": "修仙者", "role": "mentor", "importance": "high"}
                ],
                "key_events": [
                    "叶凡出生",
                    "展现天赋",
                    "被带入灵墟洞天"
                ],
                "conflicts": [
                    {"type": "internal", "description": "离开父母的内心挣扎"},
                    {"type": "external", "description": "村民的不理解"}
                ],
                "emotional_tone": "温馨带有一丝离别",
                "foreshadowing_planted": [
                    {"foreshadowingId": "foreshadow-001", "type": "hint"}
                ],
                "chapter_goals": [
                    "确立主角身份",
                    "开启修行之路",
                    "埋下身世伏笔"
                ],
                "dialogue_focus": "修仙者与村民的对话，解释修行世界"
            },
            {
                "chapterNumber": 2,
                "title": "灵墟洞天",
                "estimated_word_count": 3000,
                "plot_summary": "叶凡进入灵墟洞天，初次接触修仙世界。在这里，他遇到了许多同龄的修仙者，也第一次认识到自己的荒古圣体在修行者中的稀有和重要性。",
                "scene_settings": [
                    {"location": "灵墟洞天广场", "time": "早晨", "atmosphere": "热闹"}
                ],
                "characters_appearing": [
                    {"name": "叶凡", "role": "protagonist", "importance": "high"},
                    {"name": "导师", "role": "mentor", "importance": "high"},
                    {"name": "同门师兄", "role": "supporting", "importance": "medium"}
                ],
                "key_events": [
                    "加入灵墟洞天",
                    "认识同门",
                    "了解荒古圣体"
                ],
                "conflicts": [
                    {"type": "social", "description": "与其他弟子的初次接触"}
                ],
                "emotional_tone": "好奇、兴奋",
                "foreshadowing_planted": [
                    {"foreshadowingId": "foreshadow-002", "type": "direct"}
                ],
                "chapter_goals": [
                    "展示修仙世界",
                    "引入金手指",
                    "建立人际关系"
                ]
            }
        ],
        "generation_guidelines": {
            "style": "热血修仙",
            "pacing": "前期慢热，后期加速",
            "description_detail": "适中",
            "dialogue_ratio": "30%"
        }
    }


class TestM12ChapterSpecEngine:
    """M12 章节规格引擎测试类"""

    @pytest.fixture
    def engine(self, mock_llm_client):
        """创建引擎实例"""
        return M12ChapterSpecEngine(llm_client=mock_llm_client)

    def test_engine_metadata(self, engine):
        """测试引擎元数据"""
        assert engine.engine_id == "engine.m12-chapter-spec"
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

        # 验证章节规格
        output = M12ChapterSpecOutput(**result.output)
        assert len(output.chapter_specs) >= 2

        # 验证第一章
        chapter1 = output.chapter_specs[0]
        assert chapter1.chapter_number == 1
        assert chapter1.title == "荒古圣体"
        assert chapter1.estimated_word_count == 3000

        # 验证剧情概要
        assert len(chapter1.plot_summary) > 50

        # 验证场景设置
        assert len(chapter1.scene_settings) >= 1
        assert chapter1.scene_settings[0].location is not None

        # 验证出场角色
        assert len(chapter1.characters_appearing) >= 2
        assert chapter1.characters_appearing[0].name == "叶凡"

        # 验证关键事件
        assert len(chapter1.key_events) >= 2

        # 验证冲突
        assert len(chapter1.conflicts) >= 1
        assert chapter1.conflicts[0].type in ["internal", "external", "social"]

        # 验证情感基调
        assert chapter1.emotional_tone is not None

        # 验证伏笔关联
        assert len(chapter1.foreshadowing_planted) >= 1

        # 验证章节目标
        assert len(chapter1.chapter_goals) >= 1

    @pytest.mark.asyncio
    async def test_validate_output_valid(self, engine, sample_llm_response):
        """测试输出验证"""
        engine.validate_output(sample_llm_response)

    def test_validate_output_invalid_missing_summary(self, engine):
        """测试输出验证 - 缺少剧情概要"""
        invalid_chapter = {
            "chapterNumber": 1,
            "title": "测试",
            # 缺少 plot_summary
            "estimated_word_count": 3000
        }

        invalid_output = {
            "chapter_specs": [invalid_chapter]
        }

        with pytest.raises(ValueError):
            engine.validate_output(invalid_output)

    def test_validate_output_invalid_word_count(self, engine):
        """测试输出验证 - 字数不合理"""
        invalid_chapter = {
            "chapterNumber": 1,
            "title": "测试",
            "plot_summary": "测试概要",
            "estimated_word_count": 100  # 太少
        }

        invalid_output = {
            "chapter_specs": [invalid_chapter]
        }

        with pytest.raises(ValueError):
            engine.validate_output(invalid_output)


@pytest.mark.integration
class TestM12ChapterSpecEngineIntegration:
    """M12 章节规格引擎集成测试"""

    @pytest.mark.skip(reason="需要真实 LLM API")
    @pytest.mark.asyncio
    async def test_real_llm_execution(self):
        """测试真实 LLM 执行"""
        pass
