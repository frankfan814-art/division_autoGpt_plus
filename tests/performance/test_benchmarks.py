"""性能基准测试。

测试章节生成系统的关键性能指标：
1. 单章生成性能
2. 并行生成性能
3. LLM 调用性能

运行方式：
    pytest tests/performance/test_benchmarks.py --benchmark-only
    pytest tests/performance/test_benchmarks.py::test_single_chapter_generation --benchmark-autosave

要求：
    pip install pytest-benchmark
"""

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4
from datetime import datetime
from time import perf_counter

# 性能基准测试需要 pytest-benchmark
pytest_plugins = ["pytest_benchmark"]


@pytest.fixture
def mock_llm_fast():
    """创建快速模拟 LLM（用于基准测试）。"""
    from src.services.llm_client import LLMClient, LLMResponse

    class FastMockLLM(LLMClient):
        """快速模拟 LLM 客户端（无实际网络调用）。"""

        async def chat(self, messages, **kwargs):
            # 模拟 LLM 延迟（可选）
            # await asyncio.sleep(0.01)  # 10ms 延迟
            return LLMResponse(
                content='{"data": {"content": "这是生成的章节内容" * 100}}',
                model="qwen-plus",
                prompt_tokens=1000,
                completion_tokens=2000,
                total_tokens=3000,
            )

        async def embed(self, texts, **kwargs):
            await asyncio.sleep(0.001)  # 1ms 延迟
            return [[0.1] * 1024 for _ in texts]

    return FastMockLLM()


@pytest.fixture
def benchmark_project():
    """创建基准测试项目。"""
    from src.models.project import Project

    return Project(
        id=str(uuid4()),
        name="基准测试项目",
        genre="东方玄幻",
        target_chapters=2000,
        target_words_per_chapter=3000,
        status="draft",
    )


@pytest.mark.benchmark(group="chapter_generation")
class TestChapterGenerationBenchmarks:
    """章节生成性能基准测试。"""

    def test_single_chapter_generation_full_pipeline(
        self, benchmark, mock_llm_fast, benchmark_project
    ):
        """基准测试：单章完整生成流程（M12→M13→M14）。"""

        async def run_generation():
            from src.engines.task import TaskContext, EngineTask
            from src.engines.planning.m08_m12 import M12ChapterSpecEngine
            from src.engines.generation.m13_m14 import M13ChapterGenerationEngine
            from src.prompts.builder import PromptBuilder

            context = TaskContext(
                project_id=benchmark_project.id,
                chapter_number=1,
            )

            # 模拟依赖引擎的输出
            context.set_previous_result("engine.timeline", {"data": {}})
            context.set_previous_result("engine.character-state", {"data": {}})
            context.set_previous_result("engine.foreshadowing", {"data": {}})

            # M12: 章节规格
            m12_engine = M12ChapterSpecEngine(
                llm_client=mock_llm_fast,
                prompt_builder=PromptBuilder(),
            )
            m12_task = EngineTask(
                task_id="m12_task",
                type="chapter_spec",
                input={},
                context=context,
            )
            m12_result = await m12_engine.execute(m12_task)
            context.set_previous_result("engine.chapter-spec", m12_result.output)

            # M13: 章节生成
            m13_engine = M13ChapterGenerationEngine(
                llm_client=mock_llm_fast,
                prompt_builder=PromptBuilder(),
            )
            m13_task = EngineTask(
                task_id="m13_task",
                type="chapter_generation",
                input={},
                context=context,
            )
            m13_result = await m13_engine.execute(m13_task)

            return {
                "m12_success": m12_result.success,
                "m13_success": m13_result.success,
                "total_tokens": m12_result.metrics.total_tokens + m13_result.metrics.total_tokens,
            }

        result = benchmark(asyncio.run, run_generation())
        assert result["m12_success"]
        assert result["m13_success"]

    def test_m12_spec_generation_only(self, benchmark, mock_llm_fast):
        """基准测试：仅 M12 章节规格生成。"""

        async def run_m12():
            from src.engines.task import TaskContext, EngineTask
            from src.engines.planning.m08_m12 import M12ChapterSpecEngine
            from src.prompts.builder import PromptBuilder

            context = TaskContext(project_id=str(uuid4()), chapter_number=1)
            context.set_previous_result("engine.timeline", {"data": {}})
            context.set_previous_result("engine.character-state", {"data": {}})
            context.set_previous_result("engine.foreshadowing", {"data": {}})

            engine = M12ChapterSpecEngine(
                llm_client=mock_llm_fast,
                prompt_builder=PromptBuilder(),
            )
            task = EngineTask(
                task_id="m12_task",
                type="chapter_spec",
                input={},
                context=context,
            )

            result = await engine.execute(task)
            return result.metrics.total_tokens

        total_tokens = benchmark(asyncio.run, run_m12())
        assert total_tokens > 0

    def test_m13_content_generation_only(self, benchmark, mock_llm_fast):
        """基准测试：仅 M13 章节内容生成。"""

        async def run_m13():
            from src.engines.task import TaskContext, EngineTask
            from src.engines.generation.m13_m14 import M13ChapterGenerationEngine
            from src.prompts.builder import PromptBuilder

            context = TaskContext(project_id=str(uuid4()), chapter_number=1)
            context.set_previous_result("engine.chapter-spec", {
                "data": {"title": "第一章", "skeleton": []}
            })
            context.set_previous_result("engine.character-state", {"data": {}})
            context.set_previous_result("engine.foreshadowing", {"data": {}})

            engine = M13ChapterGenerationEngine(
                llm_client=mock_llm_fast,
                prompt_builder=PromptBuilder(),
            )
            task = EngineTask(
                task_id="m13_task",
                type="chapter_generation",
                input={},
                context=context,
            )

            result = await engine.execute(task)
            return result.metrics.total_tokens

        total_tokens = benchmark(asyncio.run, run_m13())
        assert total_tokens > 0

    @pytest.mark.benchmark(group="parallel_generation")
    def test_parallel_chapter_generation(
        self, benchmark, mock_llm_fast, benchmark_project
    ):
        """基准测试：并行生成多个章节。"""

        async def run_parallel():
            from src.engines.task import TaskContext, EngineTask
            from src.engines.generation.m13_m14 import M13ChapterGenerationEngine
            from src.prompts.builder import PromptBuilder

            chapter_numbers = [1, 2, 3, 4, 5]

            async def generate_single(chapter_num):
                context = TaskContext(
                    project_id=benchmark_project.id,
                    chapter_number=chapter_num,
                )
                context.set_previous_result("engine.chapter-spec", {"data": {}})
                context.set_previous_result("engine.character-state", {"data": {}})
                context.set_previous_result("engine.foreshadowing", {"data": {}})

                engine = M13ChapterGenerationEngine(
                    llm_client=mock_llm_fast,
                    prompt_builder=PromptBuilder(),
                )
                task = EngineTask(
                    task_id=f"m13_task_{chapter_num}",
                    type="chapter_generation",
                    input={},
                    context=context,
                )

                return await engine.execute(task)

            # 并行生成
            results = await asyncio.gather(*[
                generate_single(num) for num in chapter_numbers
            ])

            return sum(r.metrics.total_tokens for r in results)

        total_tokens = benchmark(asyncio.run, run_parallel())
        assert total_tokens > 0


