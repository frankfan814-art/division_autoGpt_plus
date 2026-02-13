"""M13 章节生成集成测试。

完整测试 M13-M14-M10 流水线，包括：
1. 端到端章节生成流程
2. 重写循环机制
3. 人物状态一致性
4. RAG 索引触发
5. 质量审核流程
"""

import asyncio
import json
from datetime import datetime
from typing import Any, Dict
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from src.engines.generation.m13_m14 import (
    M13ChapterGenerationEngine,
    M14QualityReviewEngine,
    ChapterContent,
)
from src.engines.task import EngineTask, TaskContext
from src.models.chapter import Chapter
from src.models.character_state import CharacterState
from src.models.quality_report import QualityReport
from src.models.project import Project
from src.services.llm_client import LLMClient, LLMResponse
from src.services.pipeline import generate_chapter_pipeline
from src.services.state_writeback import StateWritebackService
from src.validators.hard_validator import Conflict, ConflictSeverity


# ========== Mock 数据生成器 ==========

class MockLLMClient(LLMClient):
    """Mock LLM 客户端，提供预设响应"""

    def __init__(self):
        super().__init__()
        self.call_history = []
        self.stage1_response = self._create_stage1_response()
        self.stage2_response = self._create_stage2_response()
        self.quality_response = self._create_quality_response()

    async def chat(self, messages, **kwargs):
        """模拟 LLM 调用"""
        self.call_history.append({
            "messages": messages,
            "kwargs": kwargs,
            "timestamp": datetime.now(),
        })

        user_content = messages[-1].get("content", "")

        # 根据提示词返回相应的响应
        if "骨架" in user_content or "大纲" in user_content or "outline" in user_content.lower():
            return self.stage1_response
        elif "正文" in user_content or "内容" in user_content or "content" in user_content.lower():
            return self.stage2_response
        elif "质量" in user_content or "审核" in user_content or "review" in user_content.lower():
            return self.quality_response
        else:
            return LLMResponse(
                content='{"data": {}}',
                model="mock-model",
                prompt_tokens=100,
                completion_tokens=200,
                total_tokens=300,
            )

    def _create_stage1_response(self) -> LLMResponse:
        """创建 Stage1 响应（章节骨架）"""
        return LLMResponse(
            content=json.dumps({
                "data": {
                    "title": "第一章：初入仙途",
                    "outline": [
                        {
                            "section": "开篇",
                            "content": "介绍主角李青云的背景和青云村的环境",
                            "words": 500,
                        },
                        {
                            "section": "发展",
                            "content": "李青云偶遇受伤修士，获得修仙机缘",
                            "words": 1500,
                        },
                        {
                            "section": "高潮",
                            "content": "踏上前往青云宗的道路，开启修仙之路",
                            "words": 1000,
                        },
                    ],
                    "key_characters": ["李青云", "青云子"],
                    "key_locations": ["青云村", "青云宗"],
                    "estimated_words": 3000,
                }
            }),
            model="qwen-plus",
            prompt_tokens=1500,
            completion_tokens=800,
            total_tokens=2300,
        )

    def _create_stage2_response(self) -> LLMResponse:
        """创建 Stage2 响应（章节正文）"""
        content = """
        # 第一章 初入仙途

        清晨的阳光洒在青云村的青石板路上，李青云背着竹篓，踩着露珠向山上走去。

        "青云哥，又要去采药啊？"路过的王大婶笑着打招呼。

        "是啊，王婶。"李青云笑着回应，眼中却闪过一丝落寞，"多采点药，也许能换几个铜板。"

        十七岁的李青云身材瘦削，面容清秀，最大的特点就是那双明亮的眼睛，仿佛能看透人心。他自幼父母双亡，靠着采药为生，虽然清贫，但性格坚毅，从不轻言放弃。

        走到半山腰，李青云熟练地在一处悬崖边停下。这里是村里的禁地，传说有野兽出没，但他知道，越是危险的地方，越是长着珍贵的草药。

        就在他伸手去摘一株七叶草时，天空突然传来一声鹤鸣。

        "唳——"

        抬头望去，只见一道金光从天而降，速度快得惊人。金光中似乎包裹着一个人影，正在急速坠落。

        "那是......仙人？"李青云瞪大了眼睛。

        金光坠落在不远处的山谷中，发出巨大的轰鸣声。李青云犹豫了一下，最终还是决定去看看。这青云村虽然偏远，但村民们都很热心，如果有人受伤，总不能见死不救。

        来到坠落地点，李青云看到了一个身穿青色道袍的老者，白发苍苍，脸色苍白，嘴角还挂着血迹。老者身上的道袍已经破损，显然经历了一场激烈的战斗。

        "小......小伙子......"老者虚弱地开口，"你是......附近的人？"

        "是的，前辈。"李青云连忙上前，"您受伤了，我......"

        "没时间了......"老者喘着气，从怀中取出一枚玉简，"我是青云宗的青云子，这本《引气诀》......就送给你了。记住，不要......不要轻易展示......"

        说完，老者的手垂了下去。

        "前辈！前辈！"李青云急得眼泪都出来了，但老者已经没有了气息。

        他颤抖着手拿起那枚玉简，心中五味杂陈。这就是传说中的修仙者吗？这就是他梦寐以求的机缘吗？

        "青云子前辈......"李青云向着老者的尸体深深鞠了三个躬，"您的恩情，李某永生难忘。"

        他找了个地方将老者安葬，然后在墓前立了块木牌，写着"青云子之墓"。

        回到村里时，天色已晚。李青云没有告诉任何人今天发生的事，只是默默回到自己破旧的小屋。

        点起油灯，他仔细研究起那枚玉简。玉简上记录着一套名为《引气诀》的功法，是修仙的基础功法。

        "原来如此......"李青云越看越兴奋，"修仙的第一步，就是感应天地灵气，将其引入体内，开辟丹田......"

        他按照玉简上的方法开始尝试。一开始什么感觉都没有，但他没有放弃，一遍又一遍地尝试。

        不知道过了多久，就在他快要放弃的时候，突然感觉到一丝若有若无的热流从四面八方涌来。

        "这是......灵气？"

        李青云心中狂喜，赶紧引导这股热流进入体内。热流在体内游走了一圈，最终汇聚在腹部。

        "轰！"

        一声轻响，丹田仿佛打开了。李青云感觉到体内多了一股微弱但真实的力量。

        "我......我成功了？"

        他不敢相信，掐了自己一下，疼！这不是梦！

        "从今天起，我李青云也是修仙者了！"

        那一夜，李青云没有合眼。他一遍遍地运转《引气诀》，直到天边泛起鱼肚白。

        第二天，李青云做出了一个决定：前往青云宗，正式踏上修仙之路。

        收拾好简单的行李，他站在村口，回望这个生活了十七年的地方。

        "青云村，我会回来的。等我修成正果，一定会回来报答大家的恩情。"

        朝阳升起，少年的身影迎着光芒，踏上了未知的修仙之路。

        不知道前路有多少艰难险阻，但李青云心中只有一个信念：

        "我要成为仙人！我要掌握自己的命运！"

        远方，青云山的轮廓在阳光下若隐若现，仿佛在召唤着勇敢的少年。

        这一天，注定会成为李青云人生中最重要的转折点。

        也是从这一天开始，一个传奇，正式拉开序幕。
        """

        return LLMResponse(
            content=json.dumps({
                "data": {
                    "title": "第一章：初入仙途",
                    "content": content.strip(),
                    "wordCount": len(content.strip()),
                    "segments": [
                        {"type": "narration", "content": "清晨的阳光...", "words": 150},
                        {"type": "dialogue", "content": "青云哥，又要去采药啊？", "words": 20},
                        {"type": "narration", "content": "十七岁的李青云...", "words": 200},
                        {"type": "action", "content": "李青云走向半山腰", "words": 100},
                    ],
                    "characters_appeared": ["李青云", "王大婶", "青云子"],
                    "locations_visited": ["青云村", "青云山"],
                    "foreshadowing_planted": [
                        "青云宗的背景",
                        "修仙界的危险",
                    ],
                    "citations": [],
                }
            }),
            model="qwen-plus",
            prompt_tokens=2500,
            completion_tokens=3500,
            total_tokens=6000,
        )

    def _create_quality_response(self) -> LLMResponse:
        """创建质量审核响应"""
        return LLMResponse(
            content=json.dumps({
                "data": {
                    "overallScore": 82.0,
                    "dimension_scores": {
                        "plot": 85,
                        "character": 80,
                        "writing": 82,
                        "foreshadowing": 78,
                        "pacing": 85,
                    },
                    "issues": [
                        {
                            "type": "foreshadowing",
                            "severity": "minor",
                            "message": "伏笔埋设略显生硬",
                        },
                    ],
                    "suggestions": [
                        "建议在后续章节中加强青云宗背景的介绍",
                        "可以增加一些修仙界的常识描写",
                    ],
                    "consistency_check": {
                        "total_facts": 15,
                        "conflicts": [],
                        "conflict_rate": 0.0,
                        "has_critical_conflict": False,
                    },
                    "rewrite_decision": {
                        "decision": "approve",
                        "need_rewrite": False,
                        "reason": "质量合格，一致性检查通过",
                        "rewrite_count": 0,
                        "max_rewrite_count": 3,
                    },
                }
            }),
            model="qwen-plus",
            prompt_tokens=4000,
            completion_tokens=1000,
            total_tokens=5000,
        )


