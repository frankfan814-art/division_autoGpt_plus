"""M01 项目定位与约束定义引擎。"""

import logging
from typing import Any

from src.engines import JSONOutputEngine, EngineTask, register_engine
from src.engines.task import EngineCategory

logger = logging.getLogger(__name__)


@register_engine
class M01ProjectPositioningEngine(JSONOutputEngine):
    """
    M01 项目定位与约束定义引擎。

    功能：
    - 分析用户偏好，生成项目配置
    - 定义创作边界和约束条件
    - 为后续引擎提供基础框架

    输入：
    - 用户偏好（题材、受众、篇幅等）

    输出：
    - 完整的项目配置（JSON 格式）
    """

    # 引擎元信息
    engine_id = "engine.project-positioning"
    engine_name = "M01 项目定位引擎"
    engine_version = "1.0.0"
    engine_description = "定义项目的基本属性和创作边界，为后续所有设定提供基础框架"
    category = EngineCategory.FOUNDATION
    dependencies = []  # 无依赖

    # 默认模型配置
    default_model = "qwen-plus"
    default_temperature = 0.7
    default_max_tokens = 4096

    # Prompt 模板
    template_name = "foundation/m01_project_positioning.jinja2"

    async def validate_input(self, task: EngineTask) -> None:
        """验证任务输入。"""
        await super().validate_input(task)

        input_data = task.input

        # 验证可选字段
        if "genre" in input_data and input_data["genre"]:
            valid_genres = [
                "东方玄幻", "仙侠", "修真", "西方奇幻",
                "都市异能", "科幻", "游戏", "其他"
            ]
            if input_data["genre"] not in valid_genres:
                logger.warning(f"未知题材: {input_data['genre']}，将使用默认配置")

        # 验证篇幅配置
        if "scale" in input_data and input_data["scale"]:
            scale = input_data["scale"]
            if "total_chapters" in scale:
                chapters = scale["total_chapters"]
                if not isinstance(chapters, int) or chapters < 100 or chapters > 10000:
                    raise ValueError(f"章节数必须在 100-10000 之间: {chapters}")

            if "words_per_chapter" in scale:
                words = scale["words_per_chapter"]
                if not isinstance(words, int) or words < 1000 or words > 10000:
                    raise ValueError(f"单章字数必须在 1000-10000 之间: {words}")

    async def get_template_variables(self, task: EngineTask) -> dict[str, Any]:
        """获取模板变量。"""
        variables = await super().get_template_variables(task)

        # 添加用户偏好
        variables["user_preferences"] = task.input

        return variables

    async def post_process(self, parsed: dict[str, Any], task: EngineTask) -> dict[str, Any]:
        """后处理生成的配置。"""
        data = parsed.get("data", {})

        # 计算衍生值
        if "scale" in data:
            scale = data["scale"]
            # 计算总字数
            if "total_chapters" in scale and "words_per_chapter" in scale:
                scale["total_words"] = scale["total_chapters"] * scale["words_per_chapter"]

            # 计算预计天数
            if "update_schedule" in scale:
                schedule = scale["update_schedule"]
                if "chapters_per_day" in schedule and "total_chapters" in scale:
                    chapters_per_day = schedule["chapters_per_day"] or 2
                    total_chapters = scale["total_chapters"]
                    schedule["expected_duration_days"] = max(1, total_chapters // chapters_per_day)

        # 添加默认值
        if "genre" in data and not data["genre"].get("tags"):
            genre = data["genre"]
            primary = genre.get("primary", "玄幻")
            # 根据主类型添加默认标签
            default_tags = {
                "东方玄幻": ["热血", "升级", "异界"],
                "仙侠": ["修仙", "长生", "问道"],
                "修真": ["悟道", "渡劫", "成仙"],
                "西方奇幻": ["魔法", "巨龙", "冒险"],
            }
            genre["tags"] = default_tags.get(primary, ["玄幻"])

        logger.info(f"M01 配置生成完成: genre={data.get('genre', {}).get('primary')}")
        return parsed
