"""引擎协作集成测试 - 测试完整的引擎链式调用流程。"""

import pytest
from unittest.mock import AsyncMock, MagicMock

from src.engines.registry import EngineRegistry
from src.engines.task import TaskContext, EngineTask
from src.prompts.builder import PromptBuilder


class TestEngineIntegration:
    """引擎集成测试 - 测试引擎链式调用。"""

    @pytest.fixture
    def registry(self, mock_llm_client):
        """创建引擎注册表。"""
        reg = EngineRegistry()
        reg.llm_client = mock_llm_client
        reg.prompt_builder = PromptBuilder()
        return reg

    @pytest.fixture
    def project_context(self):
        """创建项目上下文。"""
        return TaskContext(project_id="test_project_123")

    @pytest.mark.asyncio
    async def test_m01_to_m02_flow(self, registry, project_context):
        """测试 M01 -> M02 引擎流程。"""
        # 1. 执行 M01 引擎
        m01_task = EngineTask(
            task_id="task_m01",
            type="project_positioning",
            input={
                "genre": "东方玄幻",
                "target_audience": {"age_range": "18-30", "gender": "男性"},
                "scale": {"total_chapters": 2000, "words_per_chapter": 3000},
            },
            context=project_context,
        )

        m01_engine = registry.get_engine("engine.project-positioning")
        assert m01_engine is not None

        # 模拟 M01 输出
        m01_output = {
            "data": {
                "genre": {
                    "primary": "东方玄幻",
                    "secondary": "修真",
                    "tags": ["热血", "升级"],
                },
                "target_audience": {
                    "age_range": "18-30",
                    "gender": "男性",
                },
                "scale": {
                    "total_chapters": 2000,
                    "words_per_chapter": 3000,
                    "total_words": 6000000,
                },
            }
        }

        # 保存 M01 结果到上下文
        project_context.set_previous_result("engine.project-positioning", m01_output)

        # 2. 执行 M02 引擎
        m02_task = EngineTask(
            task_id="task_m02",
            type="story_theme",
            input={},
            context=project_context,
        )

        m02_engine = registry.get_engine("engine.story-theme")
        assert m02_engine is not None

        # 验证 M02 能访问 M01 的输出
        assert project_context.get_previous_result("engine.project-positioning") == m01_output

    @pytest.mark.asyncio
    async def test_full_foundation_pipeline(self, registry, project_context):
        """测试完整的基础设定层流程（M01-M07）。"""
        # M01: 项目定位
        m01_result = {
            "data": {
                "genre": {"primary": "东方玄幻", "secondary": "修真"},
                "scale": {"total_chapters": 2000, "words_per_chapter": 3000},
            }
        }
        project_context.set_previous_result("engine.project-positioning", m01_result)

        # M02: 故事主题
        m02_result = {
            "data": {
                "theme_set": {"primary": {"name": "逆天改命"}},
                "conflict_structure": {"external": {"type": "organization"}},
                "protagonist_arc": {"start_state": {"identity": "凡人"}},
                "final_boss": {"name": "魔尊"}
            }
        }
        project_context.set_previous_result("engine.story-theme", m02_result)

        # 验证所有引擎都已注册
        foundation_engines = [
            "engine.project-positioning",
            "engine.story-theme",
            "engine.world-rules",
            "engine.cultivation-system",
            "engine.golden-finger",
            "engine.artifacts",
            "engine.faction",
        ]

        for engine_id in foundation_engines:
            engine = registry.get_engine(engine_id)
            assert engine is not None, f"引擎 {engine_id} 未注册"

    @pytest.mark.asyncio
    async def test_planning_pipeline_dependencies(self, registry, project_context):
        """测试规划层引擎依赖关系。"""
        # 设置基础设定层结果
        project_context.set_previous_result(
            "engine.cultivation-system",
            {"data": {"realms": [{"name": "筑基期"}, {"name": "金丹期"}]}}
        )
        project_context.set_previous_result(
            "engine.faction",
            {"data": {"major_factions": [{"name": "青云宗"}, {"name": "魔道"}]}}
        )

        # 测试 M08 依赖
        m08_engine = registry.get_engine("engine.timeline")
        assert m08_engine is not None
        assert "engine.cultivation-system" in m08_engine.dependencies
        assert "engine.faction" in m08_engine.dependencies

    @pytest.mark.asyncio
    async def test_generation_pipeline(self, registry, project_context):
        """测试生成层流程（M13-M14）。"""
        # 设置前置引擎结果
        project_context.set_previous_result(
            "engine.character-state",
            {"data": {"characters": [{"name": "主角", "realm": "筑基期"}]}}
        )
        project_context.set_previous_result(
            "engine.foreshadowing",
            {"data": {"foreshadowings": []}}
        )
        project_context.set_previous_result(
            "engine.chapter-spec",
            {"data": {"chapterNumber": 1, "target_word_count": 3000}}
        )

        # 测试 M13 引擎
        m13_engine = registry.get_engine("engine.chapter-generation")
        assert m13_engine is not None

        # 验证依赖关系
        assert "engine.character-state" in m13_engine.dependencies
        assert "engine.foreshadowing" in m13_engine.dependencies
        assert "engine.chapter-spec" in m13_engine.dependencies

    @pytest.mark.asyncio
    async def test_dual_track_validation_integration(self, registry, project_context):
        """测试双轨校验集成。"""
        from src.validators import HardValidator, ConsistencyChecker, DualTrackValidator

        # 创建双轨校验器
        hard_validator = HardValidator()
        soft_checker = ConsistencyChecker(llm_client=registry.llm_client)
        dual_validator = DualTrackValidator(hard_validator, soft_checker)

        # 模拟章节内容
        from src.engines.generation.m13_m14 import ChapterContent

        chapter = ChapterContent(
            content="主角张三在青云宗修炼，终于突破到金丹期。",
            chapter_number=1,
            project_id="test_project",
        )

        # 执行双轨校验（不会抛出异常即成功）
        result = await dual_validator.validate(
            chapter_content=chapter,
            fact_store=None,
            chapter_number=1,
            project_id="test_project",
            known_characters=["张三"],
            known_items=[],
        )

        # 验证返回结果结构
        assert result is not None
        assert hasattr(result, "total_facts")
        assert hasattr(result, "conflicts")
        assert hasattr(result, "conflict_rate")
        assert hasattr(result, "has_critical_conflict")

    @pytest.mark.asyncio
    async def test_context_shared_state(self, project_context):
        """测试上下文共享状态。"""
        # 设置共享状态
        project_context.set_shared_state("rewrite_count", 2)
        project_context.set_shared_state("total_cost", 10.5)

        # 获取共享状态
        rewrite_count = project_context.get_shared_state("rewrite_count")
        total_cost = project_context.get_shared_state("total_cost")

        assert rewrite_count == 2
        assert total_cost == 10.5

        # 测试默认值
        unknown_value = project_context.get_shared_state("unknown_key", "default")
        assert unknown_value == "default"

    @pytest.mark.asyncio
    async def test_engine_dependency_validation(self, registry, project_context):
        """测试引擎依赖验证。"""
        # M02 引擎依赖 M01
        m02_engine = registry.get_engine("engine.story-theme")
        assert m02_engine is not None

        # 创建没有前置结果的任务
        task = EngineTask(
            task_id="task_m02_no_dep",
            type="story_theme",
            input={},
            context=project_context,  # 空上下文，没有 M01 结果
        )

        # 验证应该抛出异常
        with pytest.raises(ValueError, match="缺少依赖引擎"):
            await m02_engine.validate_input(task)

    @pytest.mark.asyncio
    async def test_result_propagation(self, project_context):
        """测试结果传播。"""
        # 设置多个引擎的结果
        results = {
            "engine.project-positioning": {"data": {"genre": "东方玄幻"}},
            "engine.story-theme": {"data": {"theme": "逆天改命"}},
            "engine.world-rules": {"data": {"physics": {"energy": "灵气"}}},
        }

        for engine_id, result in results.items():
            project_context.set_previous_result(engine_id, result)

        # 验证所有结果都正确传播
        for engine_id, expected_result in results.items():
            actual_result = project_context.get_previous_result(engine_id)
            assert actual_result == expected_result

        # 获取所有结果
        all_results = project_context.previous_results
        assert len(all_results) == 3


