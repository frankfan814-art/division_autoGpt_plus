"""add rewrite and tracking fields

Revision ID: 0005_rewrite_and_tracking
Revises: 0004_performance_indexes
Create Date: 2026-02-08

添加章节重写追踪、引擎 Trace 三层结构、事实衰减等字段。
"""

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "0005_rewrite_and_tracking"
down_revision = "0004_performance_indexes"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """添加新字段。"""

    # ========== Chapters 表新增字段 ==========
    # 重写追踪字段
    op.add_column(
        "chapters",
        sa.Column("rewrite_count", sa.Integer(), nullable=False, server_default="0")
    )
    op.add_column(
        "chapters",
        sa.Column("spec_id", sa.String(64), nullable=True)
    )
    op.add_column(
        "chapters",
        sa.Column("trace_id", sa.String(64), nullable=True)
    )
    op.add_column(
        "chapters",
        sa.Column("metadata", sa.JSON(), nullable=True)
    )

    # 质量字段
    op.add_column(
        "chapters",
        sa.Column("quality_score", sa.Float(), nullable=True)
    )
    op.add_column(
        "chapters",
        sa.Column("quality_passed", sa.Integer(), nullable=True, server_default="1")
    )
    op.add_column(
        "chapters",
        sa.Column("needs_manual_review", sa.Integer(), nullable=True, server_default="0")
    )

    # ========== EngineTraces 表新增字段 ==========
    # Prompt 三层结构
    op.add_column(
        "engine_traces",
        sa.Column("prompt_system", sa.Text(), nullable=True)
    )
    op.add_column(
        "engine_traces",
        sa.Column("prompt_context", sa.Text(), nullable=True)
    )
    op.add_column(
        "engine_traces",
        sa.Column("prompt_task", sa.Text(), nullable=True)
    )
    op.add_column(
        "engine_traces",
        sa.Column("full_messages", sa.JSON(), nullable=True)
    )
    op.add_column(
        "engine_traces",
        sa.Column("template_name", sa.String(200), nullable=True)
    )
    op.add_column(
        "engine_traces",
        sa.Column("model_config", sa.JSON(), nullable=True)
    )

    # 重写循环相关
    op.add_column(
        "engine_traces",
        sa.Column("parent_trace_id", sa.String(100), nullable=True)
    )
    # rewrite_count 已存在，跳过

    # ========== Facts 表新增字段 ==========
    # 重要性与衰减（使用 String 以匹配模型定义）
    op.add_column(
        "facts",
        sa.Column("importance", sa.Float(), nullable=False, server_default="1.0")
    )
    op.add_column(
        "facts",
        sa.Column("superseded_by", sa.String(64), nullable=True)
    )
    op.add_column(
        "facts",
        sa.Column("superseded_at", sa.String(64), nullable=True)  # 使用 String 匹配模型
    )
    op.add_column(
        "facts",
        sa.Column("content_hash", sa.String(64), nullable=True)
    )
    op.add_column(
        "facts",
        sa.Column("embedding", sa.JSON(), nullable=True)
    )
    op.add_column(
        "facts",
        sa.Column("confidence", sa.Float(), nullable=True)
    )
    op.add_column(
        "facts",
        sa.Column("decay_factor", sa.Float(), nullable=True)
    )
    op.add_column(
        "facts",
        sa.Column("last_accessed_at", sa.String(64), nullable=True)  # 使用 String 匹配模型
    )
    op.add_column(
        "facts",
        sa.Column("access_count", sa.Integer(), nullable=False, server_default="0")
    )

    # ========== 创建索引 ==========
    # 章节重写追踪索引
    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_chapters_spec_id
        ON chapters(spec_id)
        WHERE spec_id IS NOT NULL;
    """)

    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_chapters_trace_id
        ON chapters(trace_id)
        WHERE trace_id IS NOT NULL;
    """)

    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_chapters_needs_review
        ON chapters(needs_manual_review)
        WHERE needs_manual_review = 1;
    """)

    # 引擎追踪父节点索引
    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_engine_traces_parent
        ON engine_traces(parent_trace_id)
        WHERE parent_trace_id IS NOT NULL;
    """)

    # 事实重要性索引
    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_facts_importance
        ON facts(importance DESC);
    """)

    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_facts_superseded
        ON facts(superseded_by)
        WHERE superseded_by IS NOT NULL;
    """)


def downgrade() -> None:
    """回滚：删除新增字段和索引。"""

    # ========== 删除索引 ==========
    op.execute("DROP INDEX IF EXISTS idx_facts_superseded")
    op.execute("DROP INDEX IF EXISTS idx_facts_importance")
    op.execute("DROP INDEX IF EXISTS idx_engine_traces_parent")
    op.execute("DROP INDEX IF EXISTS idx_chapters_needs_review")
    op.execute("DROP INDEX IF EXISTS idx_chapters_trace_id")
    op.execute("DROP INDEX IF EXISTS idx_chapters_spec_id")

    # ========== Facts 表删除字段 ==========
    op.drop_column("facts", "access_count")
    op.drop_column("facts", "last_accessed_at")
    op.drop_column("facts", "decay_factor")
    op.drop_column("facts", "confidence")
    op.drop_column("facts", "embedding")
    op.drop_column("facts", "content_hash")
    op.drop_column("facts", "superseded_at")
    op.drop_column("facts", "superseded_by")
    op.drop_column("facts", "importance")

    # ========== EngineTraces 表删除字段 ==========
    op.drop_column("engine_traces", "parent_trace_id")
    op.drop_column("engine_traces", "model_config")
    op.drop_column("engine_traces", "template_name")
    op.drop_column("engine_traces", "full_messages")
    op.drop_column("engine_traces", "prompt_task")
    op.drop_column("engine_traces", "prompt_context")
    op.drop_column("engine_traces", "prompt_system")

    # ========== Chapters 表删除字段 ==========
    op.drop_column("chapters", "needs_manual_review")
    op.drop_column("chapters", "quality_passed")
    op.drop_column("chapters", "quality_score")
    op.drop_column("chapters", "metadata")
    op.drop_column("chapters", "trace_id")
    op.drop_column("chapters", "spec_id")
    op.drop_column("chapters", "rewrite_count")
