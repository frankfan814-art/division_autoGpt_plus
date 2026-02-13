"""引擎参数配置 - 按任务类型优化 LLM 参数。

根据不同引擎的任务复杂度，预定义最优的模型和参数配置。
"""

from dataclasses import dataclass
from enum import Enum
from typing import Any

from src.config import settings


class TaskComplexity(str, Enum):
    """任务复杂度。"""

    SIMPLE = "simple"  # 简单任务（分类、提取）
    MEDIUM = "medium"  # 中等任务（生成、转换）
    COMPLEX = "complex"  # 复杂任务（推理、创作）
    CREATIVE = "creative"  # 创意任务（小说、诗歌）


@dataclass
class EngineParameterConfig:
    """引擎参数配置。"""

    model: str
    temperature: float
    max_tokens: int
    top_p: float
    complexity: TaskComplexity
    description: str = ""

    def to_dict(self) -> dict[str, Any]:
        """
        转换为字典。

        Returns:
            参数字典
        """
        return {
            "model": self.model,
            "temperature": self.temperature,
            "max_tokens": self.max_tokens,
            "top_p": self.top_p,
        }


# 预定义引擎配置
ENGINE_CONFIGS: dict[str, EngineParameterConfig] = {
    # 基础设定层（M01-M07）
    "engine.project-positioning": EngineParameterConfig(
        model="qwen-plus",
        temperature=0.7,
        max_tokens=2500,  # 降低 40%
        top_p=0.9,
        complexity=TaskComplexity.MEDIUM,
        description="项目定位与约束定义",
    ),
    "engine.story-theme": EngineParameterConfig(
        model="qwen-plus",
        temperature=0.8,
        max_tokens=2000,
        top_p=0.9,
        complexity=TaskComplexity.CREATIVE,
        description="故事母题与冲突引擎",
    ),
    "engine.world-rules": EngineParameterConfig(
        model="qwen-plus",
        temperature=0.6,
        max_tokens=3000,
        top_p=0.9,
        complexity=TaskComplexity.COMPLEX,
        description="世界观底层规则生成器",
    ),
    "engine.cultivation-system": EngineParameterConfig(
        model="qwen-plus",
        temperature=0.7,
        max_tokens=3500,
        top_p=0.9,
        complexity=TaskComplexity.COMPLEX,
        description="修炼体系生成器",
    ),
    "engine.golden-finger": EngineParameterConfig(
        model="qwen-plus",
        temperature=0.8,
        max_tokens=2500,
        top_p=0.95,
        complexity=TaskComplexity.CREATIVE,
        description="金手指系统生成器",
    ),
    "engine.artifacts": EngineParameterConfig(
        model="qwen-plus",
        temperature=0.7,
        max_tokens=3000,
        top_p=0.9,
        complexity=TaskComplexity.MEDIUM,
        description="功法与法宝体系生成器",
    ),
    "engine.faction": EngineParameterConfig(
        model="qwen-plus",
        temperature=0.7,
        max_tokens=3000,
        top_p=0.9,
        complexity=TaskComplexity.MEDIUM,
        description="势力结构与社会架构生成器",
    ),

    # 规划层（M08-M12）
    "engine.timeline": EngineParameterConfig(
        model="qwen-plus",
        temperature=0.6,
        max_tokens=3500,
        top_p=0.9,
        complexity=TaskComplexity.COMPLEX,
        description="主线时间轴生成器",
    ),
    "engine.volume-structure": EngineParameterConfig(
        model="qwen-plus",
        temperature=0.7,
        max_tokens=3000,
        top_p=0.9,
        complexity=TaskComplexity.MEDIUM,
        description="分卷结构与模块划分生成器",
    ),
    "engine.overall-outline": EngineParameterConfig(
        model="qwen3-max",  # 使用创意模型
        temperature=0.8,
        max_tokens=4000,
        top_p=0.95,
        complexity=TaskComplexity.CREATIVE,
        description="整体大纲生成器",
    ),
    "engine.character-state": EngineParameterConfig(
        model="qwen-plus",
        temperature=0.6,
        max_tokens=2500,
        top_p=0.9,
        complexity=TaskComplexity.MEDIUM,
        description="人物状态机生成器",
    ),
    "engine.foreshadowing": EngineParameterConfig(
        model="qwen-plus",
        temperature=0.7,
        max_tokens=3000,
        top_p=0.9,
        complexity=TaskComplexity.COMPLEX,
        description="伏笔埋设与回收系统",
    ),
    "engine.chapter-spec": EngineParameterConfig(
        model="qwen-plus",
        temperature=0.7,
        max_tokens=2000,
        top_p=0.9,
        complexity=TaskComplexity.MEDIUM,
        description="章节生成规格定义",
    ),

    # 生成层（M13-M14）
    "engine.chapter-skeleton": EngineParameterConfig(
        model="qwen-plus",
        temperature=0.8,
        max_tokens=3500,
        top_p=0.95,
        complexity=TaskComplexity.CREATIVE,
        description="章节骨架生成",
    ),
    "engine.chapter-content": EngineParameterConfig(
        model="qwen3-max",  # 使用创意模型
        temperature=0.9,
        max_tokens=4000,
        top_p=0.95,
        complexity=TaskComplexity.CREATIVE,
        description="章节内容生成",
    ),
    "engine.quality-review": EngineParameterConfig(
        model="qwen-plus",
        temperature=0.5,  # 低温度，更确定
        max_tokens=2000,
        top_p=0.9,
        complexity=TaskComplexity.MEDIUM,
        description="质量审核与迭代修正",
    ),
}


def get_engine_config(engine_id: str) -> EngineParameterConfig | None:
    """
    获取引擎配置。

    Args:
        engine_id: 引擎 ID

    Returns:
        引擎参数配置，如果未找到则返回 None
    """
    return ENGINE_CONFIGS.get(engine_id)


def get_model_for_engine(engine_id: str) -> str:
    """
    获取引擎推荐的模型。

    Args:
        engine_id: 引擎 ID

    Returns:
        模型名称
    """
    config = get_engine_config(engine_id)
    return config.model if config else settings.LLM_DEFAULT_MODEL


def get_max_tokens_for_engine(engine_id: str) -> int:
    """
    获取引擎推荐的 max_tokens。

    Args:
        engine_id: 引擎 ID

    Returns:
        max_tokens 值
    """
    config = get_engine_config(engine_id)
    return config.max_tokens if config else 4096


def get_all_engine_configs() -> dict[str, EngineParameterConfig]:
    """
    获取所有引擎配置。

    Returns:
        引擎配置字典
    """
    return ENGINE_CONFIGS.copy()


def get_config_summary() -> list[dict[str, Any]]:
    """
    获取配置摘要。

    Returns:
        配置摘要列表
    """
    summary = []
    for engine_id, config in ENGINE_CONFIGS.items():
        summary.append({
            "engine_id": engine_id,
            "model": config.model,
            "temperature": config.temperature,
            "max_tokens": config.max_tokens,
            "complexity": config.complexity.value,
            "description": config.description,
        })
    return summary
