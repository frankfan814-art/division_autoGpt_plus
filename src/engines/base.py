"""引擎抽象基类。"""

import logging
from abc import ABC, abstractmethod
from typing import Any

from src.engines.task import EngineResult, EngineTask, PromptResult
from src.engines.task import EngineCategory
from src.prompts.builder import PromptBuilder
from src.services.llm_client import LLMClient

logger = logging.getLogger(__name__)


class BaseEngine(ABC):
    """
    引擎抽象基类。

    所有引擎必须继承此类并实现抽象方法：
    - build_prompt: 构建三层 Prompt
    - parse_output: 解析 LLM 输出为结构化数据
    """

    # 引擎元信息（子类需覆盖）
    engine_id: str
    engine_name: str
    engine_version: str = "1.0.0"
    engine_description: str = ""
    category: EngineCategory = EngineCategory.ORCHESTRATION

    # 默认模型配置
    default_model: str = "qwen-plus"
    default_temperature: float = 0.7
    default_max_tokens: int = 4096

    # Prompt 模板名称
    template_name: str = ""

    # 引擎依赖（其他引擎 ID）
    dependencies: list[str] = []

    def __init__(
        self,
        llm_client: LLMClient | None = None,
        prompt_builder: PromptBuilder | None = None,
    ) -> None:
        """
        初始化引擎。

        Args:
            llm_client: LLM 客户端
            prompt_builder: Prompt 构建器
        """
        self.llm: LLMClient | None = llm_client
        self.prompt_builder: PromptBuilder | None = prompt_builder
        self._validate_metadata()

    def _validate_metadata(self) -> None:
        """验证引擎元信息是否完整。"""
        if not getattr(self, "engine_id", None):
            raise ValueError(f"{self.__class__.__name__} 必须定义 engine_id")
        if not getattr(self, "engine_name", None):
            raise ValueError(f"{self.__class__.__name__} 必须定义 engine_name")

    async def execute(self, task: EngineTask) -> EngineResult:
        """
        执行引擎任务（统一流程）。

        流程：
        1. 验证任务输入
        2. 组装 Prompt
        3. 调用 LLM
        4. 解析输出
        5. 后处理
        6. 记录指标

        Args:
            task: 引擎任务

        Returns:
            EngineResult
        """
        from src.engines.task import ExecutionMetrics

        if self.llm is None or self.prompt_builder is None:
            raise ValueError("llm_client 和 prompt_builder 不能为空")
        metrics = ExecutionMetrics()
        task_id = task.task_id

        logger.info(
            f"引擎执行开始: engine_id={self.engine_id}, task_id={task_id}, "
            f"type={task.type}"
        )

        try:
            # 1. 验证输入
            await self.validate_input(task)

            # 2. 组装 Prompt
            prompt_result = await self.build_prompt(task)
            logger.debug(f"Prompt 构建完成: engine_id={self.engine_id}, messages={len(prompt_result.messages)}")

            # 3. 调用 LLM
            model = task.model_config.get("model", self.default_model)
            temperature = task.model_config.get("temperature", self.default_temperature)
            max_tokens = task.model_config.get("max_tokens", self.default_max_tokens)

            llm_response = await self.llm.chat(
                messages=prompt_result.messages,
                model=model,
                temperature=temperature,
                max_tokens=max_tokens,
            )

            metrics.add_llm_call(llm_response.prompt_tokens, llm_response.completion_tokens)
            logger.info(
                f"LLM 调用完成: engine_id={self.engine_id}, "
                f"model={model}, tokens={llm_response.total_tokens}"
            )

            # 4. 解析输出
            parsed = await self.parse_output(llm_response.content, task)
            logger.debug(f"输出解析完成: engine_id={self.engine_id}")

            # 5. 后处理
            result = await self.post_process(parsed, task)
            logger.debug(f"后处理完成: engine_id={self.engine_id}")

            # 6. 创建成功结果
            metrics.finish()
            return EngineResult.success_result(
                task_id=task_id,
                engine_id=self.engine_id,
                output=result,
                metrics=metrics,
                raw_output=llm_response.content,
            )

        except Exception as e:
            metrics.finish()
            logger.error(
                f"引擎执行失败: engine_id={self.engine_id}, task_id={task_id}, error={e}",
                exc_info=True,
            )
            return EngineResult.failure_result(
                task_id=task_id,
                engine_id=self.engine_id,
                error=str(e),
                metrics=metrics,
            )

    @abstractmethod
    async def build_prompt(self, task: EngineTask) -> PromptResult:
        """
        构建三层 Prompt（子类必须实现）。

        三层结构：
        - System: 角色定义、输出格式、约束条件
        - Context: 项目设定、前置引擎输出、检索内容
        - Task: 具体任务、参数、约束

        Args:
            task: 引擎任务

        Returns:
            PromptResult
        """
        raise NotImplementedError

    @abstractmethod
    async def parse_output(self, raw_output: str, task: EngineTask) -> dict[str, Any]:
        """
        解析 LLM 输出为结构化数据（子类必须实现）。

        Args:
            raw_output: LLM 原始输出
            task: 引擎任务

        Returns:
            解析后的结构化数据
        """
        raise NotImplementedError

    async def validate_input(self, task: EngineTask) -> None:
        """
        验证任务输入（子类可覆盖）。

        Args:
            task: 引擎任务

        Raises:
            ValueError: 输入不合法时抛出
        """
        # 基础验证
        if not task.context:
            raise ValueError("任务上下文不能为空")

        # 验证依赖引擎的结果
        if self.dependencies:
            missing = []
            for dep_id in self.dependencies:
                if dep_id not in (task.context.previous_results or {}):
                    missing.append(dep_id)
            if missing:
                raise ValueError(f"缺少依赖引擎的输出: {', '.join(missing)}")

    async def post_process(self, parsed: dict[str, Any], task: EngineTask) -> dict[str, Any]:
        """
        后处理逻辑（子类可覆盖）。

        Args:
            parsed: 已解析的数据
            task: 引擎任务

        Returns:
            后处理后的数据
        """
        return parsed

    def get_metadata(self) -> dict[str, Any]:
        """获取引擎元信息。"""
        return {
            "engine_id": self.engine_id,
            "engine_name": self.engine_name,
            "engine_version": self.engine_version,
            "engine_description": self.engine_description,
            "category": self.category,
            "dependencies": self.dependencies,
            "default_model": self.default_model,
            "default_temperature": self.default_temperature,
            "default_max_tokens": self.default_max_tokens,
        }

    def get_dependencies(self) -> list[str]:
        """获取依赖的其他引擎 ID。"""
        return self.dependencies.copy()

    def get_model(self, task: EngineTask) -> str:
        """获取任务指定的模型名称，如果未指定则返回默认模型。

        Args:
            task: 引擎任务

        Returns:
            模型名称
        """
        return task.model_config.get("model", self.default_model)


