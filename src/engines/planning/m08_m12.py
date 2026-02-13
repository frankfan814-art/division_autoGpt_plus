"""M08-M12 规划层引擎。"""

import logging
from typing import Any

from src.engines import JSONOutputEngine, EngineTask, register_engine
from src.engines.task import EngineCategory

logger = logging.getLogger(__name__)


@register_engine
class M08TimelineEngine(JSONOutputEngine):
    """M08 时间轴引擎。"""

    engine_id = "engine.timeline"
    engine_name = "M08 时间轴引擎"
    engine_version = "1.0.0"
    engine_description = "构建主线时间轴，规划关键事件的时间分布"
    category = EngineCategory.PLANNING
    dependencies = ["engine.cultivation-system", "engine.faction"]

    default_model = "qwen-plus"
    default_temperature = 0.7
    default_max_tokens = 4096

    template_name = "planning/m08_timeline.jinja2"

    async def validate_input(self, task: EngineTask) -> None:
        """验证任务输入。"""
        await super().validate_input(task)

        if task.context is None:
            raise ValueError("缺少任务上下文")

        # 检查依赖引擎
        for dep in self.dependencies:
            if not task.context.get_previous_result(dep):
                raise ValueError(f"缺少依赖引擎的输出: {dep}")

    async def get_template_variables(self, task: EngineTask) -> dict[str, Any]:
        """获取模板变量。"""
        variables = await super().get_template_variables(task)

        if task.context is None:
            raise ValueError("缺少任务上下文")

        # 添加依赖引擎的输出
        variables["cultivation_system"] = task.context.get_previous_result("engine.cultivation-system")
        variables["factions"] = task.context.get_previous_result("engine.faction")

        return variables

    async def post_process(self, parsed: dict[str, Any], task: EngineTask) -> dict[str, Any]:
        """后处理时间轴输出。"""
        data = parsed.get("data", {})

        # 确保事件按章节排序
        if "events" in data:
            events = data["events"]
            if events:
                # 按章节号排序
                sorted_events = sorted(events, key=lambda x: x.get("chapter", 0))
                data["events"] = sorted_events

                # 验证章节连续性
                chapters = [e.get("chapter") for e in sorted_events]
                if chapters != sorted(chapters):
                    logger.warning("时间轴事件章节号存在重复或乱序，已自动排序")

        # 确保 total_chapters 与实际事件一致
        if "events" in data and "total_chapters" not in data:
            max_chapter = max([e.get("chapter", 0) for e in data["events"]])
            data["total_chapters"] = max_chapter

        # 添加时间线 ID
        if "timeline_id" not in data:
            import uuid
            project_id = task.context.project_id if task.context else "unknown"
            data["timeline_id"] = f"timeline_{project_id}_{uuid.uuid4().hex[:8]}"

        parsed["data"] = data
        logger.info(f"M08 时间轴生成完成: events={len(data.get('events', []))}")
        return parsed


@register_engine
class M09VolumeStructureEngine(JSONOutputEngine):
    """M09 分卷结构引擎。"""

    engine_id = "engine.volume-structure"
    engine_name = "M09 分卷结构引擎"
    engine_version = "1.0.0"
    engine_description = "设计分卷结构与模块划分，规划剧情单元"
    category = EngineCategory.PLANNING
    dependencies = ["engine.cultivation-system", "engine.timeline"]

    default_model = "qwen-plus"
    default_temperature = 0.7
    default_max_tokens = 4096

    template_name = "planning/m09_volume_structure.jinja2"

    async def validate_input(self, task: EngineTask) -> None:
        """验证任务输入。"""
        await super().validate_input(task)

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

        variables["cultivation_system"] = task.context.get_previous_result("engine.cultivation-system")
        variables["timeline"] = task.context.get_previous_result("engine.timeline")

        return variables

    async def post_process(self, parsed: dict[str, Any], task: EngineTask) -> dict[str, Any]:
        """后处理分卷结构输出。"""
        data = parsed.get("data", {})

        # 确保卷册按卷号排序
        if "volumes" in data:
            volumes = data["volumes"]
            if volumes:
                sorted_volumes = sorted(volumes, key=lambda x: x.get("volume_number", 0))
                data["volumes"] = sorted_volumes

                # 验证章节连续性
                for i in range(len(sorted_volumes) - 1):
                    current_end = sorted_volumes[i].get("end_chapter", 0)
                    next_start = sorted_volumes[i + 1].get("start_chapter", 0)
                    if current_end + 1 != next_start:
                        logger.warning(
                            f"卷册 {i + 1} 和 {i + 2} 章节不连续: "
                            f"{current_end} -> {next_start}"
                        )

        # 计算总卷数和预估字数
        if "volumes" in data:
            data["total_volumes"] = len(data["volumes"])
            if "total_estimated_words" not in data:
                total_words = sum([
                    v.get("estimated_words", 0) for v in data["volumes"]
                ])
                data["total_estimated_words"] = total_words

        # 添加结构 ID
        if "structure_id" not in data:
            import uuid
            project_id = task.context.project_id if task.context else "unknown"
            data["structure_id"] = f"structure_{project_id}_{uuid.uuid4().hex[:8]}"

        parsed["data"] = data
        logger.info(f"M09 分卷结构生成完成: volumes={len(data.get('volumes', []))}")
        return parsed


