"""fix fact datetime fields

Revision ID: 0007_fix_fact_datetime_fields
Revises: 0006_add_external_trace_id
Create Date: 2026-02-08

修复 facts 表中的 superseded_at 和 last_accessed_at 字段类型，
从 String 改为 DateTime 以匹配模型定义。
"""

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "0007_fix_fact_datetime_fields"
down_revision = "0006_add_external_trace_id"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """修复 facts 表字段类型。"""

    # 将 superseded_at 从 String 改为 DateTime
    # PostgreSQL 需要先删除可能存在的数据，然后转换类型
    op.execute("""
        ALTER TABLE facts
        ALTER COLUMN superseded_at TYPE TIMESTAMP USING NULLIF(superseded_at, '')::TIMESTAMP;
    """)

    # 将 last_accessed_at 从 String 改为 DateTime
    op.execute("""
        ALTER TABLE facts
        ALTER COLUMN last_accessed_at TYPE TIMESTAMP USING NULLIF(last_accessed_at, '')::TIMESTAMP;
    """)


def downgrade() -> None:
    """回滚：将字段类型改回 String。"""

    # 将 superseded_at 改回 String
    op.execute("""
        ALTER TABLE facts
        ALTER COLUMN superseded_at TYPE VARCHAR(64);
    """)

    # 将 last_accessed_at 改回 String
    op.execute("""
        ALTER TABLE facts
        ALTER COLUMN last_accessed_at TYPE VARCHAR(64);
    """)
