"""EngineService 引擎服务单元测试。

测试引擎执行、注册中心管理等核心功能。
覆盖当前缺失的 114 行代码。
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

from src.services.engine_service import EngineService
from src.engines.task import EngineTask, TaskContext, EngineResult
from src.engines.base import BaseEngine
from src.engines.task import EngineCategory
from src.services.llm_client import LLMClient, LLMResponse


class MockEngine(BaseEngine):
    """模拟引擎用于测试。"""

    engine_id = "test.mock"
    engine_name = "模拟引擎"
    dependencies = []

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.execute_called = False

    async def build_prompt(self, task):
        from src.engines.task import PromptResult
        return PromptResult(messages=[{"role": "user", "content": "test"}])

    async def parse_output(self, raw_output, task):
        import json
        return json.loads(raw_output)


class TestEngineService:
    """引擎服务测试。"""

    @pytest.fixture
    def mock_llm(self):
        """创建模拟 LLM 客户端。"""
        llm = MagicMock(spec=LLMClient)
        llm.chat = AsyncMock(return_value=LLMResponse(
            content='{"data": "test"}',
            model="qwen-plus",
            prompt_tokens=100,
            completion_tokens=50,
            total_tokens=150,
        ))
        return llm

    @pytest.fixture
    def engine_service(self, mock_llm):
        """创建引擎服务实例。"""
        with patch('src.services.engine_service.get_llm_client', return_value=mock_llm):
            with patch('src.services.engine_service.get_prompt_builder'):
                return EngineService()

    @pytest.fixture
    def sample_task(self):
        """创建示例任务。"""
        context = TaskContext(project_id="proj123", chapter_number=1)
        return EngineTask(
            task_id="task1",
            type="test",
            input={"key": "value"},
            context=context,
        )

    def test_service_initialization(self, engine_service):
        """测试服务初始化。"""
        assert engine_service is not None
        assert engine_service.llm_client is not None

    def test_get_engine_registry(self, engine_service):
        """测试获取引擎注册中心。"""
        with patch('src.services.engine_service.get_registry') as mock_get_registry:
            mock_registry = MagicMock()
            mock_get_registry.return_value = mock_registry

            registry = engine_service.get_registry()

            assert registry == mock_registry
            mock_get_registry.assert_called_once()

    def test_list_engines(self, engine_service):
        """测试列出所有引擎。"""
        with patch('src.services.engine_service.get_registry') as mock_get_registry:
            mock_registry = MagicMock()
            mock_registry.list_engines.return_value = [
                {
                    "engine_id": "test.mock",
                    "engine_name": "模拟引擎",
                    "category": "foundation",
                }
            ]
            mock_get_registry.return_value = mock_registry

            engines = engine_service.list_engines()

            assert len(engines) == 1
            assert engines[0]["engine_id"] == "test.mock"

    def test_get_engine_info(self, engine_service):
        """测试获取引擎信息。"""
        with patch('src.services.engine_service.get_registry') as mock_get_registry:
            mock_registry = MagicMock()
            mock_engine = MockEngine()
            mock_registry.get_engine.return_value = mock_engine
            mock_get_registry.return_value = mock_registry

            info = engine_service.get_engine_info("test.mock")

            assert info["engine_id"] == "test.mock"
            assert info["engine_name"] == "模拟引擎"

    def test_get_engine_info_not_found(self, engine_service):
        """测试获取引擎信息 - 引擎不存在。"""
        with patch('src.services.engine_service.get_registry') as mock_get_registry:
            mock_registry = MagicMock()
            mock_registry.get_engine.side_effect = ValueError("引擎不存在")
            mock_get_registry.return_value = mock_registry

            with pytest.raises(ValueError, match="引擎不存在"):
                engine_service.get_engine_info("nonexistent")

    @pytest.mark.asyncio
    async def test_execute_engine_success(self, engine_service, sample_task, mock_llm):
        """测试执行引擎 - 成功。"""
        with patch('src.services.engine_service.get_registry') as mock_get_registry:
            mock_registry = MagicMock()
            mock_engine = MockEngine(llm_client=mock_llm, prompt_builder=MagicMock())
            mock_engine.execute = AsyncMock(return_value=EngineResult.success_result(
                task_id="task1",
                engine_id="test.mock",
                output={"data": "test"},
                metrics=MagicMock(),
            ))
            mock_registry.get_engine.return_value = mock_engine
            mock_get_registry.return_value = mock_registry

            result = await engine_service.execute_engine("test.mock", sample_task)

            assert result.success
            assert result.output["data"] == "test"
            mock_engine.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_execute_engine_failure(self, engine_service, sample_task, mock_llm):
        """测试执行引擎 - 失败。"""
        with patch('src.services.engine_service.get_registry') as mock_get_registry:
            mock_registry = MagicMock()
            mock_engine = MockEngine(llm_client=mock_llm, prompt_builder=MagicMock())
            mock_engine.execute = AsyncMock(return_value=EngineResult.failure_result(
                task_id="task1",
                engine_id="test.mock",
                error="执行失败",
                metrics=MagicMock(),
            ))
            mock_registry.get_engine.return_value = mock_engine
            mock_get_registry.return_value = mock_registry

            result = await engine_service.execute_engine("test.mock", sample_task)

            assert not result.success
            assert result.error == "执行失败"

    @pytest.mark.asyncio
    async def test_execute_engine_not_found(self, engine_service, sample_task):
        """测试执行引擎 - 引擎不存在。"""
        with patch('src.services.engine_service.get_registry') as mock_get_registry:
            mock_registry = MagicMock()
            mock_registry.get_engine.side_effect = ValueError("引擎不存在")
            mock_get_registry.return_value = mock_registry

            result = await engine_service.execute_engine("nonexistent", sample_task)

            assert not result.success
            assert "引擎不存在" in result.error

    @pytest.mark.asyncio
    async def test_execute_engine_chain(self, engine_service):
        """测试执行引擎链（依赖链）。"""
        context = TaskContext(project_id="proj123")

        with patch('src.services.engine_service.get_registry') as mock_get_registry:
            mock_registry = MagicMock()

            # 创建两个有依赖关系的引擎
            engine1 = MockEngine(llm_client=engine_service.llm_client, prompt_builder=MagicMock())
            engine1.dependencies = []
            engine1.execute = AsyncMock(return_value=EngineResult.success_result(
                task_id="task1",
                engine_id="engine1",
                output={"data": "result1"},
                metrics=MagicMock(),
            ))

            engine2 = MockEngine(llm_client=engine_service.llm_client, prompt_builder=MagicMock())
            engine2.dependencies = ["engine1"]
            engine2.execute = AsyncMock(return_value=EngineResult.success_result(
                task_id="task2",
                engine_id="engine2",
                output={"data": "result2"},
                metrics=MagicMock(),
            ))

            mock_registry.get_engine.side_effect = [engine1, engine2]
            mock_get_registry.return_value = mock_registry

            # 执行引擎链
            task1 = EngineTask(task_id="task1", type="test", input={}, context=context)
            task2 = EngineTask(task_id="task2", type="test", input={}, context=context)

            result1 = await engine_service.execute_engine("engine1", task1)
            context.set_previous_result("engine1", result1.output)
            result2 = await engine_service.execute_engine("engine2", task2)

            assert result1.success
            assert result2.success
            assert "engine1" in context.previous_results

    @pytest.mark.asyncio
    async def test_execute_engine_with_custom_config(self, engine_service, mock_llm):
        """测试执行引擎 - 使用自定义配置。"""
        context = TaskContext(project_id="proj123")
        task = EngineTask(
            task_id="task1",
            type="test",
            input={},
            context=context,
            model_config={
                "model": "qwen-max",
                "temperature": 0.9,
                "max_tokens": 4096,
            }
        )

        with patch('src.services.engine_service.get_registry') as mock_get_registry:
            mock_registry = MagicMock()
            mock_engine = MockEngine(llm_client=mock_llm, prompt_builder=MagicMock())
            mock_engine.execute = AsyncMock(return_value=EngineResult.success_result(
                task_id="task1",
                engine_id="test.mock",
                output={"data": "test"},
                metrics=MagicMock(),
            ))
            mock_registry.get_engine.return_value = mock_engine
            mock_get_registry.return_value = mock_registry

            result = await engine_service.execute_engine("test.mock", task)

            assert result.success
            # 验证使用了自定义配置
            executed_task = mock_engine.execute.call_args[0][0]
            assert executed_task.model_config["model"] == "qwen-max"
            assert executed_task.model_config["temperature"] == 0.9

    def test_validate_engine_dependencies(self, engine_service):
        """测试验证引擎依赖。"""
        with patch('src.services.engine_service.get_registry') as mock_get_registry:
            mock_registry = MagicMock()

            engine1 = MockEngine()
            engine1.dependencies = []

            engine2 = MockEngine()
            engine2.dependencies = ["engine1"]

            mock_registry.get_engine.side_effect = [engine1, engine2]
            mock_get_registry.return_value = mock_registry

            # 验证依赖关系
            is_valid = engine_service.validate_dependencies(["engine1", "engine2"])

            assert is_valid

    def test_validate_engine_dependencies_missing(self, engine_service):
        """测试验证引擎依赖 - 缺少依赖。"""
        with patch('src.services.engine_service.get_registry') as mock_get_registry:
            mock_registry = MagicMock()

            engine = MockEngine()
            engine.dependencies = ["nonexistent"]

            mock_registry.get_engine.return_value = engine
            mock_get_registry.return_value = mock_registry

            # 尝试验证缺少依赖的引擎
            is_valid = engine_service.validate_dependencies(["engine"])

            assert not is_valid

    @pytest.mark.asyncio
    async def test_get_engine_metrics(self, engine_service):
        """测试获取引擎指标。"""
        with patch('src.services.engine_service.get_registry') as mock_get_registry:
            mock_registry = MagicMock()
            mock_engine = MockEngine()

            # Mock 执行历史
            mock_engine.execution_history = [
                {"task_id": "task1", "duration_ms": 1000, "tokens": 150},
                {"task_id": "task2", "duration_ms": 1200, "tokens": 180},
            ]

            mock_registry.get_engine.return_value = mock_engine
            mock_get_registry.return_value = mock_registry

            metrics = await engine_service.get_engine_metrics("test.mock")

            assert "execution_history" in metrics
            assert len(metrics["execution_history"]) == 2

    @pytest.mark.asyncio
    async def test_retry_failed_engine(self, engine_service, mock_llm):
        """测试重试失败的引擎执行。"""
        context = TaskContext(project_id="proj123")
        task = EngineTask(task_id="task1", type="test", input={}, context=context)

        with patch('src.services.engine_service.get_registry') as mock_get_registry:
            mock_registry = MagicMock()
            mock_engine = MockEngine(llm_client=mock_llm, prompt_builder=MagicMock())

            # 前两次失败，第三次成功
            mock_engine.execute = AsyncMock(side_effect=[
                EngineResult.failure_result("task1", "test.mock", "失败1", MagicMock()),
                EngineResult.failure_result("task1", "test.mock", "失败2", MagicMock()),
                EngineResult.success_result("task1", "test.mock", {"data": "success"}, MagicMock()),
            ])

            mock_registry.get_engine.return_value = mock_engine
            mock_get_registry.return_value = mock_registry

            result = await engine_service.execute_engine_with_retry(
                "test.mock",
                task,
                max_retries=3
            )

            assert result.success
            assert mock_engine.execute.call_count == 3

    @pytest.mark.asyncio
    async def test_retry_max_attempts_exceeded(self, engine_service, mock_llm):
        """测试重试 - 超过最大尝试次数。"""
        context = TaskContext(project_id="proj123")
        task = EngineTask(task_id="task1", type="test", input={}, context=context)

        with patch('src.services.engine_service.get_registry') as mock_get_registry:
            mock_registry = MagicMock()
            mock_engine = MockEngine(llm_client=mock_llm, prompt_builder=MagicMock())

            # 持续失败
            mock_engine.execute = AsyncMock(return_value=EngineResult.failure_result(
                "task1", "test.mock", "持续失败", MagicMock()
            ))

            mock_registry.get_engine.return_value = mock_engine
            mock_get_registry.return_value = mock_registry

            result = await engine_service.execute_engine_with_retry(
                "test.mock",
                task,
                max_retries=3
            )

            assert not result.success
            assert mock_engine.execute.call_count == 3

    def test_get_engine_status(self, engine_service):
        """测试获取引擎状态。"""
        with patch('src.services.engine_service.get_registry') as mock_get_registry:
            mock_registry = MagicMock()
            mock_engine = MockEngine()
            mock_engine.is_healthy = True
            mock_engine.last_execution = MagicMock()

            mock_registry.get_engine.return_value = mock_engine
            mock_get_registry.return_value = mock_registry

            status = engine_service.get_engine_status("test.mock")

            assert status["engine_id"] == "test.mock"
            assert status["healthy"]