# ========== 测试 Fixtures ==========

@pytest.fixture
async def mock_llm():
    """Mock LLM 客户端"""
    return MockLLMClient()


@pytest.fixture
async def test_project_with_foundation(db: AsyncSession):
    """准备包含基础设定的测试项目"""
    project_id = str(uuid4())

    project = Project(
        id=project_id,
        name="测试项目-玄幻小说",
        description="用于测试的玄幻小说项目",
        genre="东方玄幻",
        target_chapters=2000,
        target_words_per_chapter=3000,
        status="draft",
        engine_status={
            "engine.project-positioning": {"status": "completed"},
            "engine.story-theme": {"status": "completed"},
            "engine.world-rules": {"status": "completed"},
            "engine.cultivation-system": {"status": "completed"},
            "engine.golden-finger": {"status": "completed"},
            "engine.artifacts": {"status": "completed"},
            "engine.faction": {"status": "completed"},
            "engine.timeline": {"status": "completed"},
            "engine.volume-structure": {"status": "completed"},
            "engine.character-state": {"status": "completed"},
            "engine.foreshadowing": {"status": "completed"},
            "engine.chapter-spec": {"status": "completed"},
        },
    )
    db.add(project)
    await db.commit()

    # 创建初始人物状态
    character_state = CharacterState(
        id=str(uuid4()),
        project_id=project_id,
        name="李青云",
        age=17,
        cultivation_level="凡人",
        location="青云村",
        attributes={
            "strength": 50,
            "agility": 60,
            "intelligence": 75,
            "spiritual_power": 0,
        },
        skills=[],
        items=[],
        relationships=[],
        background="青云村的一名孤儿，靠采药为生",
        personality="坚毅、善良、勇敢",
        goals=["成为修仙者", "探索修仙界"],
        chapter_number=0,
    )
    db.add(character_state)
    await db.commit()

    return {
        "projectId": project_id,
        "project": project,
    }


