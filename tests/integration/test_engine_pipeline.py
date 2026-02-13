"""M12→M13→M14 管道集成测试。

测试章节规划→章节生成→质量评审的完整流程。
"""

import pytest
import json
from uuid import uuid4

from src.engines import get_registry, EngineTask, TaskContext
from src.engines.planning.m08_m12 import M12ChapterSpecEngine
from src.engines.generation.m13_m14 import M13ChapterGenerationEngine, M14QualityReviewEngine
from src.services.engine_service import EngineService
from src.models.project import Project
from src.models.chapter import Chapter
from sqlalchemy import select


@pytest.mark.asyncio
class TestM12M13M14Pipeline:
    """M12→M13→M14 管道集成测试。"""

    async def test_full_pipeline_integration(
        self, db_session, mock_llm_client, sample_project_config
    ):
        """
        测试完整的 M12→M13→M14 管道。

        流程:
        1. 创建测试项目
        2. M12 生成章节规格
        3. M13 根据规格生成章节内容
        4. M14 评审章节质量
        """
        # 1. 创建测试项目
        project_id = str(uuid4())
        project = Project(
            id=project_id,
            name="测试项目",
            description="管道集成测试",
            genre="东方玄幻",
            target_chapters=2000,
            target_words_per_chapter=3000,
        )
        db_session.add(project)
        await db_session.commit()

        # 准备引擎输入数据
        m12_input = {
            "chapterNumber": 1,
            "volume_outline": "第一卷：初入仙途\n主角从凡人开始踏入修仙世界。",
            "previous_chapters_summary": "",
            "plot_requirements": [
                "介绍主角背景",
                "触发修仙机缘",
                "遇到第一个引路人",
            ],
            "word_target": 3000,
            "key_characters": ["李青云"],
            "key_locations": ["青云村", "青云宗"],
        }

        # 2. M12 章节规格引擎
        registry = get_registry()
        m12_engine = registry.get_engine_instance(
            "engine.chapter-spec", mock_llm_client
        )

        context = TaskContext(project_id=project_id)
        context.set_shared_state("project_config", sample_project_config)

        task = EngineTask(
            task_id=str(uuid4()),
            type="chapter-spec",
            input=m12_input,
            context=context,
        )

        m12_result = await m12_engine.execute(task)

        assert m12_result.success
        assert "chapter_spec" in m12_result.output

        chapter_spec = m12_result.output["chapter_spec"]
        assert "title" in chapter_spec
        assert "skeleton" in chapter_spec
        assert "estimated_words" in chapter_spec

        # 保存 M12 结果到上下文
        context.previous_results["engine.chapter-spec"] = m12_result.output

        # 3. M13 章节生成引擎
        m13_input = {
            "chapterNumber": 1,
            "chapter_spec": chapter_spec,
            "context_data": {
                "previous_summary": "",
                "active_characters": ["李青云"],
                "current_location": "青云村",
            },
        }

        m13_task = EngineTask(
            task_id=str(uuid4()),
            type="chapter-generation",
            input=m13_input,
            context=context,
        )

        m13_engine = registry.get_engine_instance(
            "engine.chapter-generation", mock_llm_client
        )
        m13_result = await m13_engine.execute(m13_task)

        assert m13_result.success
        assert "chapter_content" in m13_result.output

        chapter_content = m13_result.output["chapter_content"]
        assert len(chapter_content) > 100  # 确保有实际内容

        # 4. M14 质量评审引擎
        m14_input = {
            "chapterNumber": 1,
            "chapter_spec": chapter_spec,
            "chapter_content": chapter_content,
            "review_criteria": {
                "wordCount": {"min": 2500, "max": 3500},
                "check_coherence": True,
                "check_character_consistency": True,
                "check_plot_continuity": True,
            },
        }

        m14_task = EngineTask(
            task_id=str(uuid4()),
            type="quality-review",
            input=m14_input,
            context=context,
        )

        m14_engine = registry.get_engine_instance(
            "engine.quality-review", mock_llm_client
        )
        m14_result = await m14_engine.execute(m14_task)

        assert m14_result.success
        assert "review_result" in m14_result.output

        review_result = m14_result.output["review_result"]
        assert "overallScore" in review_result
        assert "issues" in review_result
        assert "suggestions" in review_result

    async def test_engine_service_integration(
        self, db_session, mock_llm_client
    ):
        """测试 EngineService 的集成。"""
        service = EngineService(db_session)

        # 创建测试项目
        project_id = str(uuid4())
        project = Project(
            id=project_id,
            name="测试项目",
            genre="东方玄幻",
            target_chapters=2000,
            target_words_per_chapter=3000,
        )
        db_session.add(project)
        await db_session.commit()

        # 执行 M12 引擎
        task_id = await service.execute(
            project_id,
            "engine.chapter-spec",
            {
                "input": {
                    "chapterNumber": 1,
                    "volume_outline": "第一卷",
                    "word_target": 3000,
                }
            },
        )

        assert task_id is not None

        # 获取执行记录
        trace = await service.get_trace(task_id)
        assert trace is not None
        assert trace["engineId"] == "engine.chapter-spec"
        assert trace["projectId"] == project_id

    async def test_chapter_creation_after_generation(
        self, db_session, mock_llm_client
    ):
        """测试章节生成后创建 Chapter 记录。"""
        service = EngineService(db_session)

        # 创建测试项目
        project_id = str(uuid4())
        project = Project(
            id=project_id,
            name="测试项目",
            genre="东方玄幻",
            target_chapters=2000,
            target_words_per_chapter=3000,
        )
        db_session.add(project)
        await db_session.commit()

        # 模拟 M13 生成章节
        chapter_content = "这是第一章的内容。"*200  # 模拟约3000字

        # 创建章节记录
        chapter = Chapter(
            id=str(uuid4()),
            project_id=project_id,
            chapter_number=1,
            title="第一章：初入仙途",
            content=chapter_content,
            word_count=len(chapter_content),
            status="completed",
        )
        db_session.add(chapter)
        await db_session.commit()

        # 验证章节已保存
        result = await db_session.execute(
            select(Chapter).where(Chapter.project_id == project_id)
        )
        chapters = result.scalars().all()

        assert len(chapters) == 1
        assert chapters[0].chapter_number == 1
        assert chapters[0].word_count == len(chapter_content)


