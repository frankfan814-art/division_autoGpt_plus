"""Prompt 构建器 - 三层 Prompt 结构（System/Context/Task）。"""

import json
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from jinja2 import (
    Environment,
    FileSystemLoader,
    StrictUndefined,
    Template,
    TemplateError,
)

from src.config import settings
from src.engines.task import PromptResult

logger = logging.getLogger(__name__)

# 模板目录路径
PROMPTS_DIR = Path(__file__).parent
BASE_TEMPLATES_DIR = PROMPTS_DIR / "_base"
FOUNDATION_TEMPLATES_DIR = PROMPTS_DIR / "foundation"
PLANNING_TEMPLATES_DIR = PROMPTS_DIR / "planning"
GENERATION_TEMPLATES_DIR = PROMPTS_DIR / "generation"
SHARED_TEMPLATES_DIR = PROMPTS_DIR / "shared"
FEW_SHOT_DIR = PROMPTS_DIR / "few_shot"


@dataclass
class PromptSection:
    """Prompt 章节。"""

    template_name: str
    variables: dict[str, Any] = field(default_factory=dict)
    required: bool = True


@dataclass
class PromptConfig:
    """Prompt 配置。"""

    system_section: PromptSection | None = None
    context_section: PromptSection | None = None
    task_section: PromptSection | None = None
    output_format_section: PromptSection | None = None
    restrictions_section: PromptSection | None = None
    few_shot_examples: list[dict[str, Any]] | None = None
    max_tokens: int | None = None