@register_engine
class M10CharacterStateEngine(JSONOutputEngine):
    """M10 人物状态机引擎。"""

    engine_id = "engine.character-state"
    engine_name = "M10 人物状态引擎"
    engine_version = "1.0.0"
    engine_description = "设计人物状态机，追踪角色属性和关系变化"
    category = EngineCategory.PLANNING
    dependencies = ["engine.faction", "engine.volume-structure"]

    default_model = "qwen-plus"
    default_temperature = 0.7
    default_max_tokens = 8192  # 增加以容纳多角色状态的复杂嵌套 JSON 输出

    template_name = "planning/m10_character_state.jinja2"

    async def validate_input(self, task: EngineTask) -> None:
        """验证任务输入。"""
        await super().validate_input(task)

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

        variables["factions"] = task.context.get_previous_result("engine.faction")
        variables["volume_structure"] = task.context.get_previous_result("engine.volume-structure")

        return variables

    async def post_process(self, parsed: dict[str, Any], task: EngineTask) -> dict[str, Any]:
        """后处理人物状态输出。"""
        data = parsed.get("data", {})

        # 验证角色状态完整性
        if "characters" in data:
            for char in data["characters"]:
                # 确保必需字段存在
                if "attributes" not in char:
                    char["attributes"] = {
                        "cultivation_level": None,
                        "health": 100,
                        "mood": "normal",
                    }
                if "relationships" not in char:
                    char["relationships"] = []
                if "active_goals" not in char:
                    char["active_goals"] = []

        # 添加状态集 ID
        if "state_set_id" not in data:
            import uuid
            project_id = task.context.project_id if task.context else "unknown"
            data["state_set_id"] = f"state_set_{project_id}_{uuid.uuid4().hex[:8]}"

        parsed["data"] = data

        # 保存到数据库
        try:
            from src.services.character_state_service import CharacterStateService
            service = CharacterStateService()
            project_id = task.context.project_id if task.context else "unknown"
            save_result = await service.save_character_state(project_id, parsed)

            logger.info(
                f"M10 人物状态已保存到数据库: project_id={project_id}, "
                f"characters={save_result['total']}"
            )

            # 添加保存结果信息
            data["persisted"] = {
                "saved": True,
                "saved_at": save_result.get("saved_at"),
                "character_count": save_result["total"],
            }

        except Exception as e:
            logger.error(f"M10 人物状态保存失败: {e}")
            data["persisted"] = {"saved": False, "error": str(e)}

        logger.info(f"M10 人物状态生成完成: characters={len(data.get('characters', []))}")
        return parsed


