"""引擎基类单元测试。

测试 BaseEngine、SimpleEngine 和 JSONOutputEngine 的核心功能。
覆盖当前缺失的 148 行代码。
"""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from src.engines.base import BaseEngine, SimpleEngine, JSONOutputEngine
from src.engines.task import EngineTask, TaskContext, EngineResult, EngineCategory, PromptResult
from src.services.llm_client import LLMClient, LLMResponse


class TestBaseEngine:
    """BaseEngine 基类测试。"""

    @pytest.fixture
    def mock_llm(self):
        """创建模拟 LLM 客户端。"""
        llm = MagicMock(spec=LLMClient)
        llm.chat = AsyncMock(return_value=LLMResponse(
            content='{"data": "test output"}',
            model="qwen-plus",
            prompt_tokens=100,
            completion_tokens=50,
            total_tokens=150,
        ))
        return llm

    @pytest.fixture
    def mock_prompt_builder(self):
        """创建模拟 Prompt 构建器。"""
        builder = MagicMock()
        builder.build_simple = MagicMock(return_value=PromptResult(
            messages=[{"role": "system", "content": "test"}]
        ))
        return builder

    @pytest.fixture
    def concrete_engine(self, mock_llm, mock_prompt_builder):
        """创建具体的引擎实例用于测试。"""
        class ConcreteEngine(BaseEngine):
            engine_id = "test.concrete"
            engine_name = "测试引擎"

            async def build_prompt(self, task: EngineTask) -> PromptResult:
                return PromptResult(messages=[{"role": "user", "content": "test"}])

            async def parse_output(self, raw_output: str, task: EngineTask) -> dict:
                import json
                return json.loads(raw_output)

        return ConcreteEngine(llm_client=mock_llm, prompt_builder=mock_prompt_builder)

    def test_validate_metadata_valid(self, concrete_engine):
        """测试元数据验证 - 有效元数据。"""
        # 不应抛出异常
        concrete_engine._validate_metadata()

    def test_validate_metadata_missing_id(self):
        """测试元数据验证 - 缺少 engine_id。"""
        class InvalidEngine(BaseEngine):
            engine_name = "无效引擎"

        engine = InvalidEngine()
        with pytest.raises(ValueError, match="必须定义 engine_id"):
            engine._validate_metadata()

    def test_validate_metadata_missing_name(self):
        """测试元数据验证 - 缺少 engine_name。"""
        class InvalidEngine(BaseEngine):
            engine_id = "test.invalid"

        engine = InvalidEngine()
        with pytest.raises(ValueError, match="必须定义 engine_name"):
            engine._validate_metadata()

    def test_get_metadata(self, concrete_engine):
        """测试获取引擎元数据。"""
        metadata = concrete_engine.get_metadata()

        assert metadata["engine_id"] == "test.concrete"
        assert metadata["engine_name"] == "测试引擎"
        assert metadata["engine_version"] == "1.0.0"
        assert metadata["category"] == EngineCategory.ORCHESTRATION
        assert metadata["default_model"] == "qwen-plus"
        assert metadata["default_temperature"] == 0.7
        assert metadata["default_max_tokens"] == 4096

    def test_get_dependencies(self, concrete_engine):
        """测试获取依赖列表。"""
        deps = concrete_engine.get_dependencies()
        assert deps == []

    def test_get_dependencies_with_deps(self):
        """测试获取依赖列表 - 有依赖。"""
        class EngineWithDeps(BaseEngine):
            engine_id = "test.with-deps"
            engine_name = "有依赖的引擎"
            dependencies = ["engine.dep1", "engine.dep2"]

        engine = EngineWithDeps()
        deps = engine.get_dependencies()
        assert deps == ["engine.dep1", "engine.dep2"]
        # 确保返回副本
        assert deps is not engine.dependencies

    @pytest.mark.asyncio
    async def test_validate_input_valid_context(self, concrete_engine):
        """测试输入验证 - 有效上下文。"""
        context = TaskContext(project_id="proj123")
        task = EngineTask(task_id="task1", type="test", input={}, context=context)

        # 不应抛出异常
        await concrete_engine.validate_input(task)

    @pytest.mark.asyncio
    async def test_validate_input_missing_context(self, concrete_engine):
        """测试输入验证 - 缺少上下文。"""
        task = EngineTask(task_id="task1", type="test", input={}, context=None)

        with pytest.raises(ValueError, match="任务上下文不能为空"):
            await concrete_engine.validate_input(task)

    @pytest.mark.asyncio
    async def test_validate_input_missing_dependencies(self):
        """测试输入验证 - 缺少依赖引擎的输出。"""
        class EngineWithDeps(BaseEngine):
            engine_id = "test.needs-deps"
            engine_name = "需要依赖的引擎"
            dependencies = ["engine.dep1"]

        engine = EngineWithDeps()
        context = TaskContext(project_id="proj123")
        task = EngineTask(task_id="task1", type="test", input={}, context=context)

        with pytest.raises(ValueError, match="缺少依赖引擎的输出"):
            await engine.validate_input(task)

    @pytest.mark.asyncio
    async def test_validate_input_with_satisfied_dependencies(self):
        """测试输入验证 - 依赖已满足。"""
        class EngineWithDeps(BaseEngine):
            engine_id = "test.needs-deps"
            engine_name = "需要依赖的引擎"
            dependencies = ["engine.dep1"]

        engine = EngineWithDeps()
        context = TaskContext(project_id="proj123")
        context.set_previous_result("engine.dep1", {"data": "test"})
        task = EngineTask(task_id="task1", type="test", input={}, context=context)

        # 不应抛出异常
        await engine.validate_input(task)

    @pytest.mark.asyncio
    async def test_post_process_default(self, concrete_engine):
        """测试默认后处理逻辑。"""
        parsed = {"data": "test"}
        task = EngineTask(
            task_id="task1",
            type="test",
            input={},
            context=TaskContext(project_id="proj123")
        )

        result = await concrete_engine.post_process(parsed, task)
        assert result == parsed

    @pytest.mark.asyncio
    async def test_execute_success(self, concrete_engine):
        """测试执行成功流程。"""
        context = TaskContext(project_id="proj123")
        task = EngineTask(task_id="task1", type="test", input={}, context=context)

        result = await concrete_engine.execute(task)

        assert result.task_id == "task1"
        assert result.engine_id == "test.concrete"
        assert result.success
        assert result.output == {"data": "test output"}
        assert result.error is None
        assert result.metrics is not None
        assert result.metrics.total_tokens == 150

    @pytest.mark.asyncio
    async def test_execute_with_custom_model(self, concrete_engine, mock_llm):
        """测试执行 - 使用自定义模型。"""
        context = TaskContext(project_id="proj123")
        task = EngineTask(
            task_id="task1",
            type="test",
            input={},
            context=context,
            model_config={"model": "qwen-max", "temperature": 0.9, "max_tokens": 2048}
        )

        result = await concrete_engine.execute(task)

        # 验证使用了自定义模型参数
        mock_llm.chat.assert_called_once()
        call_kwargs = mock_llm.chat.call_args.kwargs
        assert call_kwargs["model"] == "qwen-max"
        assert call_kwargs["temperature"] == 0.9
        assert call_kwargs["max_tokens"] == 2048

    @pytest.mark.asyncio
    async def test_execute_failure(self, concrete_engine, mock_llm):
        """测试执行失败流程。"""
        # 设置 LLM 抛出异常
        mock_llm.chat.side_effect = Exception("LLM 服务不可用")

        context = TaskContext(project_id="proj123")
        task = EngineTask(task_id="task1", type="test", input={}, context=context)

        result = await concrete_engine.execute(task)

        assert result.task_id == "task1"
        assert result.engine_id == "test.concrete"
        assert not result.success
        assert result.error == "LLM 服务不可用"
        assert result.output is None

    @pytest.mark.asyncio
    async def test_execute_with_missing_llm(self, concrete_engine):
        """测试执行 - 缺少 LLM 客户端。"""
        concrete_engine.llm = None

        context = TaskContext(project_id="proj123")
        task = EngineTask(task_id="task1", type="test", input={}, context=context)

        result = await concrete_engine.execute(task)

        assert not result.success
        assert "llm_client" in result.error or "prompt_builder" in result.error

    def test_get_model_from_task(self, concrete_engine):
        """测试从任务获取模型。"""
        context = TaskContext(project_id="proj123")
        task = EngineTask(
            task_id="task1",
            type="test",
            input={},
            context=context,
            model_config={"model": "custom-model"}
        )

        model = concrete_engine.get_model(task)
        assert model == "custom-model"

    def test_get_model_default(self, concrete_engine):
        """测试获取模型 - 使用默认值。"""
        context = TaskContext(project_id="proj123")
        task = EngineTask(
            task_id="task1",
            type="test",
            input={},
            context=context,
            model_config={}
        )

        model = concrete_engine.get_model(task)
        assert model == "qwen-plus"