class PromptBuilder:
    """
    Prompt 构建器 - 支持三层 Prompt 结构。

    三层结构：
    1. System: 角色定义、能力边界、输出格式要求
    2. Context: 项目设定、前置引擎输出、检索到的相关内容
    3. Task: 具体任务描述、参数、约束条件
    """

    def __init__(
        self,
        template_dir: Path | None = None,
        strict_undefined: bool = True,
    ) -> None:
        """
        初始化 Prompt 构建器。

        Args:
            template_dir: 自定义模板目录
            strict_undefined: 是否严格检查未定义变量
        """
        self.template_dir = template_dir or PROMPTS_DIR
        self.strict_undefined = strict_undefined

        # 创建 Jinja2 环境
        undefined = StrictUndefined
        self.env = Environment(
            loader=FileSystemLoader([self.template_dir, BASE_TEMPLATES_DIR]),
            undefined=undefined,
            trim_blocks=True,
            lstrip_blocks=True,
        )

        # 注册自定义过滤器
        self._register_filters()

    def _register_filters(self) -> None:
        """注册自定义 Jinja2 过滤器。"""

        def to_json_filter(value: Any) -> str:
            """转换为 JSON 字符串。"""
            return json.dumps(value, ensure_ascii=False)

        def to_bullet_filter(items: list[str], prefix: str = "- ") -> str:
            """转换为项目符号列表。"""
            return "\n".join(f"{prefix}{item}" for item in items)

        self.env.filters["to_json"] = to_json_filter
        self.env.filters["to_bullet"] = to_bullet_filter

    def build(
        self,
        config: PromptConfig,
        additional_context: dict[str, Any] | None = None,
    ) -> PromptResult:
        """
        构建 Prompt。

        Args:
            config: Prompt 配置
            additional_context: 额外的上下文变量

        Returns:
            PromptResult
        """
        context = additional_context or {}

        messages: list[dict[str, str]] = []
        system_message: str | None = None
        context_message: str | None = None
        task_message: str | None = None

        # 1. System 层：角色定义、输出格式、约束条件
        system_parts = []

        if config.system_section:
            try:
                system_content = self._render_template(
                    config.system_section.template_name,
                    {**context, **config.system_section.variables},
                )
                system_parts.append(system_content)
            except TemplateError as e:
                if config.system_section.required:
                    raise
                logger.warning(f"System 模板渲染失败（非必需）: {e}")

        if config.output_format_section:
            try:
                format_content = self._render_template(
                    config.output_format_section.template_name,
                    {**context, **config.output_format_section.variables},
                )
                system_parts.append(format_content)
            except TemplateError as e:
                if config.output_format_section.required:
                    raise
                logger.warning(f"Output Format 模板渲染失败（非必需）: {e}")

        if config.restrictions_section:
            try:
                restrictions_content = self._render_template(
                    config.restrictions_section.template_name,
                    {**context, **config.restrictions_section.variables},
                )
                system_parts.append(restrictions_content)
            except TemplateError as e:
                if config.restrictions_section.required:
                    raise
                logger.warning(f"Restrictions 模板渲染失败（非必需）: {e}")

        if system_parts:
            system_message = "\n\n".join(system_parts)
            messages.append({"role": "system", "content": system_message})

        # 2. Context 层：项目设定、前置输出、检索内容
        if config.context_section:
            try:
                context_content = self._render_template(
                    config.context_section.template_name,
                    {**context, **config.context_section.variables},
                )
                context_message = context_content
                messages.append({"role": "user", "content": context_message})
            except TemplateError as e:
                if config.context_section.required:
                    raise
                logger.warning(f"Context 模板渲染失败（非必需）: {e}")

        # 3. Task 层：具体任务
        if config.task_section:
            try:
                task_content = self._render_template(
                    config.task_section.template_name,
                    {**context, **config.task_section.variables},
                )
                task_message = task_content
                messages.append({"role": "user", "content": task_content})
            except TemplateError as e:
                if config.task_section.required:
                    raise
                logger.warning(f"Task 模板渲染失败（非必需）: {e}")

        # 4. Few-Shot 示例
        if config.few_shot_examples:
            for example in config.few_shot_examples:
                messages.append({"role": "user", "content": example.get("input", "")})
                messages.append({"role": "assistant", "content": example.get("output", "")})

        return PromptResult(
            messages=messages,
            system_message=system_message,
            context_message=context_message,
            task_message=task_message,
        )

    def _render_template(self, template_name: str, context: dict[str, Any]) -> str:
        """
        渲染单个模板。

        Args:
            template_name: 模板名称（相对路径）
            context: 模板变量

        Returns:
            渲染后的内容
        """
        try:
            template = self.env.get_template(template_name)
            return template.render(**context)
        except TemplateError as e:
            logger.error(f"模板渲染失败: template={template_name}, error={e}")
            raise

    def build_simple(
        self,
        system_template: str,
        task_template: str,
        context: dict[str, Any],
    ) -> PromptResult:
        """
        简化的 Prompt 构建方法。

        Args:
            system_template: 系统提示模板
            task_template: 任务提示模板
            context: 模板变量

        Returns:
            PromptResult
        """
        config = PromptConfig(
            system_section=PromptSection(template_name=system_template),
            task_section=PromptSection(template_name=task_template),
        )
        return self.build(config, context)

    def count_tokens(self, messages: list[dict[str, str]]) -> int:
        """
        估算 Prompt 的 token 数量。

        使用 Qwen tokenizer 进行准确计数，回退到 tiktoken 或字符估算。

        Args:
            messages: 消息列表

        Returns:
            估算的 token 数量
        """
        from src.utils.token_counter import get_token_counter

        counter = get_token_counter()
        return counter.count_messages_tokens(messages)

    def load_template(self, template_name: str) -> Template:
        """
        加载模板对象。

        Args:
            template_name: 模板名称

        Returns:
            Template 对象
        """
        return self.env.get_template(template_name)


# 全局单例实例
_prompt_builder: PromptBuilder | None = None


def get_prompt_builder() -> PromptBuilder:
    """获取全局 Prompt 构建器实例。"""
    global _prompt_builder
    if _prompt_builder is None:
        _prompt_builder = PromptBuilder()
    return _prompt_builder