@pytest.mark.benchmark(group="llm_performance")
class TestLLMPerformanceBenchmarks:
    """LLM 调用性能基准测试。"""

    def test_llm_single_call(self, benchmark, mock_llm_fast):
        """基准测试：单次 LLM 调用。"""

        async def run_llm_call():
            messages = [
                {"role": "system", "content": "你是一个助手"},
                {"role": "user", "content": "生成一段文本"},
            ]
            response = await mock_llm_fast.chat(messages, model="qwen-plus")
            return response.total_tokens

        total_tokens = benchmark(asyncio.run, run_llm_call())
        assert total_tokens > 0

    def test_llm_sequential_calls(self, benchmark, mock_llm_fast):
        """基准测试：顺序多次 LLM 调用。"""

        async def run_sequential():
            messages = [
                {"role": "user", "content": f"生成第 {i} 段文本"}
                for i in range(5)
            ]

            total_tokens = 0
            for msg in messages:
                response = await mock_llm_fast.chat([msg], model="qwen-plus")
                total_tokens += response.total_tokens

            return total_tokens

        total_tokens = benchmark(asyncio.run, run_sequential())
        assert total_tokens > 0

    def test_llm_parallel_calls(self, benchmark, mock_llm_fast):
        """基准测试：并行多次 LLM 调用。"""

        async def run_parallel():
            async def single_call(i):
                messages = [{"role": "user", "content": f"生成第 {i} 段文本"}]
                response = await mock_llm_fast.chat(messages, model="qwen-plus")
                return response.total_tokens

            results = await asyncio.gather(*[
                single_call(i) for i in range(5)
            ])

            return sum(results)

        total_tokens = benchmark(asyncio.run, run_parallel())
        assert total_tokens > 0