class TestSimpleEngine:
    """SimpleEngine 简化基类测试。"""

    @pytest.fixture
    def mock_llm(self):
        """创建模拟 LLM 客户端。"""
        llm = MagicMock(spec=LLMClient)
        llm.chat = AsyncMock(return_value=LLMResponse(
            content='{"result": "success"}',
            model="qwen-plus",
            prompt_tokens=50,
            completion_tokens=25,
            total_tokens=75,
        ))
        return llm

    @pytest.fixture
    def mock_prompt_builder(self):
        """创建模拟 Prompt 构建器。"""
        builder = MagicMock()
        builder.build_simple = MagicMock(return_value=PromptResult(
            messages=[{"role": "system", "content": "test system"}]
        ))
        return builder

    @pytest.fixture
    def simple_engine(self, mock_llm, mock_prompt_builder):
        """创建 SimpleEngine 实例。"""
        class TestSimpleEngine(SimpleEngine):
            engine_id = "test.simple"
            engine_name = "简单引擎测试"
            template_name = "test_template.jinja2"

        return TestSimpleEngine(llm_client=mock_llm, prompt_builder=mock_prompt_builder)

    def test_build_prompt_with_template(self, simple_engine, mock_prompt_builder):
        """测试使用模板构建 Prompt。"""
        import asyncio

        async def _test():
            context = TaskContext(project_id="proj123")
            task = EngineTask(task_id="task1", type="test", input={"key": "value"}, context=context)

            result = await simple_engine.build_prompt(task)

            # 验证调用
            mock_prompt_builder.build_simple.assert_called_once()
            call_args = mock_prompt_builder.build_simple.call_args
            assert call_args.kwargs["task_template"] == "test_template.jinja2"
            assert "project_id" in call_args.kwargs["context"]

        asyncio.run(_test())

    def test_build_prompt_without_template(self):
        """测试构建 Prompt - 没有模板名称。"""
        class InvalidSimpleEngine(SimpleEngine):
            engine_id = "test.invalid-simple"
            engine_name = "无效简单引擎"
            # 故意不设置 template_name

        engine = InvalidSimpleEngine()

        import asyncio

        async def _test():
            context = TaskContext(project_id="proj123")
            task = EngineTask(task_id="task1", type="test", input={}, context=context)

            with pytest.raises(NotImplementedError, match="必须定义 template_name"):
                await engine.build_prompt(task)

        asyncio.run(_test())

    def test_get_template_variables(self, simple_engine):
        """测试获取模板变量 - 默认实现。"""
        import asyncio

        async def _test():
            context = TaskContext(project_id="proj123", chapter_number=5)
            task = EngineTask(task_id="task1", type="test", input={"test_input": "value"}, context=context)

            variables = await simple_engine.get_template_variables(task)

            assert variables["project_id"] == "proj123"
            assert variables["input"]["test_input"] == "value"
            assert variables["previous_results"] == {}

        asyncio.run(_test())

    def test_get_template_variables_with_previous_results(self, simple_engine):
        """测试获取模板变量 - 有前置结果。"""
        import asyncio

        async def _test():
            context = TaskContext(project_id="proj123")
            context.set_previous_result("engine.test", {"data": "test"})
            task = EngineTask(task_id="task1", type="test", input={}, context=context)

            variables = await simple_engine.get_template_variables(task)

            assert "engine.test" in variables["previous_results"]
            assert variables["previous_results"]["engine.test"]["data"] == "test"

        asyncio.run(_test())