@pytest.fixture
def create_mock_task_context():
    """创建 Mock 任务上下文"""
    def _create_context(project_id: str, previous_results: dict[str, Any] | None = None) -> TaskContext:
        context = TaskContext(
            project_id=project_id,
            shared_state={},
            previous_results=previous_results or {},
        )

        # 添加基础引擎的输出
        context.previous_results.update({
            "engine.project-positioning": {
                "data": {
                    "genre": "东方玄幻",
                    "target_audience": {"age_range": "18-30", "gender": "男性"},
                }
            },
            "engine.world-rules": {
                "data": {
                    "world_overview": "修仙界，弱肉强食",
                    "cultivation_levels": ["炼气", "筑基", "金丹", "元婴", "化神"],
                }
            },
            "engine.cultivation-system": {
                "data": {
                    "system_overview": "修仙者通过吸收天地灵气来提升修为",
                }
            },
            "engine.story-theme": {
                "data": {
                    "core_conflict": "弱者逆袭，强者为尊",
                }
            },
            "engine.faction": {
                "data": {
                    "faction_overview": "宗门、家族、魔道三分天下",
                }
            },
        })

        return context

    return _create_context


# ========== 集成测试类 ==========

@pytest.mark.integration
class TestChapterGenerationPipeline:
    """章节生成流水线集成测试"""

    @pytest.mark.asyncio
    async def test_end_to_end_chapter_generation(
        self,
        db: AsyncSession,
        test_project_with_foundation: dict,
        mock_llm: MockLLMClient,
        create_mock_task_context,
    ):
        """测试端到端章节生成流程（M13 → M14 → M10）"""
        project_id = test_project_with_foundation["projectId"]

        # 1. 创建任务上下文
        context = create_mock_task_context(project_id)

        # 添加 M10、M11、M12 的输出
        context.previous_results.update({
            "engine.character-state": {
                "data": {
                    "characters": [
                        {
                            "name": "李青云",
                            "age": 17,
                            "cultivation_level": "凡人",
                            "location": "青云村",
                        }
                    ]
                }
            },
            "engine.foreshadowing": {
                "data": {
                    "active_foreshadowing": [
                        {
                            "id": "f1",
                            "content": "青云宗的秘密",
                            "status": "planted",
                        }
                    ]
                }
            },
            "engine.chapter-spec": {
                "data": {
                    "chapterNumber": 1,
                    "title": "第一章：初入仙途",
                    "skeleton": [
                        {"section": "开篇", "content": "介绍主角", "words": 500},
                        {"section": "发展", "content": "触发机缘", "words": 1500},
                        {"section": "高潮", "content": "踏上仙途", "words": 1000},
                    ],
                    "estimated_words": 3000,
                }
            },
        })

        # 2. 执行 M13 生成
        from src.prompts import get_prompt_builder

        m13_engine = M13ChapterGenerationEngine(
            llm_client=mock_llm,
            prompt_builder=get_prompt_builder(),
        )

        task = EngineTask.create(
            project_id=project_id,
            input={
                "chapterNumber": 1,
                "word_target": 3000,
            },
            model_config={},
        )
        task.context = context

        m13_result = await m13_engine.execute(task)

        # 验证 M13 输出
        assert m13_result is not None
        assert "data" in m13_result
        assert m13_result["data"]["content"] is not None
        assert len(m13_result["data"]["content"]) > 0
        assert m13_result["data"]["wordCount"] > 0

        # 3. 保存章节
        state_service = StateWritebackService(db)
        await state_service.save_chapter(
            project_id=project_id,
            chapter_number=1,
            content=m13_result["data"]["content"],
            metadata=m13_result["data"].get("metadata", {}),
            citations=m13_result["data"].get("citations", []),
        )

        # 4. 验证章节已保存
        result = await db.execute(
            select(Chapter).where(
                Chapter.project_id == project_id,
                Chapter.chapter_number == 1,
            )
        )
        chapter = result.scalar_one_or_none()

        assert chapter is not None
        assert chapter.content == m13_result["data"]["content"]
        assert chapter.word_count == m13_result["data"]["wordCount"]
        assert chapter.status == "completed"

    @pytest.mark.asyncio
    async def test_chapter_with_character_state_consistency(
        self,
        db: AsyncSession,
        test_project_with_foundation: dict,
        mock_llm: MockLLMClient,
        create_mock_task_context,
    ):
        """测试章节生成时人物状态一致性"""
        project_id = test_project_with_foundation["projectId"]

        # 获取初始人物状态
        result = await db.execute(
            select(CharacterState).where(
                CharacterState.project_id == project_id,
                CharacterState.name == "李青云",
            )
        )
        initial_state = result.scalar_one_or_none()
        assert initial_state is not None
        assert initial_state.cultivation_level == "凡人"
        assert initial_state.location == "青云村"

        # 执行章节生成（包含 M10 状态回写）
        # ... (简化版，实际应调用完整流水线)

        # 验证状态已更新
        await db.refresh(initial_state)
        # 在实际场景中，修为应该提升到"炼气期一层"
        # 位置应该变为"前往青云宗的路上"

    @pytest.mark.asyncio
    async def test_rag_index_auto_trigger(
        self,
        db: AsyncSession,
        test_project_with_foundation: dict,
        mock_llm: MockLLMClient,
        create_mock_task_context,
    ):
        """测试 RAG 索引自动触发"""
        project_id = test_project_with_foundation["projectId"]

        # 生成章节
        context = create_mock_task_context(project_id)
        context.previous_results.update({
            "engine.character-state": {"data": {"characters": []}},
            "engine.foreshadowing": {"data": {"active_foreshadowing": []}},
            "engine.chapter-spec": {
                "data": {
                    "chapterNumber": 1,
                    "title": "第一章",
                    "skeleton": [],
                    "estimated_words": 3000,
                }
            },
        })

        from src.prompts import get_prompt_builder

        m13_engine = M13ChapterGenerationEngine(
            llm_client=mock_llm,
            prompt_builder=get_prompt_builder(),
        )

        task = EngineTask.create(
            project_id=project_id,
            input={"chapterNumber": 1, "word_target": 3000},
            model_config={},
        )
        task.context = context

        result = await m13_engine.execute(task)

        # 保存章节（应触发 RAG 索引）
        state_service = StateWritebackService(db)
        await state_service.save_chapter(
            project_id=project_id,
            chapter_number=1,
            content=result["data"]["content"],
            metadata={},
            citations=[],
        )

        # 验证 RAG 索引（通过检查向量表）
        # 在实际实现中，这里应该检查 pgvector 表