@pytest.mark.benchmark(group="post_processing")
class TestPostProcessingBenchmarks:
    """后处理性能基准测试。"""

    def test_chapter_postprocessing(self, benchmark):
        """基准测试：章节后处理。"""

        from src.engines.generation.m13_postprocessor import ChapterPostProcessor

        processor = ChapterPostProcessor()
        chapter_output = {
            "content": "这是章节内容" * 500,  # 约 3500 字
            "segments": [
                {"section": "开篇", "content": "..." * 100, "actual_words": 500},
                {"section": "发展", "content": "..." * 100, "actual_words": 1500},
                {"section": "高潮", "content": "..." * 100, "actual_words": 1000},
            ],
        }

        def run_postprocess():
            return processor.process_chapter(chapter_output, chapter_number=1)

        result = benchmark(run_postprocess)
        assert "word_count" in result

    def test_word_count_chinese(self, benchmark):
        """基准测试：中文内容字数统计。"""

        from src.engines.generation.m13_postprocessor import ChapterPostProcessor

        processor = ChapterPostProcessor()
        content = "这是一段中文内容。" * 500  # 约 3500 字

        def run_count():
            return processor.count_words(content)

        word_count = benchmark(run_count)
        assert word_count > 0

    def test_json_parsing(self, benchmark):
        """基准测试：JSON 解析性能。"""

        from src.engines.base import JSONOutputEngine
        from src.engines.task import TaskContext, EngineTask

        class TestJSONEngine(JSONOutputEngine):
            engine_id = "test.json"
            engine_name = "测试 JSON 引擎"
            template_name = "test.jinja2"

        engine = TestJSONEngine()
        json_content = '{"data": {"content": "内容" * 1000}}'

        def run_parse():
            context = TaskContext(project_id=str(uuid4()))
            task = EngineTask(task_id="task1", type="test", input={}, context=context)
            return asyncio.run(engine.parse_output(json_content, task))

        result = benchmark(run_parse)
        assert "content" in result["data"]


# 性能目标验证
class TestPerformanceTargets:
    """性能目标验证测试。"""

    @pytest.mark.asyncio
    async def test_single_chapter_generation_target(self, mock_llm_fast, benchmark_project):
        """验证单章生成性能目标：≤ 3 分钟（180 秒）。"""

        from src.engines.task import TaskContext, EngineTask
        from src.engines.planning.m08_m12 import M12ChapterSpecEngine
        from src.engines.generation.m13_m14 import M13ChapterGenerationEngine
        from src.prompts.builder import PromptBuilder

        start_time = perf_counter()

        context = TaskContext(project_id=benchmark_project.id, chapter_number=1)
        context.set_previous_result("engine.timeline", {"data": {}})
        context.set_previous_result("engine.character-state", {"data": {}})
        context.set_previous_result("engine.foreshadowing", {"data": {}})

        # M12
        m12_engine = M12ChapterSpecEngine(
            llm_client=mock_llm_fast,
            prompt_builder=PromptBuilder(),
        )
        m12_task = EngineTask(
            task_id="m12_task",
            type="chapter_spec",
            input={},
            context=context,
        )
        m12_result = await m12_engine.execute(m12_task)
        context.set_previous_result("engine.chapter-spec", m12_result.output)

        # M13
        m13_engine = M13ChapterGenerationEngine(
            llm_client=mock_llm_fast,
            prompt_builder=PromptBuilder(),
        )
        m13_task = EngineTask(
            task_id="m13_task",
            type="chapter_generation",
            input={},
            context=context,
        )
        m13_result = await m13_engine.execute(m13_task)

        elapsed_time = perf_counter() - start_time

        # 性能目标（使用 mock 应该远低于目标）
        assert elapsed_time < 180, f"单章生成耗时 {elapsed_time:.2f}s 超过目标 180s"
        assert m12_result.success
        assert m13_result.success

    @pytest.mark.asyncio
    async def test_generation_success_rate_target(self, mock_llm_fast):
        """验证生成成功率目标：≥ 95%。"""

        from src.engines.task import TaskContext, EngineTask
        from src.engines.generation.m13_m14 import M13ChapterGenerationEngine
        from src.prompts.builder import PromptBuilder

        total_attempts = 20
        successful_generations = 0

        for i in range(total_attempts):
            context = TaskContext(project_id=str(uuid4()), chapter_number=i + 1)
            context.set_previous_result("engine.chapter-spec", {"data": {}})
            context.set_previous_result("engine.character-state", {"data": {}})
            context.set_previous_result("engine.foreshadowing", {"data": {}})

            engine = M13ChapterGenerationEngine(
                llm_client=mock_llm_fast,
                prompt_builder=PromptBuilder(),
            )
            task = EngineTask(
                task_id=f"task_{i}",
                type="chapter_generation",
                input={},
                context=context,
            )

            result = await engine.execute(task)
            if result.success:
                successful_generations += 1

        success_rate = successful_generations / total_attempts

        assert success_rate >= 0.95, f"成功率 {success_rate:.2%} 低于目标 95%"
