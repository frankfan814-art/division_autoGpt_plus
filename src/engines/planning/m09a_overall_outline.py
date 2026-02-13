"""M09a 整体大纲引擎 - 生成全书整体大纲。

这是 M09 分卷结构引擎的扩展模块，用于生成更详细的全书整体大纲。
"""

import logging
from typing import Any

from src.engines.base import BaseEngine
from src.engines.task import EngineTask, EngineResult

logger = logging.getLogger(__name__)


class M09aOverallOutlineEngine(BaseEngine):
    """M09a 整体大纲引擎。

    功能：
    - 基于 M08 时间轴和 M09 分卷结构，生成全书整体大纲
    - 整合各卷的情节线，确保主线连贯
    - 为每一卷生成详细的章节规划框架
    - 输出可用于后续章节生成的大纲数据
    """

    engine_id = "engine.overall-outline"
    engine_name = "M09a 整体大纲引擎"
    engine_category = "planning"

    # 依赖 M08（时间轴）和 M09（分卷结构）
    dependencies = ["engine.timeline", "engine.volume-structure"]

    async def build_prompt(self, task: EngineTask) -> Any:
        """构建整体大纲生成的 Prompt。"""
        # 获取前置引擎的输出
        timeline_data = task.context.get_previous_result("engine.timeline")
        volume_data = task.context.get_previous_result("engine.volume-structure")

        # 项目配置
        project_config = task.context.get_shared_state("project")
        world_rules = task.context.get_previous_result("engine.world-rules")

        prompt_data = {
            "project": {
                "genre": project_config.get("genre", {}) if project_config else {},
                "target_chapters": project_config.get("target_chapters", 2000) if project_config else 2000,
                "style": project_config.get("style", {}) if project_config else {},
            },
            "timeline": timeline_data.get("data", {}) if timeline_data else {},
            "volumes": volume_data.get("data", {}).get("volumes", []) if volume_data else [],
            "world_rules": world_rules.get("data", {}) if world_rules else {},
        }

        return await self.prompt_builder.build(
            template_name="overall_outline",
            data=prompt_data,
        )

    async def parse_output(self, output: str, task: EngineTask) -> Any:
        """解析 LLM 输出。"""
        import json

        try:
            return json.loads(output)
        except json.JSONDecodeError:
            # 尝试提取 JSON 代码块
            import re

            json_match = re.search(r"```json\s*(\{.*?\})\s*```", output, re.DOTALL)
            if json_match:
                return json.loads(json_match.group(1))

            # 尝试直接匹配 JSON 对象
            json_match = re.search(r"\{.*\}", output, re.DOTALL)
            if json_match:
                return json.loads(json_match.group(0))

            raise ValueError(f"无法解析 LLM 输出为 JSON: {output[:200]}...")

    async def post_process(self, parsed: Any, task: EngineTask) -> Any:
        """后处理 - 验证并补全大纲。"""
        data = parsed.get("data", {})

        # 验证必需字段
        if "volumes" not in data:
            raise ValueError("大纲输出缺少 volumes 字段")

        # 补全卷级统计
        total_chapters = 0
        total_words = 0

        for volume in data["volumes"]:
            volume_chapters = volume.get("chapter_count", 0)
            volume_words = volume.get("estimated_words", 0)

            total_chapters += volume_chapters
            total_words += volume_words

            # 添加卷统计
            volume["cumulative_start_chapter"] = total_chapters - volume_chapters + 1
            volume["cumulative_end_chapter"] = total_chapters

        data["total_chapters"] = total_chapters
        data["total_words"] = total_words

        # 提取主线情节摘要
        main_plot = self._extract_main_plot(data)
        data["main_plot_summary"] = main_plot

        return parsed

    def _extract_main_plot(self, data: dict[str, Any]) -> str:
        """从各卷大纲中提取主线情节摘要。"""
        plot_points = []

        for volume in data.get("volumes", []):
            vol_name = volume.get("name", "")
            main_events = volume.get("main_events", [])

            for event in main_events[:3]:  # 每卷取前3个关键事件
                plot_points.append(f"[{vol_name}] {event}")

        return " → ".join(plot_points)


# 注册引擎
from src.engines.registry import get_registry

get_registry().register(M09aOverallOutlineEngine)
