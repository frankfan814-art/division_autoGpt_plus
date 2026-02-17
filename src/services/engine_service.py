"""引擎服务 - 引擎执行与 Trace 管理。"""

import asyncio
import logging
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from src.engines import EngineRegistry, EngineTask, EngineResult, get_registry
from src.prompts import PromptBuilder, get_prompt_builder
from src.services import LLMClient, get_llm_client
from src.services.state_writeback import StateWritebackService
from src.services.consistency_validation import ConsistencyValidationService
from src.models.engine_trace import EngineTrace
from src.schemas.engine import EngineExecuteRequest, EngineTraceResponse

logger = logging.getLogger(__name__)

# 全局后台任务集合，防止任务被垃圾回收
_background_tasks: set[asyncio.Task] = set()


class EngineService:
    """引擎服务类。"""

    def __init__(
        self,
        db: AsyncSession,
        llm_client: LLMClient | None = None,
        prompt_builder: PromptBuilder | None = None,
        registry: EngineRegistry | None = None,
    ) -> None:
        """
        初始化引擎服务。

        Args:
            db: 数据库会话
            llm_client: LLM 客户端
            prompt_builder: Prompt 构建器
            registry: 引擎注册中心
        """
        self.db = db
        self.llm = llm_client or get_llm_client()
        self.prompt_builder = prompt_builder or get_prompt_builder()
        self.registry = registry or get_registry()

    async def execute(
        self,
        project_id: str,
        engine_id: str,
        request: EngineExecuteRequest,
    ) -> str:
        """
        执行引擎。

        Args:
            project_id: 项目 ID
            engine_id: 引擎 ID
            request: 执行请求

        Returns:
            任务 ID
        """
        # 验证引擎存在
        if not self.registry.exists(engine_id):
            raise ValueError(f"引擎不存在: {engine_id}")

        # 使用请求中的 task_id（如果提供），否则生成新的
        task_id_to_use = request.task_id or str(uuid.uuid4())

        # trace_id 用于链路追踪，但 EngineTrace.id 必须是 UUID
        # 如果请求提供 trace_id 且是有效 UUID，则用作 Trace 主键；否则生成新 UUID
        custom_trace_id = request.trace_id  # 保存用户提供的 trace_id
        try:
            trace_id_to_use = uuid.UUID(custom_trace_id) if custom_trace_id else uuid.uuid4()
        except (ValueError, AttributeError):
            trace_id_to_use = uuid.uuid4()

        # 创建任务，使用请求中的 task_id
        # 注意：llm_params 是 modelConfig 的别名（见 EngineExecuteRequest schema）
        model_config_to_use = request.llm_params if hasattr(request, "llm_params") else {}
        task = EngineTask.create(
            project_id=project_id,
            type=request.task_type or "default",
            input=request.input or {},
            model_config=model_config_to_use,
        )

        # 覆盖 task_id 为请求提供的值（如果有）
        if request.task_id:
            task.task_id = request.task_id

        # 设置优先级
        if hasattr(request, "priority"):
            task.priority = request.priority

        # 设置超时
        if request.timeout:
            task.timeout = request.timeout

        # 自动加载依赖引擎的输出结果
        # 获取引擎的依赖配置
        engine_metadata = self.registry.get_metadata(engine_id)
        engine_dependencies = engine_metadata.get("dependencies", []) if engine_metadata else []

        if engine_dependencies:
            # 从数据库查询依赖引擎的最新成功输出
            from sqlalchemy import select, func

            for dep_engine_id in engine_dependencies:
                # 查询该依赖引擎的最新成功 trace
                subquery = (
                    select(func.max(EngineTrace.created_at))
                    .where(
                        EngineTrace.project_id == project_id,
                        EngineTrace.engine_id == dep_engine_id,
                        EngineTrace.status == "success",
                    )
                    .subquery()
                )

                result = await self.db.execute(
                    select(EngineTrace).where(
                        EngineTrace.project_id == project_id,
                        EngineTrace.engine_id == dep_engine_id,
                        EngineTrace.status == "success",
                        EngineTrace.created_at == subquery.c.max,
                    )
                )
                dep_trace = await result.scalar_one_or_none()

                if dep_trace and dep_trace.output_data:
                    # 将依赖引擎的输出存入 previous_results
                    task.context.set_previous_result(dep_engine_id, dep_trace.output_data)
                    logger.debug(f"加载依赖引擎输出: {dep_engine_id} -> {len(str(dep_trace.output_data))} bytes")
                else:
                    logger.warning(f"依赖引擎 {dep_engine_id} 未找到成功输出")

        # 将请求中显式指定的 dependencies 记录到 metadata
        if request.dependencies:
            task.context.metadata["dependencies"] = request.dependencies

        # 将 traceId 和 retryPolicy 记录到 task.context.metadata
        task.context.metadata["trace_id"] = trace_id_to_use
        if request.retry_policy:
            task.context.metadata["retry_policy"] = {
                "max_retries": request.retry_policy.max_retries,
                "retry_delay": request.retry_policy.retry_delay,
                "backoff_multiplier": request.retry_policy.backoff_multiplier,
                "retry_on_timeout": request.retry_policy.retry_on_timeout,
                "retry_on_error": request.retry_policy.retry_on_error,
            }
        if request.metadata:
            task.context.metadata.update(request.metadata)

        task_id = task.task_id

        # 创建 Trace（pending）- 记录 trace_id 和 retry_policy
        trace = EngineTrace(
            id=trace_id_to_use,
            project_id=project_id,
            engine_id=engine_id,
            task_id=task.task_id,
            status="pending",
            input_data=task.input,
            output_data=None,
            error_message=None,
            llm_model=task.model_config.get("model", ""),
            prompt_tokens=0,
            completion_tokens=0,
            total_tokens=0,
            duration_ms=None,
            raw_output=None,
            created_at=datetime.utcnow(),
            external_trace_id=custom_trace_id,  # 保存用户提供的原始 traceId
        )
        self.db.add(trace)
        await self.db.commit()

        # 获取引擎实例并执行
        engine = self.registry.get_instance(
            engine_id,
            llm_client=self.llm,
            prompt_builder=self.prompt_builder,
        )

        if not engine:
            raise ValueError(f"引擎实例创建失败: {engine_id}")

        # 异步执行 - 使用独立会话，保持任务引用
        import asyncio
        from src.db.session import SessionLocal

        async def execute_with_new_session():
            """在新会话中执行引擎任务。"""
            async with SessionLocal() as new_db:
                try:
                    # 创建新的 EngineService 实例，使用新会话
                    new_service = EngineService(
                        db=new_db,
                        llm_client=self.llm,
                        prompt_builder=self.prompt_builder,
                        registry=self.registry,
                    )
                    await new_service._execute_and_save(engine, task, trace_id_to_use)
                except Exception as e:
                    logger.error(f"后台任务执行失败: task_id={task_id}, error={e}", exc_info=True)

        # 创建任务并保持引用，防止被垃圾回收
        task_obj = asyncio.create_task(execute_with_new_session())
        # 将任务添加到全局集合以保持引用
        _background_tasks.add(task_obj)
        # 任务完成后从集合中移除
        task_obj.add_done_callback(_background_tasks.discard)

        logger.info(f"引擎任务已提交: task_id={task_id}, engine_id={engine_id}, trace_id={trace_id_to_use}")
        return task_id

    async def _execute_and_save(
        self,
        engine: Any,
        task: EngineTask,
        trace_id: uuid.UUID,
    ) -> EngineResult:
        """
        执行引擎并保存 Trace。

        同时处理状态回写到 project.engine_status 和关联表。

        Args:
            engine: 引擎实例
            task: 引擎任务
            trace_id: Trace 主键 ID（UUID 类型）
        """
        project_id = task.context.project_id if task.context else task.input.get("project_id", "")
        engine_id = engine.engine_id

        # 更新 Trace 状态为 running（trace_id 已经是 UUID 对象）
        from sqlalchemy import update
        await self.db.execute(
            update(EngineTrace)
            .where(EngineTrace.id == trace_id)
            .values(status="running")
        )
        await self.db.commit()

        # 回写引擎运行状态到 Project（使用独立会话避免事务冲突）
        try:
            from src.db.session import SessionLocal
            async with SessionLocal() as state_db:
                state_service = StateWritebackService(state_db)
                await state_service.writeback_engine_status(
                    project_id=project_id,
                    engine_id=engine_id,
                    status="running",
                    trace_id=str(trace_id),
                )
        except Exception as e:
            logger.warning(f"引擎状态回写失败（非致命）: project_id={project_id}, engine_id={engine_id}, error={e}")

        # 执行引擎
        result = await engine.execute(task)

        # 更新 Trace（trace_id 已经是 UUID 对象）
        await self.db.execute(
            update(EngineTrace)
            .where(EngineTrace.id == trace_id)
            .values(
                status="success" if result.success else "error",
                output_data=result.output if result.success else None,
                error_message=result.error,
                llm_model=task.model_config.get("model", engine.default_model),
                prompt_tokens=result.metrics.token_usage.get("prompt", 0),
                completion_tokens=result.metrics.token_usage.get("completion", 0),
                total_tokens=sum(result.metrics.token_usage.values()),
                duration_ms=int(result.metrics.duration * 1000) if result.metrics.duration else None,
                raw_output=result.raw_output,
            )
        )
        await self.db.commit()

        # 处理引擎输出：验证、回写状态、保存数据（使用独立会话避免事务冲突）
        try:
            from src.db.session import SessionLocal
            async with SessionLocal() as output_db:
                state_service = StateWritebackService(output_db)
                execution_time_ms = int(result.metrics.duration * 1000) if result.metrics.duration else None

                if result.success and result.output:
                    # 成功：处理输出并回写状态
                    process_result = await state_service.process_engine_output(
                        project_id=project_id,
                        engine_id=engine_id,
                        raw_output=result.output,
                        trace_id=str(trace_id),
                        execution_time_ms=execution_time_ms,
                    )
                    logger.info(
                        f"引擎输出已处理: task_id={task.task_id}, engine_id={engine_id}, "
                        f"success={result.success}, saved_items={process_result.get('saved_items', 0)}"
                    )
                else:
                    # 失败：仅回写失败状态
                    await state_service.writeback_engine_status(
                        project_id=project_id,
                        engine_id=engine_id,
                        status="failed",
                        trace_id=str(trace_id),
                        error_message=result.error,
                        execution_time_ms=execution_time_ms,
                    )
                    logger.warning(
                        f"引擎执行失败: task_id={task.task_id}, engine_id={engine_id}, "
                        f"error={result.error}"
                    )
        except Exception as e:
            logger.error(f"引擎输出处理失败（非致命）: project_id={project_id}, engine_id={engine_id}, error={e}", exc_info=True)

        logger.info(
            f"引擎执行完成: task_id={task.task_id}, engine_id={engine_id}, "
            f"success={result.success}, duration={result.metrics.duration}"
        )

        return result

    async def get_trace(self, trace_id: str) -> EngineTrace | None:
        """
        获取执行 Trace。

        Args:
            trace_id: Trace ID（字符串格式，尝试解析为 UUID）

        Returns:
            Trace 对象，不存在返回 None
        """
        from sqlalchemy import select

        # 尝试将 trace_id 解析为 UUID，如果失败则返回 None
        try:
            trace_uuid = uuid.UUID(trace_id)
        except (ValueError, AttributeError):
            return None

        result = await self.db.execute(
            select(EngineTrace).where(EngineTrace.id == trace_uuid)
        )
        return await result.scalar_one_or_none()

    async def get_trace_by_task_id(self, task_id: str) -> EngineTrace | None:
        from sqlalchemy import select

        result = await self.db.execute(
            select(EngineTrace).where(EngineTrace.task_id == task_id).order_by(EngineTrace.created_at.desc())
        )
        return await result.scalar_one_or_none()

    async def get_summary(self, project_id: str) -> dict[str, Any]:
        """
        获取项目所有引擎的最新状态。

        Args:
            project_id: 项目 ID

        Returns:
            引擎状态摘要
        """
        from sqlalchemy import select, func

        # 获取每个引擎的最新 Trace
        # 子查询：每个引擎的最新时间
        subquery = (
            select(
                EngineTrace.engine_id,
                func.max(EngineTrace.created_at).label("latest_time"),
            )
            .where(EngineTrace.project_id == project_id)
            .group_by(EngineTrace.engine_id)
            .subquery()
        )

        # 主查询：获取最新 Trace
        result = await self.db.execute(
            select(EngineTrace)
            .join(
                subquery,
                (EngineTrace.engine_id == subquery.c.engine_id)
                & (EngineTrace.created_at == subquery.c.latest_time),
            )
            .order_by(EngineTrace.engine_id)
        )

        scalars_result = await result.scalars()
        traces = await scalars_result.all()

        return {
            "project_id": project_id,
            "engines": [
                {
                    "engine_id": trace.engine_id,
                    "status": trace.status,
                    "last_executed": trace.created_at.isoformat() if trace.created_at else None,
                    "last_success": trace.status == "success",
                    "duration_ms": trace.duration_ms,
                    "total_tokens": trace.total_tokens,
                }
                for trace in traces
            ],
            "total_engines": len(traces),
        }

    async def list_traces(
        self,
        project_id: str,
        engine_id: str | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> list[EngineTrace]:
        """
        列出执行 Trace。

        Args:
            project_id: 项目 ID
            engine_id: 引擎 ID（可选过滤）
            limit: 返回数量限制

        Returns:
            Trace 列表
        """
        from sqlalchemy import select

        query = (
            select(EngineTrace)
            .where(EngineTrace.project_id == project_id)
            .order_by(EngineTrace.created_at.desc())
            .offset(skip)
            .limit(limit)
        )

        if engine_id:
            query = query.where(EngineTrace.engine_id == engine_id)

        result = await self.db.execute(query)
        scalars_result = await result.scalars()
        return list(await scalars_result.all())

    async def count_traces(
        self,
        project_id: str,
        engine_id: str | None = None,
    ) -> int:
        """统计项目 Trace 数量。"""
        from sqlalchemy import select, func

        query = select(func.count(EngineTrace.id)).where(EngineTrace.project_id == project_id)
        if engine_id:
            query = query.where(EngineTrace.engine_id == engine_id)

        result = await self.db.execute(query)
        return (await result.scalar_one()) or 0

    async def get_engines_list(self) -> list[dict[str, Any]]:
        """
        获取所有可用引擎列表。

        Returns:
            引擎元信息列表
        """
        return self.registry.list_engines()

    async def get_engine_info(self, engine_id: str) -> dict[str, Any] | None:
        """
        获取引擎详细信息。

        Args:
            engine_id: 引擎 ID

        Returns:
            引擎元信息，不存在返回 None
        """
        return self.registry.get_metadata(engine_id)