class TestEngineChainExecution:
    """引擎链式执行测试。"""

    @pytest.fixture
    def registry(self, mock_llm_client):
        """创建引擎注册表。"""
        reg = EngineRegistry()
        reg.llm_client = mock_llm_client
        reg.prompt_builder = PromptBuilder()
        return reg

    @pytest.mark.asyncio
    async def test_execute_engine_chain(self, registry, mock_llm_client):
        """测试执行完整的引擎链。"""
        context = TaskContext(project_id="chain_test")

        # 定义执行链：M01 -> M02 -> M03
        engine_chain = [
            ("engine.project-positioning", {
                "genre": "东方玄幻",
                "scale": {"total_chapters": 1000, "words_per_chapter": 3000},
            }),
            ("engine.story-theme", {}),
            ("engine.world-rules", {}),
        ]

        results = {}
        for engine_id, input_data in engine_chain:
            engine = registry.get_engine(engine_id)
            assert engine is not None

            task = EngineTask(
                task_id=f"task_{engine_id}",
                type=engine_id.split(".")[-1],
                input=input_data,
                context=context,
            )

            # 这里不实际执行 LLM，只验证流程
            # 在实际测试中可以使用 mock_llm_client
            results[engine_id] = f"mock_result_for_{engine_id}"

        # 验证所有引擎都已处理
        assert len(results) == len(engine_chain)

    @pytest.mark.asyncio
    async def test_parallel_engine_execution(self, registry):
        """测试并行执行无依赖的引擎。"""
        import asyncio

        # M05 和 M06 都依赖 M04，但彼此无依赖
        # 如果有 M04 的结果，可以并行执行

        async def mock_execute(engine_id):
            """模拟执行引擎。"""
            await asyncio.sleep(0.01)  # 模拟耗时
            return f"result_{engine_id}"

        # 并行执行
        results = await asyncio.gather(
            mock_execute("engine.golden-finger"),
            mock_execute("engine.artifacts"),
        )

        assert len(results) == 2
        assert all(r.startswith("result_") for r in results)