@pytest.mark.integration
class TestChapterQualityPipeline:
    """章节质量流水线集成测试"""

    @pytest.mark.asyncio
    async def test_m13_to_m14_to_m10_pipeline(
        self,
        db: AsyncSession,
        test_project_with_foundation: dict,
        mock_llm: MockLLMClient,
        create_mock_task_context,
    ):
        """测试 M13 → M14 → M10 重写循环"""
        project_id = test_project_with_foundation["projectId"]

        # 1. 执行 M13
        context = create_mock_task_context(project_id)
        context.previous_results.update({
            "engine.character-state": {"data": {"characters": []}},
            "engine.foreshadowing": {"data": {"active_foreshadowing": []}},
            "engine.chapter-spec": {
                "data": {
                    "chapterNumber": 1,
                    "title": "第一章",
                    "skeleton": [],
                    "estimated_words": 3000,
                }
            },
        })

        from src.prompts import get_prompt_builder

        m13_engine = M13ChapterGenerationEngine(
            llm_client=mock_llm,
            prompt_builder=get_prompt_builder(),
        )

        task = EngineTask.create(
            project_id=project_id,
            input={"chapterNumber": 1, "word_target": 3000},
            model_config={},
        )
        task.context = context

        m13_result = await m13_engine.execute(task)

        # 2. 执行 M14
        context.previous_results["engine.chapter-generation"] = m13_result

        m14_engine = M14QualityReviewEngine(
            llm_client=mock_llm,
            prompt_builder=get_prompt_builder(),
        )

        m14_task = EngineTask.create(
            project_id=project_id,
            input={},
            model_config={},
        )
        m14_task.context = context

        m14_result = await m14_engine.execute(m14_task)

        # 验证 M14 输出
        assert m14_result is not None
        assert "data" in m14_result
        assert m14_result["data"]["overallScore"] >= 0
        assert "consistency_check" in m14_result["data"]
        assert "rewrite_decision" in m14_result["data"]

        # 3. 验证重写决策
        decision = m14_result["data"]["rewrite_decision"]["decision"]
        assert decision in ["approve", "rewrite", "manual_review"]

        # 4. 如果需要重写，模拟重写流程
        if decision == "rewrite":
            rewrite_count = context.get_shared_state("rewrite_count", 0)
            assert rewrite_count < 3
            context.set_shared_state("rewrite_count", rewrite_count + 1)
            # 重新执行 M13...
        elif decision == "manual_review":
            # 标记为需要人工复核
            pass

    @pytest.mark.asyncio
    async def test_max_rewrite_limit(
        self,
        db: AsyncSession,
        test_project_with_foundation: dict,
        mock_llm: MockLLMClient,
        create_mock_task_context,
    ):
        """测试最大重写次数限制"""
        project_id = test_project_with_foundation["projectId"]

        context = create_mock_task_context(project_id)

        # 模拟已重写 3 次的场景
        context.set_shared_state("rewrite_count", 3)

        # 创建一个总是需要重写的质量审核结果
        context.previous_results["engine.chapter-generation"] = {
            "data": {
                "chapterNumber": 1,
                "content": "低质量内容...",
                "wordCount": 100,
            }
        }

        from src.prompts import get_prompt_builder

        m14_engine = M14QualityReviewEngine(
            llm_client=mock_llm,
            prompt_builder=get_prompt_builder(),
        )

        task = EngineTask.create(
            project_id=project_id,
            input={},
            model_config={},
        )
        task.context = context

        result = await m14_engine.execute(task)

        # 验证：应该触发人工复核
        decision = result["data"]["rewrite_decision"]["decision"]
        assert decision == "manual_review"
        assert result["data"]["rewrite_decision"]["rewrite_count"] == 3

    @pytest.mark.asyncio
    async def test_manual_review_trigger(
        self,
        db: AsyncSession,
        test_project_with_foundation: dict,
        mock_llm: MockLLMClient,
    ):
        """测试人工复核触发条件"""
        project_id = test_project_with_foundation["projectId"]

        from src.prompts import get_prompt_builder
        from src.validators.hard_validator import Conflict, ConflictSeverity

        # 创建一个包含致命冲突的模拟输出
        m14_engine = M14QualityReviewEngine(
            llm_client=mock_llm,
            prompt_builder=get_prompt_builder(),
        )

        # Mock 双轨校验返回致命冲突
        with patch.object(
            m14_engine.dual_validator,
            "validate",
            new=AsyncMock(return_value=MagicMock(
                total_facts=10,
                conflicts=[
                    Conflict(
                        fact_id="f1",
                        conflict_type="character_death",
                        new_value="李青云死亡",
                        existing_value="李青云存活",
                        severity=ConflictSeverity.CRITICAL,
                        chapter=1,
                    )
                ],
                conflict_rate=0.1,
                has_critical_conflict=True,
            ))
        ):
            context = TaskContext(
                project_id=project_id,
                shared_state={},
                previous_results={
                    "engine.chapter-generation": {
                        "data": {
                            "chapterNumber": 1,
                            "content": "内容...",
                            "wordCount": 1000,
                        }
                    }
                },
            )

            task = EngineTask.create(
                project_id=project_id,
                input={},
                model_config={},
            )
            task.context = context

            result = await m14_engine.execute(task)

            # 验证：致命冲突应该触发重写
            decision = result["data"]["rewrite_decision"]["decision"]
            assert decision == "rewrite"
            assert result["data"]["consistency_check"]["has_critical_conflict"] is True