class TestJSONOutputEngine:
    """JSONOutputEngine JSON 输出引擎测试。"""

    @pytest.fixture
    def json_engine(self):
        """创建 JSONOutputEngine 实例。"""
        class TestJSONEngine(JSONOutputEngine):
            engine_id = "test.json"
            engine_name = "JSON 引擎测试"
            template_name = "json_template.jinja2"

        return TestJSONEngine()

    def test_parse_output_valid_json(self, json_engine):
        """测试解析输出 - 有效 JSON。"""
        import asyncio

        async def _test():
            context = TaskContext(project_id="proj123")
            task = EngineTask(task_id="task1", type="test", input={}, context=context)

            result = await json_engine.parse_output('{"key": "value"}', task)

            assert result == {"key": "value"}

        asyncio.run(_test())

    def test_parse_output_with_markdown(self, json_engine):
        """测试解析输出 - 带 markdown 标记。"""
        import asyncio

        async def _test():
            context = TaskContext(project_id="proj123")
            task = EngineTask(task_id="task1", type="test", input={}, context=context)

            # 测试 ```json 标记
            result1 = await json_engine.parse_output('```json\n{"key": "value"}\n```', task)
            assert result1 == {"key": "value"}

            # 测试 ``` 标记
            result2 = await json_engine.parse_output('```\n{"key": "value"}\n```', task)
            assert result2 == {"key": "value"}

        asyncio.run(_test())

    def test_parse_output_with_control_chars(self, json_engine):
        """测试解析输出 - 带控制字符。"""
        import asyncio

        async def _test():
            context = TaskContext(project_id="proj123")
            task = EngineTask(task_id="task1", type="test", input={}, context=context)

            # 带有控制字符的 JSON（但保留换行符和制表符）
            json_str = '{\n\t"key": "value"\n}'
            result = await json_engine.parse_output(json_str, task)

            assert result == {"key": "value"}

        asyncio.run(_test())

    def test_parse_output_extract_json_from_text(self, json_engine):
        """测试解析输出 - 从文本中提取 JSON。"""
        import asyncio

        async def _test():
            context = TaskContext(project_id="proj123")
            task = EngineTask(task_id="task1", type="test", input={}, context=context)

            # JSON 前面有其他文本
            text_with_json = '这是一些介绍文本\n{"key": "value", "nested": {"data": 123}}\n后面还有文本'
            result = await json_engine.parse_output(text_with_json, task)

            assert result == {"key": "value", "nested": {"data": 123}}

        asyncio.run(_test())

    def test_parse_output_with_trailing_comma(self, json_engine):
        """测试解析输出 - 带尾随逗号（自动修复）。"""
        import asyncio

        async def _test():
            context = TaskContext(project_id="proj123")
            task = EngineTask(task_id="task1", type="test", input={}, context=context)

            # 带有尾随逗号的无效 JSON
            invalid_json = '{"key": "value", "items": [1, 2, 3,],}'
            result = await json_engine.parse_output(invalid_json, task)

            # 应该被修复并解析
            assert result["key"] == "value"
            assert result["items"] == [1, 2, 3]

        asyncio.run(_test())

    def test_parse_output_with_unclosed_braces(self, json_engine):
        """测试解析输出 - 未闭合的括号（自动修复）。"""
        import asyncio

        async def _test():
            context = TaskContext(project_id="proj123")
            task = EngineTask(task_id="task1", type="test", input={}, context=context)

            # 未闭合的对象和数组
            invalid_json = '{"key": "value", "items": [1, 2, 3'
            result = await json_engine.parse_output(invalid_json, task)

            # 应该被修复并解析
            assert result["key"] == "value"

        asyncio.run(_test())

    def test_parse_output_invalid_json_fails(self, json_engine):
        """测试解析输出 - 完全无效的 JSON 失败。"""
        import asyncio

        async def _test():
            context = TaskContext(project_id="proj123")
            task = EngineTask(task_id="task1", type="test", input={}, context=context)

            # 完全无法修复的无效 JSON
            with pytest.raises(ValueError, match="不是有效的 JSON"):
                await json_engine.parse_output('this is not json at all', task)

        asyncio.run(_test())

    def test_fix_invalid_unicode_escapes(self, json_engine):
        """测试修复无效的 Unicode 转义序列。"""
        # 测试开头就是 \u 的情况
        result1 = json_engine._fix_invalid_unicode_escapes('\\u123 invalid')
        assert '\\\\u' in result1

        # 测试有效的 \u 转义不被修改
        result2 = json_engine._fix_invalid_unicode_escapes('\\u4e2d\\u6587')
        assert '\\u4e2d' in result2
        assert '\\u6587' in result2

    def test_try_fix_json_trailing_commas(self, json_engine):
        """测试修复尾随逗号。"""
        fixed = json_engine._try_fix_json('{"key": "value", "items": [1, 2,],}')
        # 应该移除尾随逗号
        assert fixed == '{"key": "value", "items": [1, 2]}'

    def test_try_fix_json_unclosed_brackets(self, json_engine):
        """测试修复未闭合的括号。"""
        fixed = json_engine._try_fix_json('{"key": "value", "items": [1, 2')
        # 应该添加闭合括号
        assert '"key": "value"' in fixed

    def test_try_fix_json_unclosed_string(self, json_engine):
        """测试修复未闭合的字符串。"""
        fixed = json_engine._try_fix_json('{"key": "value}')
        # 应该添加闭合引号
        assert fixed.endswith('"')

    def test_get_template_variables(self, json_engine):
        """测试获取模板变量。"""
        import asyncio

        async def _test():
            context = TaskContext(project_id="proj123")
            task = EngineTask(task_id="task1", type="test", input={}, context=context)

            variables = await json_engine.get_template_variables(task)

            assert variables["project_id"] == "proj123"
            assert variables["require_json_output"] is True

        asyncio.run(_test())
