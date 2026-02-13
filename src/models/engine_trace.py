"""引擎执行追踪模型。"""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, Float, String, Integer, Uuid, Text, Index
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, TimestampMixin


class EngineTrace(Base, TimestampMixin):
    """引擎执行追踪记录。"""

    __tablename__ = "engine_traces"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    project_id: Mapped[str] = mapped_column(String(64), index=True)
    engine_id: Mapped[str] = mapped_column(String(100), index=True)
    task_id: Mapped[str] = mapped_column(String(100), index=True)
    status: Mapped[str] = mapped_column(String(50), default="pending")  # pending/running/success/error
    input_data: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=True)
    output_data: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=True)
    error_message: Mapped[str | None] = mapped_column(String, nullable=True)
    llm_model: Mapped[str] = mapped_column(String(100))
    prompt_tokens: Mapped[int] = mapped_column(Integer, default=0)
    completion_tokens: Mapped[int] = mapped_column(Integer, default=0)
    total_tokens: Mapped[int] = mapped_column(Integer, default=0)
    duration_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    raw_output: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    # Prompt 三层结构（支持 Prompt 调试面板）
    prompt_system: Mapped[str | None] = mapped_column(Text, nullable=True)  # System 层
    prompt_context: Mapped[str | None] = mapped_column(Text, nullable=True)  # Context 层
    prompt_task: Mapped[str | None] = mapped_column(Text, nullable=True)  # Task 层
    full_messages: Mapped[list[dict] | None] = mapped_column(JSON, nullable=True)  # 完整消息列表
    template_name: Mapped[str | None] = mapped_column(String(200), nullable=True)  # 使用的模板名称
    model_config: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)  # 模型配置

    # 重写循环相关
    rewrite_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)  # 当前重写次数
    parent_trace_id: Mapped[str | None] = mapped_column(String(100))  # 父追踪 ID（用于重写链）

    # 外部追踪 ID（保存用户提供的原始 traceId）
    external_trace_id: Mapped[str | None] = mapped_column(String(200), nullable=True, index=True)  # 用户提供的 traceId

    # 复合索引：优化按项目、引擎和状态查询
    __table_args__ = (
        Index("ix_engine_traces_project_engine_status", "project_id", "engine_id", "status"),
    )

    def __repr__(self) -> str:
        return (
            f"<EngineTrace(id={self.id}, engine_id={self.engine_id}, "
            f"status={self.status})>"
        )