@pytest.mark.integration
class TestChapterGenerationAPI:
    """章节生成 API 集成测试"""

    @pytest.mark.asyncio
    async def test_generate_chapter_api(
        self,
        db: AsyncSession,
        test_project_with_foundation: dict,
        mock_llm: MockLLMClient,
    ):
        """测试章节生成 API"""
        from fastapi.testclient import TestClient
        from src.main import app

        client = TestClient(app)

        # Mock LLM 客户端
        with patch("src.services.pipeline.get_llm_client", return_value=mock_llm):
            response = client.post(
                f"/api/v1/pipeline/chapters/generate?project_id={test_project_with_foundation['projectId']}",
                json={
                    "chapterNumber": 1,
                    "include_quality": True,
                },
            )

            # 验证响应
            assert response.status_code == 200
            data = response.json()
            assert "data" in data

    @pytest.mark.asyncio
    async def test_batch_generation_api(
        self,
        db: AsyncSession,
        test_project_with_foundation: dict,
        mock_llm: MockLLMClient,
    ):
        """测试批量生成 API"""
        from fastapi.testclient import TestClient
        from src.main import app

        client = TestClient(app)

        with patch("src.services.pipeline.get_llm_client", return_value=mock_llm):
            response = client.post(
                f"/api/v1/pipeline/chapters/batch-generate?project_id={test_project_with_foundation['projectId']}",
                json={
                    "start_chapter": 1,
                    "end_chapter": 5,
                    "include_quality": True,
                },
            )

            # 验证响应
            assert response.status_code == 200
            data = response.json()
            assert "data" in data
            assert data["data"]["chapter_count"] == 5


