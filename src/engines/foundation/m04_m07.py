"""M04-M07 基础设定引擎（合并文件）。"""

import logging
from typing import Any

from src.engines import JSONOutputEngine, EngineTask, register_engine
from src.engines.task import EngineCategory

logger = logging.getLogger(__name__)


@register_engine
class M04CultivationSystemEngine(JSONOutputEngine):
    """M04 修炼体系引擎。"""

    engine_id = "engine.cultivation-system"
    engine_name = "M04 修炼体系引擎"
    engine_version = "1.0.0"
    engine_description = "构建可持续的升级系统，确保每100章都有突破感"
    category = EngineCategory.FOUNDATION
    dependencies = ["engine.world-rules"]

    default_model = "qwen-plus"
    default_temperature = 0.7
    default_max_tokens = 4096

    template_name = "foundation/m04_cultivation_system.jinja2"

    async def validate_input(self, task: EngineTask) -> None:
        await super().validate_input(task)
        if task.context is None:
            raise ValueError("缺少任务上下文")
        if not task.context.get_previous_result("engine.world-rules"):
            raise ValueError("缺少 M03 引擎的输出")

    async def get_template_variables(self, task: EngineTask) -> dict[str, Any]:
        variables = await super().get_template_variables(task)
        if task.context is None:
            raise ValueError("缺少任务上下文")
        variables["world_rules"] = task.context.get_previous_result("engine.world-rules")
        variables["user_preferences"] = task.input
        return variables


@register_engine
class M05GoldenFingerEngine(JSONOutputEngine):
    """M05 金手指引擎。"""

    engine_id = "engine.golden-finger"
    engine_name = "M05 金手指引擎"
    engine_version = "1.0.0"
    engine_description = "设计主角的核心外挂，持续升级但有明确限制"
    category = EngineCategory.FOUNDATION
    dependencies = ["engine.world-rules", "engine.cultivation-system"]

    default_model = "qwen-plus"
    default_temperature = 0.7
    default_max_tokens = 4096

    template_name = "foundation/m05_golden_finger.jinja2"

    async def validate_input(self, task: EngineTask) -> None:
        await super().validate_input(task)
        if task.context is None:
            raise ValueError("缺少任务上下文")
        for dep in self.dependencies:
            if not task.context.get_previous_result(dep):
                raise ValueError(f"缺少依赖引擎的输出: {dep}")

    async def get_template_variables(self, task: EngineTask) -> dict[str, Any]:
        variables = await super().get_template_variables(task)
        if task.context is None:
            raise ValueError("缺少任务上下文")
        variables["world_rules"] = task.context.get_previous_result("engine.world-rules")
        variables["cultivation_system"] = task.context.get_previous_result("engine.cultivation-system")
        variables["user_preferences"] = task.input
        return variables


@register_engine
class M06ArtifactsEngine(JSONOutputEngine):
    """M06 功法法宝引擎。"""

    engine_id = "engine.artifacts"
    engine_name = "M06 功法法宝引擎"
    engine_version = "1.0.0"
    engine_description = "构建可写的装备系统，为战斗和探索提供变数"
    category = EngineCategory.FOUNDATION
    dependencies = ["engine.cultivation-system"]

    default_model = "qwen-plus"
    default_temperature = 0.7
    default_max_tokens = 4096

    template_name = "foundation/m06_artifacts.jinja2"

    async def validate_input(self, task: EngineTask) -> None:
        await super().validate_input(task)
        if task.context is None:
            raise ValueError("缺少任务上下文")
        if not task.context.get_previous_result("engine.cultivation-system"):
            raise ValueError("缺少 M04 引擎的输出")

    async def get_template_variables(self, task: EngineTask) -> dict[str, Any]:
        variables = await super().get_template_variables(task)
        if task.context is None:
            raise ValueError("缺少任务上下文")
        variables["cultivation_system"] = task.context.get_previous_result("engine.cultivation-system")
        variables["user_preferences"] = task.input
        return variables


@register_engine
class M07FactionEngine(JSONOutputEngine):
    """M07 势力结构引擎。"""

    engine_id = "engine.faction"
    engine_name = "M07 势力结构引擎"
    engine_version = "1.0.0"
    engine_description = "建立冲突的来源地图，为故事提供持续的敌人和盟友"
    category = EngineCategory.FOUNDATION
    dependencies = ["engine.world-rules", "engine.cultivation-system"]

    default_model = "qwen-plus"
    default_temperature = 0.7
    default_max_tokens = 4096

    template_name = "foundation/m07_faction.jinja2"

    async def validate_input(self, task: EngineTask) -> None:
        await super().validate_input(task)
        if task.context is None:
            raise ValueError("缺少任务上下文")
        for dep in self.dependencies:
            if not task.context.get_previous_result(dep):
                raise ValueError(f"缺少依赖引擎的输出: {dep}")

    async def get_template_variables(self, task: EngineTask) -> dict[str, Any]:
        variables = await super().get_template_variables(task)
        if task.context is None:
            raise ValueError("缺少任务上下文")
        variables["world_rules"] = task.context.get_previous_result("engine.world-rules")
        variables["cultivation_system"] = task.context.get_previous_result("engine.cultivation-system")
        variables["user_preferences"] = task.input
        return variables