class SimpleEngine(BaseEngine):
    """
    简化引擎基类。

    适用于不需要复杂 Prompt 结构的引擎，只需提供模板名称即可。
    """

    async def build_prompt(self, task: EngineTask) -> PromptResult:
        """
        使用模板构建 Prompt。

        子类只需设置 template_name 和提供 template_variables。
        """
        if not self.template_name:
            raise NotImplementedError(f"{self.__class__.__name__} 必须定义 template_name")

        variables = await self.get_template_variables(task)
        builder = self.prompt_builder
        if builder is None:
            raise ValueError("prompt_builder 不能为空")
        return builder.build_simple(
            system_template="system_role.jinja2",
            task_template=self.template_name,
            context=variables,
        )

    async def get_template_variables(self, task: EngineTask) -> dict[str, Any]:
        """
        获取模板变量（子类可覆盖）。

        Args:
            task: 引擎任务

        Returns:
            模板变量字典
        """
        return {
            "project_id": task.context.project_id if task.context else "",
            "input": task.input,
            "previous_results": task.context.previous_results if task.context else {},
        }


class JSONOutputEngine(BaseEngine):
    """
    支持 JSON 输出的引擎基类。

    自动处理 LLM 的 JSON 格式输出并解析。
    """

    async def build_prompt(self, task: EngineTask) -> PromptResult:
        """构建 JSON 格式输出的 Prompt。"""
        if not self.template_name:
            raise NotImplementedError(f"{self.__class__.__name__} 必须定义 template_name")

        variables = await self.get_template_variables(task)
        variables["require_json_output"] = True
        builder = self.prompt_builder
        if builder is None:
            raise ValueError("prompt_builder 不能为空")
        return builder.build_simple(
            system_template="system_role.jinja2",
            task_template=self.template_name,
            context=variables,
        )

    async def parse_output(self, raw_output: str, task: EngineTask) -> dict[str, Any]:
        """解析 JSON 输出，支持控制字符清理和重试机制。"""
        import json
        import re

        # 清理可能的 markdown 代码块标记
        content = raw_output.strip()
        if content.startswith("```json"):
            content = content[7:]
        elif content.startswith("```"):
            content = content[3:]
        if content.endswith("```"):
            content = content[:-3]
        content = content.strip()

        # 清理控制字符（但保留换行符和制表符）
        # ASCII 控制字符范围：0-31，但我们要保留 9(\t), 10(\n), 13(\r)
        def clean_control_chars(text: str) -> str:
            """移除可能导致 JSON 解析失败的控制字符，但保留换行和制表符。"""
            # 移除所有 ASCII 控制字符（0-31），除了 \t(9), \n(10), \r(13)
            text = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f]', '', text)
            # 移除 Unicode 控制字符（C0 和 C1 控制字符）
            text = re.sub(r'[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F-\u009F]', '', text)
            return text

        content = clean_control_chars(content)

        # 尝试直接提取 JSON 对象（处理前面有无效文本的情况）
        # 找到第一个 { 并通过计数找到匹配的 }
        json_start = content.find('{')
        if json_start >= 0:  # 改为 >= 0，因为 { 在位置 0 也是有效的
            logger.info(f"找到 JSON 对象起始位置: {json_start}")
            # 从第一个 { 开始截取
            content = content[json_start:]
            # 现在需要找到匹配的 }
            brace_count = 0
            in_string = False
            escape_next = False
            json_end = -1
            for i, char in enumerate(content):
                if escape_next:
                    escape_next = False
                    continue
                if char == '\\':
                    escape_next = True
                    continue
                if char == '"':
                    in_string = not in_string
                    continue
                if not in_string:
                    if char == '{':
                        brace_count += 1
                    elif char == '}':
                        brace_count -= 1
                        if brace_count == 0:
                            json_end = i + 1
                            break
            if json_end > 0:
                extracted = content[:json_end]
                # 验证提取的 JSON 是否有效
                try:
                    parsed = json.loads(extracted)
                    logger.info(f"成功提取并解析 JSON 对象，长度: {len(extracted)}")
                    return parsed
                except json.JSONDecodeError as e:
                    # 提取的不是有效 JSON，继续使用原内容
                    logger.warning(f"提取的 JSON 对象无效，使用原内容: {str(e)[:100]}")
                    pass

        # 尝试解析 JSON，如果失败则尝试修复常见问题
        max_attempts = 3
        for attempt in range(max_attempts):
            try:
                parsed = json.loads(content)
                if attempt > 0:
                    logger.info(f"JSON 解析在第 {attempt + 1} 次尝试后成功")
                return parsed
            except json.JSONDecodeError as e:
                if attempt < max_attempts - 1:
                    logger.warning(f"JSON 解析失败（尝试 {attempt + 1}/{max_attempts}），尝试修复: {str(e)[:100]}")

                    # 尝试修复常见的 JSON 格式问题
                    content = self._try_fix_json(content)
                    # 重新清理控制字符（修复可能引入新问题）
                    content = clean_control_chars(content)
                else:
                    logger.error(f"JSON 解析最终失败: content={content[:500]}..., error={e}")
                    raise ValueError(f"LLM 输出不是有效的 JSON: {e}") from e

    def _fix_invalid_unicode_escapes(self, content: str) -> str:
        r"""修复无效的 Unicode 转义序列。

        处理以下情况：
        1. \\u 后面不跟 4 个十六进制数字
        2. \\u 在字符串开头但没有有效的转义序列
        """
        import re

        # 首先处理内容开头就是 \u 的情况（"bad escape \u at position 0"）
        # 检查实际字符串中是否有 \u 开头
        if content.startswith('\\u'):
            # 检查后面是否是有效的 4 位 hex 数字
            # 跳过 \u 本身（2个字符），检查接下来的4个字符
            hex_part = content[2:6]
            if len(hex_part) < 4 or not all(c in '0123456789abcdefABCDEF' for c in hex_part):
                # 无效的 \u 转义，将整个 \uXXX 替换为安全的文本
                # 找到第一个非 hex 字符的位置
                valid_hex_len = 0
                for c in content[2:]:
                    if c in '0123456789abcdefABCDEF' and valid_hex_len < 4:
                        valid_hex_len += 1
                    else:
                        break
                # 将 \u 后跟无效 hex 替换为文本 \\u
                content = '\\\\u' + content[2:2+valid_hex_len] + content[2+valid_hex_len:]

        # 修复所有无效的 \u 转义序列
        def replace_invalid_unicode(match):
            # 获取完整的匹配 (\uXXX)
            full_match = match.group(0)
            # 获取 \u 后面的字符
            suffix = match.group(1)
            # 检查是否是有效的 4 位 hex 数字
            if len(suffix) >= 4 and all(c in '0123456789abcdefABCDEF' for c in suffix[:4]):
                return full_match  # 有效，保持不变
            # 无效，将 \u 替换为文本 \\u
            return '\\\\u' + suffix

        # 查找所有 \u 后跟 1-4 个字符的模式
        content = re.sub(r'\\u([0-9a-fA-F]{1,4}?)', replace_invalid_unicode, content)

        return content

    def _try_fix_json(self, content: str) -> str:
        """尝试修复常见的 JSON 格式问题。

        处理的问题：
        1. 尾随逗号
        2. 未闭合的引号/括号
        3. 多余的逗号
        """
        import re

        # 1. 移除尾随逗号（在 } 或 ] 之前）
        content = re.sub(r',(\s*[}\]])', r'\1', content)

        # 2. 尝试修复未闭合的字符串（简单情况）
        # 统计引号数量，如果是奇数则可能缺少闭合引号
        quote_count = content.count('"')
        if quote_count % 2 != 0:
            # 在末尾添加闭合引号
            content += '"'

        # 3. 确保对象/数组正确闭合
        open_braces = content.count('{') - content.count('}')
        open_brackets = content.count('[') - content.count(']')

        # 添加缺失的闭合符号
        content += '}' * open_braces
        content += ']' * open_brackets

        return content

    async def get_template_variables(self, task: EngineTask) -> dict[str, Any]:
        """获取模板变量（子类可覆盖）。"""
        return {
            "project_id": task.context.project_id if task.context else "",
            "input": task.input,
            "previous_results": task.context.previous_results if task.context else {},
        }