@pytest.mark.asyncio
class TestEngineDependencies:
    """引擎依赖关系测试。"""

    async def test_m12_depends_on_m11(
        self, db_session, mock_llm_client
    ):
        """测试 M12 依赖 M11 的人物列表输出。"""
        registry = get_registry()

        # 验证依赖关系
        m12_metadata = registry.get_metadata("engine.chapter-spec")
        assert "engine.character-profile" in m12_metadata["dependencies"]

    async def test_m13_depends_on_m12(
        self, db_session, mock_llm_client
    ):
        """测试 M13 依赖 M12 的章节规格。"""
        registry = get_registry()

        m13_metadata = registry.get_metadata("engine.chapter-generation")
        assert "engine.chapter-spec" in m13_metadata["dependencies"]

    async def test_m14_depends_on_m13(
        self, db_session, mock_llm_client
    ):
        """测试 M14 依赖 M13 的章节内容。"""
        registry = get_registry()

        m14_metadata = registry.get_metadata("engine.quality-review")
        assert "engine.chapter-generation" in m14_metadata["dependencies"]


@pytest.mark.asyncio
class TestContextPropagation:
    """上下文传播测试。"""

    async def test_shared_state_propagation(self, mock_llm_client):
        """测试共享状态在引擎间传播。"""
        context = TaskContext(project_id="test-project")

        # 设置共享状态
        context.set_shared_state("protagonist", "李青云")
        context.set_shared_state("genre", "东方玄幻")

        # 验证状态可访问
        assert context.get_shared_state("protagonist") == "李青云"
        assert context.get_shared_state("genre") == "东方玄幻"

    async def test_previous_results_access(self, mock_llm_client):
        """测试前置引擎结果的访问。"""
        context = TaskContext(project_id="test-project")

        # 模拟前置引擎结果
        context.previous_results["engine.chapter-spec"] = {
            "chapter_spec": {
                "title": "第一章",
                "skeleton": ["开篇", "发展", "高潮"],
            }
        }

        # 验证可以访问
        spec = context.get_previous_result("engine.chapter-spec")
        assert spec["chapter_spec"]["title"] == "第一章"


@pytest.mark.asyncio
class TestErrorHandling:
    """错误处理测试。"""

    async def test_missing_dependency_error(self, db_session, mock_llm_client):
        """测试缺少依赖时的错误处理。"""
        service = EngineService(db_session)
        registry = get_registry()

        # M13 需要 M12 的输出，但如果直接执行 M13
        project_id = str(uuid4())
        project = Project(
            id=project_id,
            name="测试项目",
            genre="东方玄幻",
            target_chapters=2000,
        )
        db_session.add(project)
        await db_session.commit()

        # 执行 M13（应该因为缺少 M12 输出而失败）
        task_id = await service.execute(
            project_id,
            "engine.chapter-generation",
            {"input": {"chapterNumber": 1}},  # 缺少 chapter_spec
        )

        # 获取结果
        trace = await service.get_trace(task_id)
        assert trace["status"] == "failed"

    async def test_invalid_json_output_handling(self, db_session, mock_llm_client):
        """测试 LLM 返回无效 JSON 时的处理。"""
        registry = get_registry()

        # 创建一个会返回无效 JSON 的 mock 客户端
        class BadJSONClient(mock_llm_client.__class__):
            async def chat(self, *args, **kwargs):
                from src.services.llm_client import LLMResponse
                return LLMResponse(
                    content="This is not valid JSON {broken",
                    model="bad-model",
                    prompt_tokens=100,
                    completion_tokens=200,
                    total_tokens=300,
                )

        bad_client = BadJSONClient()

        # 执行引擎（应该处理错误）
        engine = registry.get_engine_instance("engine.chapter-spec", bad_client)
        context = TaskContext(project_id="test-project")
        task = EngineTask(
            task_id=str(uuid4()),
            type="chapter-spec",
            input={"chapterNumber": 1},
            context=context,
        )

        result = await engine.execute(task)

        # 应该失败而不是抛出异常
        assert not result.success
        assert "error" in result.output
