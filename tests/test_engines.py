"""引擎测试。"""

import pytest

from src.engines import (
    BaseEngine,
    EngineRegistry,
    EngineTask,
    TaskContext,
    JSONOutputEngine,
)


class MockEngine(JSONOutputEngine):
    """测试引擎。"""

    engine_id = "test.mock-engine"
    engine_name = "测试引擎"
    engine_version = "1.0.0"
    engine_description = "用于测试的模拟引擎"
    dependencies = []

    default_model = "gpt-4"
    default_temperature = 0.7
    default_max_tokens = 4096

    template_name = "test/mock.jinja2"


class TestEngineRegistry:
    """引擎注册中心测试。"""

    def test_register_engine(self):
        """测试引擎注册。"""
        registry = EngineRegistry()
        registry.register(MockEngine)

        assert registry.exists("test.mock-engine")
        assert "test.mock-engine" in registry.get_engine_ids()

    def test_get_engine_class(self):
        """测试获取引擎类。"""
        registry = EngineRegistry()
        registry.register(MockEngine)

        engine_class = registry.get_engine_class("test.mock-engine")
        assert engine_class is MockEngine

    def test_list_engines(self):
        """测试列出引擎。"""
        registry = EngineRegistry()
        registry.register(MockEngine)

        engines = registry.list_engines()
        assert len(engines) == 1
        assert engines[0]["engineId"] == "test.mock-engine"


class TestEngineTask:
    """引擎任务测试。"""

    def test_create_task(self):
        """测试创建任务。"""
        task = EngineTask.create(project_id="test-project")

        assert task.context is not None
        assert task.context.project_id == "test-project"
        assert task.type == "default"

    def test_task_context(self):
        """测试任务上下文。"""
        context = TaskContext(project_id="test-project")

        context.set_shared_state("key1", "value1")
        assert context.get_shared_state("key1") == "value1"

        context.previous_results["engine01"] = {"output": "data"}
        assert context.get_previous_result("engine01") == {"output": "data"}


class TestPromptResult:
    """Prompt 结果测试。"""

    def test_prompt_result_structure(self):
        """测试 PromptResult 结构。"""
        from src.engines import PromptResult

        result = PromptResult(
            messages=[{"role": "system", "content": "test"}],
            system_message="test",
        )

        assert len(result.messages) == 1
        assert result.system_message == "test"


class TestExecutionMetrics:
    """执行指标测试。"""

    def test_metrics_initialization(self):
        """测试指标初始化。"""
        from src.engines import ExecutionMetrics

        metrics = ExecutionMetrics()

        assert metrics.llm_calls == 0
        assert metrics.token_usage == {"prompt": 0, "completion": 0}

    def test_add_llm_call(self):
        """测试添加 LLM 调用。"""
        from src.engines import ExecutionMetrics

        metrics = ExecutionMetrics()
        metrics.add_llm_call(1000, 500)

        assert metrics.llm_calls == 1
        assert metrics.token_usage["prompt"] == 1000
        assert metrics.token_usage["completion"] == 500

    def test_finish(self):
        """测试完成指标。"""
        from src.engines import ExecutionMetrics

        metrics = ExecutionMetrics()
        metrics.finish()

        assert metrics.end_time is not None
        assert metrics.duration is not None
