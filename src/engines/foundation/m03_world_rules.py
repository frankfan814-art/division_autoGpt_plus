"""M03 世界观底层规则引擎。"""

import logging
from typing import Any

from src.engines import JSONOutputEngine, EngineTask, register_engine
from src.engines.task import EngineCategory

logger = logging.getLogger(__name__)


@register_engine
class M03WorldRulesEngine(JSONOutputEngine):
    """
    M03 世界观底层规则引擎。

    功能：
    - 建立世界物理定律
    - 定义力量体系基础
    - 设置世界边界条件

    输入：
    - M01 项目配置
    - M02 故事主题

    输出：
    - 世界规则集（JSON 格式）
    """

    engine_id = "engine.world-rules"
    engine_name = "M03 世界规则引擎"
    engine_version = "1.0.0"
    engine_description = "建立不可违背的世界物理定律和力量体系基础"
    category = EngineCategory.FOUNDATION
    dependencies = ["engine.project-positioning", "engine.story-theme"]

    default_model = "qwen-plus"
    default_temperature = 0.7
    default_max_tokens = 4096

    template_name = "foundation/m03_world_rules.jinja2"

    async def validate_input(self, task: EngineTask) -> None:
        """验证任务输入。"""
        await super().validate_input(task)
        # 检查依赖
        if task.context is None:
            raise ValueError("缺少任务上下文")
        for dep in self.dependencies:
            if not task.context.get_previous_result(dep):
                raise ValueError(f"缺少依赖引擎的输出: {dep}")

    async def get_template_variables(self, task: EngineTask) -> dict[str, Any]:
        """获取模板变量。"""
        variables = await super().get_template_variables(task)
        if task.context is None:
            raise ValueError("缺少任务上下文")
        for dep in self.dependencies:
            # 将引擎 ID 转换为模板变量名（engine.project-positioning -> project_positioning）
            var_name = dep.replace("engine.", "").replace("-", "_")
            variables[var_name] = task.context.get_previous_result(dep)
        variables["user_preferences"] = task.input
        return variables

    async def post_process(self, parsed: dict[str, Any], task: EngineTask) -> dict[str, Any]:
        """后处理。"""
        logger.info(f"M03 世界规则生成完成")
        return parsed
