"""引擎模块 - 导出核心接口。"""

from src.engines.base import BaseEngine, SimpleEngine, JSONOutputEngine
from src.engines.registry import EngineRegistry, register_engine, get_registry
from src.engines.task import (
    EngineCategory,
    EngineTask,
    EngineResult,
    TaskContext,
    ExecutionMetrics,
    Artifact,
    PromptResult,
    PromptSection,
    PromptConfig,
)

# 导入所有引擎模块以触发注册
# 基础设定层 (M01-M07)
from src.engines.foundation import (
    m01_project_positioning,
    m02_story_theme,
    m03_world_rules,
    m04_m07,
)

# 规划层 (M08-M12)
from src.engines.planning import (
    m08_m12,
    m09a_overall_outline,
)

# 生成层 (M13-M14)
from src.engines.generation import (
    m13_m14,
)

__all__ = [
    # 引擎基类
    "BaseEngine",
    "SimpleEngine",
    "JSONOutputEngine",
    # 注册系统
    "EngineRegistry",
    "register_engine",
    "get_registry",
    # 任务模型
    "EngineCategory",
    "EngineTask",
    "EngineResult",
    "TaskContext",
    "ExecutionMetrics",
    "Artifact",
    "PromptResult",
    "PromptSection",
    "PromptConfig",
]