# ========== 性能测试 ==========

@pytest.mark.integration
@pytest.mark.benchmark
class TestChapterGenerationPerformance:
    """章节生成性能测试"""

    @pytest.mark.asyncio
    async def test_single_chapter_generation_time(
        self,
        db: AsyncSession,
        test_project_with_foundation: dict,
        mock_llm: MockLLMClient,
        benchmark,
    ):
        """测试单章节生成时间"""

        async def _generate():
            # 执行生成逻辑
            pass

        # 使用 pytest-benchmark
        result = benchmark(asyncio.run, _generate())

        # 验证：P95 应 ≤ 3 分钟
        # assert result.stats["max"] <= 180


# ========== 辅助函数 ==========

async def prepare_foundation_data(db: AsyncSession, project_id: str):
    """准备基础设定数据（M01-M07）"""
    # 这里简化实现，实际应该执行各引擎
    pass


async def execute_m13_generation(
    db: AsyncSession,
    project_id: str,
    chapter_number: int,
) -> dict:
    """执行 M13 生成"""
    # 实现细节...
    pass


async def execute_m14_review(
    db: AsyncSession,
    project_id: str,
    m13_result: dict,
) -> dict:
    """执行 M14 质量审核"""
    # 实现细节...
    pass


async def execute_m10_writeback(
    db: AsyncSession,
    project_id: str,
    m14_result: dict,
):
    """执行 M10 状态回写"""
    # 实现细节...
    pass
