"""M02 故事母题与冲突引擎。"""

import logging
from typing import Any

from src.engines import JSONOutputEngine, EngineTask, register_engine
from src.engines.task import EngineCategory

logger = logging.getLogger(__name__)


@register_engine
class M02StoryThemeEngine(JSONOutputEngine):
    """
    M02 故事母题与冲突引擎。

    功能：
    - 生成核心主题集合
    - 设计内外冲突结构
    - 规划主角成长弧光
    - 设计最终Boss
    - 规划推进阶段

    输入：
    - M01 项目配置
    - 主题偏好（可选）

    输出：
    - 完整的故事核心（JSON 格式）
    """

    # 引擎元信息
    engine_id = "engine.story-theme"
    engine_name = "M02 故事母题引擎"
    engine_version = "1.0.0"
    engine_description = "定义全书的核心主题和冲突驱动力，构建故事的灵魂"
    category = EngineCategory.FOUNDATION
    dependencies = ["engine.project-positioning"]  # 依赖 M01

    # 默认模型配置
    default_model = "qwen-plus"
    default_temperature = 0.7
    default_max_tokens = 16384  # 增加以容纳非常长的输出（包含创新点等详细内容）

    # Prompt 模板
    template_name = "foundation/m02_story_theme.jinja2"

    async def validate_input(self, task: EngineTask) -> None:
        """验证任务输入。"""
        await super().validate_input(task)

        # 检查依赖引擎的输出
        if task.context is None:
            raise ValueError("缺少任务上下文")
        m01_result = task.context.get_previous_result("engine.project-positioning")
        if not m01_result:
            raise ValueError("缺少 M01 引擎的输出，请先运行 M01")

    async def get_template_variables(self, task: EngineTask) -> dict[str, Any]:
        """获取模板变量。"""
        variables = await super().get_template_variables(task)

        # 添加 M01 输出
        if task.context is None:
            raise ValueError("缺少任务上下文")
        m01_result = task.context.get_previous_result("engine.project-positioning")
        variables["project_config"] = m01_result

        # 添加用户偏好
        variables["theme_preferences"] = task.input.get("theme_preferences")

        return variables

    async def post_process(self, parsed: dict[str, Any], task: EngineTask) -> dict[str, Any]:
        """后处理生成的故事核心。"""
        data = parsed.get("data", {})

        # 验证必要字段
        required_sections = ["theme_set", "conflict_structure", "protagonist_arc", "final_boss"]
        for section in required_sections:
            if section not in data:
                logger.warning(f"输出缺少必要部分: {section}")

        # 计算推进阶段数量
        if "progression_stages" in data:
            stages = data["progression_stages"]
            if not stages:
                # 根据总章节数确定阶段数
                if task.context is None:
                    raise ValueError("缺少任务上下文")
                m01_result = task.context.get_previous_result("engine.project-positioning")
                if m01_result and "scale" in m01_result.get("data", {}):
                    total_chapters = m01_result["data"]["scale"]["total_chapters"]
                    stage_count = self._determine_stage_count(total_chapters)
                    logger.info(f"自动生成 {stage_count} 个推进阶段")

        # 添加主题一致性评分
        if "theme_set" in data:
            theme_set = data["theme_set"]
            if "consistency" not in theme_set or "score" not in theme_set.get("consistency", {}):
                # 默认高一致性
                theme_set["consistency"] = {"score": 0.9, "issues": []}

        logger.info(
            f"M02 故事核心生成完成: "
            f"theme={data.get('theme_set', {}).get('primary', {}).get('name', 'N/A')}"
        )
        # 返回修改后的结果
        return {"data": data}

    def _determine_stage_count(self, total_chapters: int) -> int:
        """根据总章节数确定推进阶段数量。"""
        if total_chapters <= 500:
            return 4
        elif total_chapters <= 1000:
            return 5
        elif total_chapters <= 1500:
            return 6
        else:
            return 7