@register_engine
class M11ForeshadowingEngine(JSONOutputEngine):
    """M11 伏笔系统引擎。"""

    engine_id = "engine.foreshadowing"
    engine_name = "M11 伏笔系统引擎"
    engine_version = "1.0.0"
    engine_description = "设计伏笔埋设与回收系统，确保长期一致性"
    category = EngineCategory.PLANNING
    dependencies = ["engine.timeline", "engine.volume-structure"]

    default_model = "qwen-plus"
    default_temperature = 0.7
    default_max_tokens = 4096

    template_name = "planning/m11_foreshadowing.jinja2"

    async def validate_input(self, task: EngineTask) -> None:
        """验证任务输入。"""
        await super().validate_input(task)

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

        variables["timeline"] = task.context.get_previous_result("engine.timeline")
        variables["volume_structure"] = task.context.get_previous_result("engine.volume-structure")

        return variables

    async def post_process(self, parsed: dict[str, Any], task: EngineTask) -> dict[str, Any]:
        """后处理伏笔系统输出。"""
        data = parsed.get("data", {})

        # 验证伏笔完整性并按埋设章节排序
        if "foreshadowings" in data:
            foreshadowings = data["foreshadowings"]
            if foreshadowings:
                # 按埋设章节排序
                sorted_fs = sorted(foreshadowings, key=lambda x: x.get("plant_chapter", 0))
                data["foreshadowings"] = sorted_fs

                # 验证回收章节在埋设章节之后
                for fs in sorted_fs:
                    plant_chapter = fs.get("plant_chapter", 0)
                    resolve_chapter = fs.get("resolution_chapter")
                    if resolve_chapter and resolve_chapter < plant_chapter:
                        logger.warning(
                            f"伏笔 {fs.get('title', '')} 回收章节在埋设章节之前: "
                            f"{plant_chapter} -> {resolve_chapter}"
                        )

        # 统计伏笔数量
        if "foreshadowings" in data:
            all_fs = data["foreshadowings"]
            data["total_count"] = len(all_fs)
            data["critical_count"] = sum([
                1 for fs in all_fs if fs.get("importance_level") == "critical"
            ])

        # 添加系统 ID
        if "system_id" not in data:
            import uuid
            project_id = task.context.project_id if task.context else "unknown"
            data["system_id"] = f"fs_system_{project_id}_{uuid.uuid4().hex[:8]}"

        parsed["data"] = data
        logger.info(f"M11 伏笔系统生成完成: foreshadowings={len(data.get('foreshadowings', []))}")
        return parsed


@register_engine
class M12ChapterSpecEngine(JSONOutputEngine):
    """M12 章节规格引擎。"""

    engine_id = "engine.chapter-spec"
    engine_name = "M12 章节规格引擎"
    engine_version = "1.0.0"
    engine_description = "定义章节生成规格，为内容生成提供具体参数"
    category = EngineCategory.PLANNING
    dependencies = ["engine.volume-structure", "engine.foreshadowing"]

    default_model = "qwen-plus"
    default_temperature = 0.7
    default_max_tokens = 4096

    template_name = "planning/m12_chapter_spec.jinja2"

    async def validate_input(self, task: EngineTask) -> None:
        """验证任务输入。"""
        await super().validate_input(task)

        if task.context is None:
            raise ValueError("缺少任务上下文")

        # 获取目标章节号
        chapter_number = task.input.get("chapter_number")
        if not chapter_number:
            raise ValueError("缺少 chapter_number 参数")

        for dep in self.dependencies:
            if not task.context.get_previous_result(dep):
                raise ValueError(f"缺少依赖引擎的输出: {dep}")

    async def get_template_variables(self, task: EngineTask) -> dict[str, Any]:
        """获取模板变量。"""
        variables = await super().get_template_variables(task)

        if task.context is None:
            raise ValueError("缺少任务上下文")

        variables["volume_structure"] = task.context.get_previous_result("engine.volume-structure")
        variables["foreshadowing"] = task.context.get_previous_result("engine.foreshadowing")
        variables["chapter_number"] = task.input.get("chapter_number")

        return variables

    async def post_process(self, parsed: dict[str, Any], task: EngineTask) -> dict[str, Any]:
        """后处理章节规格输出。"""
        data = parsed.get("data", {})

        # 确保章节号正确
        if "chapter_number" not in data:
            data["chapter_number"] = task.input.get("chapter_number", 1)

        # 设置默认值
        if "target_word_count" not in data:
            data["target_word_count"] = 3000

        if "plot_requirements" not in data:
            data["plot_requirements"] = []

        if "required_characters" not in data:
            data["required_characters"] = []

        # 根据卷结构确定所属卷
        if "volume_number" not in data and task.context:
            volume_struct = task.context.get_previous_result("engine.volume-structure")
            if volume_struct and "volumes" in volume_struct.get("data", {}):
                chapter_num = data.get("chapter_number", 1)
                for volume in volume_struct["data"]["volumes"]:
                    if (volume.get("start_chapter", 0) <= chapter_num <=
                            volume.get("end_chapter", 0)):
                        data["volume_number"] = volume.get("volume_number")
                        break

        # 添加规格 ID
        if "spec_id" not in data:
            import uuid
            project_id = task.context.project_id if task.context else "unknown"
            data["spec_id"] = f"spec_{project_id}_{data.get('chapter_number', 1)}_{uuid.uuid4().hex[:8]}"

        parsed["data"] = data
        logger.info(f"M12 章节规格生成完成: chapter={data.get('chapter_number')}")
        return parsed
