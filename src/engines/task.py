"""引擎任务与结果模型。"""

import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class EngineCategory(str, Enum):
    """引擎分类。"""

    FOUNDATION = "foundation"  # 基础设定引擎（M01-M07）
    PLANNING = "planning"  # 规划引擎（M08-M12）
    GENERATION = "generation"  # 生成引擎（M13-M14）
    ORCHESTRATION = "orchestration"  # 编排引擎


@dataclass
class TaskContext:
    """任务上下文。"""

    project_id: str
    chapter_number: int | None = None
    previous_results: dict[str, Any] = field(default_factory=dict)
    shared_state: dict[str, Any] = field(default_factory=dict)
    metadata: dict[str, Any] = field(default_factory=dict)

    def get_previous_result(self, engine_id: str) -> Any:
        """获取指定引擎的上一次结果。"""
        return self.previous_results.get(engine_id)

    def set_previous_result(self, engine_id: str, result: Any) -> None:
        """设置指定引擎的上一次结果。"""
        self.previous_results[engine_id] = result

    def set_shared_state(self, key: str, value: Any) -> None:
        """设置共享状态。"""
        self.shared_state[key] = value

    def get_shared_state(self, key: str, default: Any = None) -> Any:
        """获取共享状态。"""
        return self.shared_state.get(key, default)


@dataclass
class ExecutionMetrics:
    """执行指标。"""

    start_time: float = field(default_factory=time.time)
    end_time: float | None = None
    duration: float | None = None
    llm_calls: int = 0
    token_usage: dict[str, int] = field(default_factory=lambda: {"prompt": 0, "completion": 0})
    memory_used: int | None = None

    def finish(self) -> None:
        """标记任务完成。"""
        self.end_time = time.time()
        self.duration = self.end_time - self.start_time

    def add_llm_call(self, prompt_tokens: int, completion_tokens: int) -> None:
        """添加 LLM 调用记录。"""
        self.llm_calls += 1
        self.token_usage["prompt"] += prompt_tokens
        self.token_usage["completion"] += completion_tokens


@dataclass
class EngineTask:
    """引擎任务。"""

    task_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    type: str = "default"
    input: dict[str, Any] = field(default_factory=dict)
    context: TaskContext | None = None
    priority: int = 5
    timeout: int | None = None
    model_config: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def create(cls, project_id: str, **kwargs) -> "EngineTask":
        """创建新任务的便捷方法。"""
        context = TaskContext(project_id=project_id)
        return cls(context=context, **kwargs)


@dataclass
class Artifact:
    """输出产物。"""

    type: str  # 设定/章节/报告等
    content: Any
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class EngineResult:
    """引擎执行结果。"""

    task_id: str
    engine_id: str
    success: bool
    output: dict[str, Any] | None = None
    artifacts: list[Artifact] = field(default_factory=list)
    error: str | None = None
    metrics: ExecutionMetrics = field(default_factory=ExecutionMetrics)
    raw_output: str | None = None  # LLM 原始输出

    @classmethod
    def success_result(
        cls,
        task_id: str,
        engine_id: str,
        output: dict[str, Any],
        artifacts: list[Artifact] | None = None,
        metrics: ExecutionMetrics | None = None,
        raw_output: str | None = None,
    ) -> "EngineResult":
        """创建成功结果。"""
        return cls(
            task_id=task_id,
            engine_id=engine_id,
            success=True,
            output=output,
            artifacts=artifacts or [],
            metrics=metrics or ExecutionMetrics(),
            raw_output=raw_output,
        )

    @classmethod
    def failure_result(
        cls,
        task_id: str,
        engine_id: str,
        error: str,
        metrics: ExecutionMetrics | None = None,
    ) -> "EngineResult":
        """创建失败结果。"""
        return cls(
            task_id=task_id,
            engine_id=engine_id,
            success=False,
            error=error,
            metrics=metrics or ExecutionMetrics(),
        )


@dataclass
class PromptSection:
    """Prompt 章节。"""

    title: str
    content: str
    order: int = 0
    required: bool = True
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class PromptConfig:
    """Prompt 配置。"""

    system_template: str | None = None
    context_template: str | None = None
    task_template: str | None = None
    sections: list[PromptSection] = field(default_factory=list)
    max_tokens: int = 4096
    temperature: float = 0.7

    def add_section(self, title: str, content: str, order: int = 0, required: bool = True) -> None:
        """添加 Prompt 章节。"""
        section = PromptSection(
            title=title,
            content=content,
            order=order,
            required=required,
        )
        self.sections.append(section)

    def get_sections(self) -> list[PromptSection]:
        """获取排序后的章节列表。"""
        return sorted(self.sections, key=lambda s: s.order)


@dataclass
class PromptResult:
    """Prompt 构建结果。"""

    messages: list[dict[str, str]]
    system_message: str | None = None
    context_message: str | None = None
    task_message: str | None = None
    token_count: int | None = None

    @property
    def content(self) -> str:
        """获取完整的 prompt 内容（用于向后兼容）。

        将系统消息、上下文消息和任务消息组合成完整的 prompt 文本。
        """
        parts = []
        if self.system_message:
            parts.append(self.system_message)
        if self.context_message:
            parts.append(self.context_message)
        if self.task_message:
            parts.append(self.task_message)
        return "\n\n".join(parts)


# ========== 别名类（用于向后兼容和测试） ==========

# EngineContext 是 TaskContext 的别名
EngineContext = TaskContext