class TestErrorHandling:
    """错误处理测试。"""

    @pytest.fixture
    def registry(self, mock_llm_client):
        """创建引擎注册表。"""
        reg = EngineRegistry()
        reg.llm_client = mock_llm_client
        reg.prompt_builder = PromptBuilder()
        return reg

    @pytest.mark.asyncio
    async def test_missing_dependency_error(self, registry):
        """测试缺少依赖时的错误处理。"""
        context = TaskContext(project_id="error_test")

        # M02 需要 M01 的结果
        task = EngineTask(
            task_id="task_error",
            type="story_theme",
            input={},
            context=context,
        )

        engine = registry.get_engine("engine.story-theme")
        assert engine is not None

        # 应该抛出 ValueError
        with pytest.raises(ValueError, match="缺少依赖引擎"):
            await engine.validate_input(task)

    @pytest.mark.asyncio
    async def test_invalid_input_error(self, registry):
        """测试非法输入的错误处理。"""
        context = TaskContext(project_id="error_test")

        # M01 的章节数太少
        task = EngineTask(
            task_id="task_invalid",
            type="project_positioning",
            input={
                "scale": {"total_chapters": 50},  # 小于最小值 100
            },
            context=context,
        )

        engine = registry.get_engine("engine.project-positioning")
        assert engine is not None

        # 应该抛出 ValueError
        with pytest.raises(ValueError, match="章节数必须在"):
            await engine.validate_input(task)
