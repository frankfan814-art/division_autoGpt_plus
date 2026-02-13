"""add external_trace_id to engine_traces

Revision ID: 0006_add_external_trace_id
Revises: 0005_rewrite_and_tracking
Create Date: 2026-02-08

添加 external_trace_id 字段到 engine_traces 表，
用于保存用户提供的原始 traceId。
"""

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "0006_add_external_trace_id"
down_revision = "0005_rewrite_and_tracking"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """添加 external_trace_id 字段。"""

    # 添加 external_trace_id 字段
    op.add_column(
        "engine_traces",
        sa.Column("external_trace_id", sa.String(200), nullable=True)
    )

    # 创建索引
    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_engine_traces_external_trace_id
        ON engine_traces(external_trace_id)
        WHERE external_trace_id IS NOT NULL;
    """)


def downgrade() -> None:
    """回滚：删除 external_trace_id 字段和索引。"""

    # 删除索引
    op.execute("DROP INDEX IF EXISTS idx_engine_traces_external_trace_id")

    # 删除字段
    op.drop_column("engine_traces", "external_trace_id")
