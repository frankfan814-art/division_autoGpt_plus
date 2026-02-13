"""Celery 任务定义 - 引擎相关的异步任务。"""

import logging
from typing import Any
from uuid import uuid4

from .celery_app import celery_app
from src.engines.registry import EngineRegistry
from src.engines.task import TaskContext, EngineTask
from src.prompts.builder import PromptBuilder
from src.services.llm_client import LLMClient

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, name="tasks.execute_engine")
def execute_engine_task(
    self,
    engine_id: str,
    project_id: str,
    input_data: dict[str, Any],
    previous_results: dict[str, Any] | None = None,
    model_config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    执行单个引擎任务。

    Args:
        self: Celery 任务实例
        engine_id: 引擎 ID
        project_id: 项目 ID
        input_data: 输入数据
        previous_results: 前置引擎的结果
        model_config: 模型配置

    Returns:
        引擎执行结果
    """
    import asyncio

    async def _execute():
        # 创建上下文
        context = TaskContext(project_id=project_id)

        # 设置前置结果
        if previous_results:
            for eid, result in previous_results.items():
                context.set_previous_result(eid, result)

        # 创建任务
        task = EngineTask(
            task_id=str(uuid4()),
            type=engine_id.split(".")[-1],
            input=input_data,
            context=context,
        )

        # 设置模型配置
        if model_config:
            task.model_config = model_config

        # 获取引擎
        registry = EngineRegistry()
        engine = registry.get_engine(engine_id)

        if engine is None:
            raise ValueError(f"引擎未找到: {engine_id}")

        # 初始化 LLM 客户端和 Prompt 构建器
        engine.llm = LLMClient()
        engine.prompt_builder = PromptBuilder()

        # 执行引擎
        result = await engine.execute(task)

        # 更新任务进度
        self.update_state(
            state="PROGRESS",
            meta={"engine_id": engine_id, "status": "执行完成"}
        )

        return {
            "success": result.success,
            "output": result.output,
            "error": result.error,
            "metrics": {
                "duration": result.metrics.duration,
                "llm_calls": result.metrics.llm_calls,
                "token_usage": {
                    "prompt": result.metrics.token_usage.prompt,
                    "completion": result.metrics.token_usage.completion,
                },
            },
        }

    return asyncio.run(_execute())


@celery_app.task(bind=True, name="tasks.execute_engine_chain")
def execute_engine_chain(
    self,
    project_id: str,
    engine_chain: list[dict[str, Any]],
    initial_input: dict[str, Any] | None = None,
    model_config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    执行引擎链。

    Args:
        self: Celery 任务实例
        project_id: 项目 ID
        engine_chain: 引擎链配置 [{"engine_id": "...", "input": {...}}, ...]
        initial_input: 初始输入数据
        model_config: 模型配置

    Returns:
        所有引擎的执行结果
    """
    import asyncio

    async def _execute_chain():
        results = {}
        context = TaskContext(project_id=project_id)

        for i, engine_config in enumerate(engine_chain):
            engine_id = engine_config["engine_id"]
            input_data = engine_config.get("input", {})

            # 使用前置引擎的结果
            task = EngineTask(
                task_id=str(uuid4()),
                type=engine_id.split(".")[-1],
                input=input_data,
                context=context,
            )

            if model_config:
                task.model_config = model_config

            # 获取并执行引擎
            registry = EngineRegistry()
            engine = registry.get_engine(engine_id)

            if engine is None:
                raise ValueError(f"引擎未找到: {engine_id}")

            engine.llm = LLMClient()
            engine.prompt_builder = PromptBuilder()

            # 执行
            result = await engine.execute(task)

            # 保存结果
            context.set_previous_result(engine_id, result.output)
            results[engine_id] = {
                "success": result.success,
                "output": result.output,
                "error": result.error,
            }

            # 更新进度
            progress = int((i + 1) / len(engine_chain) * 100)
            self.update_state(
                state="PROGRESS",
                meta={"progress": progress, "current_engine": engine_id}
            )

            # 如果失败，停止执行
            if not result.success:
                logger.error(f"引擎 {engine_id} 执行失败: {result.error}")
                break

        return {
            "project_id": project_id,
            "total_engines": len(engine_chain),
            "completed_engines": len(results),
            "results": results,
        }

    return asyncio.run(_execute_chain())


@celery_app.task(bind=True, name="tasks.generate_chapter")
def generate_chapter_task(
    self,
    project_id: str,
    chapter_number: int,
    generation_params: dict[str, Any] | None = None,
    model_config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    生成章节任务 - 整合 M13 和 M14 引擎。

    Args:
        self: Celery 任务实例
        project_id: 项目 ID
        chapter_number: 章节号
        generation_params: 生成参数
        model_config: 模型配置

    Returns:
        章节生成和审核结果
    """
    import asyncio

    async def _generate():
        # 执行引擎链：M13 -> M14
        engine_chain = [
            {"engine_id": "engine.chapter-generation", "input": generation_params or {}},
            {"engine_id": "engine.quality-review", "input": {}},
        ]

        # 构造初始输入
        initial_input = {"chapter_number": chapter_number}

        # 执行引擎链
        chain_result = await asyncio.get_event_loop().run_until_complete(
            asyncio.create_task(
                execute_engine_chain(
                    self,
                    project_id=project_id,
                    engine_chain=engine_chain,
                    initial_input=initial_input,
                    model_config=model_config,
                )
            )
        )

        # 提取章节内容和审核结果
        m13_result = chain_result["results"].get("engine.chapter-generation", {})
        m14_result = chain_result["results"].get("engine.quality-review", {})

        return {
            "project_id": project_id,
            "chapter_number": chapter_number,
            "chapter_content": m13_result.get("output"),
            "quality_report": m14_result.get("output"),
            "rewrite_decision": m14_result.get("output", {}).get("data", {}).get("rewrite_decision"),
        }

    return asyncio.run(_generate())


@celery_app.task(bind=True, name="tasks.review_quality")
def review_quality_task(
    self,
    project_id: str,
    chapter_content: dict[str, Any],
    review_params: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    质量审核任务。

    Args:
        self: Celery 任务实例
        project_id: 项目 ID
        chapter_content: 章节内容
        review_params: 审核参数

    Returns:
        审核结果
    """
    import asyncio

    async def _review():
        context = TaskContext(project_id=project_id)
        context.set_previous_result("engine.chapter-generation", chapter_content)

        task = EngineTask(
            task_id=str(uuid4()),
            type="quality_review",
            input=review_params or {},
            context=context,
        )

        registry = EngineRegistry()
        engine = registry.get_engine("engine.quality-review")

        if engine is None:
            raise ValueError("质量审核引擎未找到")

        engine.llm = LLMClient()
        engine.prompt_builder = PromptBuilder()

        result = await engine.execute(task)

        return {
            "success": result.success,
            "quality_report": result.output,
            "error": result.error,
        }

    return asyncio.run(_review())


@celery_app.task(bind=True, name="tasks.batch_generate_chapters")
def batch_generate_chapters(
    self,
    project_id: str,
    start_chapter: int,
    end_chapter: int,
    generation_params: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """
    批量生成章节任务。

    Args:
        self: Celery 任务实例
        project_id: 项目 ID
        start_chapter: 起始章节号
        end_chapter: 结束章节号
        generation_params: 生成参数

    Returns:
        批量生成结果
    """
    total_chapters = end_chapter - start_chapter + 1
    results = []

    # 为每个章节创建异步任务
    for chapter_num in range(start_chapter, end_chapter + 1):
        task = generate_chapter_task.delay(
            project_id=project_id,
            chapter_number=chapter_num,
            generation_params=generation_params,
        )
        results.append({
            "chapter_number": chapter_num,
            "task_id": task.id,
            "status": "pending",
        })

    return {
        "project_id": project_id,
        "start_chapter": start_chapter,
        "end_chapter": end_chapter,
        "total_chapters": total_chapters,
        "tasks": results,
    }
