"""add chapter skeleton field

Revision ID: 00035_add_chapter_skeleton
Revises: 0003_extensions_enums
Create Date: 2026-02-07

为 Chapter 表添加 skeleton 字段，用于存储 M12 章节规格引擎的输出数据。
此迁移必须在 0004_add_performance_indexes 之前执行，因为后者会为 skeleton 字段创建索引。
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "00035_add_chapter_skeleton"
down_revision = "0003_extensions_enums"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """添加 skeleton 字段到 chapters 表。"""
    # 检查列是否已存在，避免重复添加
    op.execute("""
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_name = 'chapters' AND column_name = 'skeleton'
            ) THEN
                ALTER TABLE chapters ADD COLUMN skeleton JSONB;
                COMMENT ON COLUMN chapters.skeleton IS 'M12 章节规格引擎输出的结构化数据，包含章节大纲、情节要求、生成参数等';
            END IF;
        END $$;
    """)


def downgrade() -> None:
    """移除 skeleton 字段。"""
    op.execute("""
        ALTER TABLE chapters DROP COLUMN IF EXISTS skeleton;
    """)
