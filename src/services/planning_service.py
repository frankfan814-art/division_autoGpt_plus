"""结构规划服务 - M08-M12 同步执行与查询。"""

import uuid
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.exceptions import AppException, ErrorCode, EngineExecutionException
from src.engines import EngineRegistry, EngineTask, get_registry
from src.models.engine_trace import EngineTrace
from src.models.project import Project
from src.prompts import PromptBuilder, get_prompt_builder
from src.services import LLMClient, get_llm_client
from src.services.state_writeback import StateWritebackService


class PlanningService:
    """M08-M12 结构规划服务。"""

    def __init__(
        self,
        db: AsyncSession,
        llm_client: LLMClient | None = None,
        prompt_builder: PromptBuilder | None = None,
        registry: EngineRegistry | None = None,
    ) -> None:
        self.db = db
        self.llm = llm_client or get_llm_client()
        self.prompt_builder = prompt_builder or get_prompt_builder()
        self.registry = registry or get_registry()

    async def generate(
        self,
        project_id: str,
        engine_id: str,
        input_data: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        if not self.registry.exists(engine_id):
            raise AppException(
                code=ErrorCode.ENGINE_NOT_FOUND,
                message=f"引擎不存在: {engine_id}",
            )

        task = EngineTask.create(project_id=project_id, input=input_data or {}, model_config={})
        await self._attach_dependencies(project_id, task, engine_id)

        engine = self.registry.get_instance(
            engine_id,
            llm_client=self.llm,
            prompt_builder=self.prompt_builder,
        )
        if not engine:
            raise AppException(
                code=ErrorCode.ENGINE_NOT_FOUND,
                message=f"引擎实例创建失败: {engine_id}",
            )

        result = await engine.execute(task)
        trace_id = await self._save_trace(project_id, engine_id, task, result)

        if not result.success or not result.output:
            raise EngineExecutionException(
                engine_id=engine_id,
                message=result.error or "引擎执行失败",
            )

        state_service = StateWritebackService(self.db)
        await state_service.process_engine_output(
            project_id=project_id,
            engine_id=engine_id,
            raw_output=result.output,
            trace_id=trace_id,
            execution_time_ms=int((result.metrics.duration or 0) * 1000),
        )

        return {
            "trace_id": trace_id,
            "engine_id": engine_id,
            "output": result.output,
        }

    async def get_project(self, project_id: str) -> Project:
        result = await self.db.execute(
            select(Project).where(Project.id == project_id)
        )
        project = await result.scalar_one_or_none()
        if not project:
            raise AppException(
                code=ErrorCode.PROJECT_NOT_FOUND,
                message=f"项目不存在: {project_id}",
            )
        return project

    async def get_latest_output(self, project_id: str, engine_id: str) -> dict[str, Any] | None:
        result = await self.db.execute(
            select(EngineTrace)
            .where(
                EngineTrace.project_id == project_id,
                EngineTrace.engine_id == engine_id,
                EngineTrace.status == "success",
            )
            .order_by(EngineTrace.created_at.desc())
            .limit(1)
        )
        trace = await result.scalar_one_or_none()
        return trace.output_data if trace else None

    async def _attach_dependencies(self, project_id: str, task: EngineTask, engine_id: str) -> None:
        deps = self.registry.get_dependencies(engine_id)
        if not deps:
            return

        if task.context is None:
            raise AppException(
                code=ErrorCode.ENGINE_INVALID_INPUT,
                message="任务上下文为空",
            )

        for dep in deps:
            output = await self.get_latest_output(project_id, dep)
            if not output:
                raise AppException(
                    code=ErrorCode.ENGINE_DEPENDENCY_MISSING,
                    message=f"缺少依赖引擎输出: {dep}",
                )
            task.context.previous_results[dep] = output

    async def _save_trace(
        self,
        project_id: str,
        engine_id: str,
        task: EngineTask,
        result,
    ) -> str:
        trace_uuid = uuid.uuid4()  # 保持为 UUID 对象，不要转成字符串
        trace = EngineTrace(
            id=trace_uuid,
            project_id=project_id,
            engine_id=engine_id,
            task_id=task.task_id,
            status="success" if result.success else "error",
            input_data=task.input,
            output_data=result.output if result.success else None,
            error_message=result.error,
            llm_model=task.model_config.get("model", ""),
            prompt_tokens=result.metrics.token_usage.get("prompt", 0),
            completion_tokens=result.metrics.token_usage.get("completion", 0),
            total_tokens=sum(result.metrics.token_usage.values()),
            duration_ms=int((result.metrics.duration or 0) * 1000),
            raw_output=result.raw_output,
        )
        self.db.add(trace)
        await self.db.commit()
        return str(trace_uuid)  # 返回字符串形式的 trace_id
