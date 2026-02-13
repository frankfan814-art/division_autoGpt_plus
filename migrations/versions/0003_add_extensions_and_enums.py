"""add database extensions and enum types

Revision ID: 0003_extensions_enums
Revises: 0002_add_batch_task
Create Date: 2026-02-07

添加 PostgreSQL 扩展和自定义枚举类型。
"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "0003_extensions_enums"
down_revision = "0002_add_batch_task"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """创建扩展和枚举类型。"""
    # 安装 PostgreSQL 扩展
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute('CREATE EXTENSION IF NOT EXISTS "uuid-ossp"')
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gin")

    # 创建枚举类型

    # 项目状态枚举
    op.execute("""
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'project_status') THEN
                CREATE TYPE project_status AS ENUM (
                    'draft',
                    'in_progress',
                    'completed',
                    'paused',
                    'cancelled'
                );
            END IF;
        END$$;
    """)

    # 章节状态枚举
    op.execute("""
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'chapter_status') THEN
                CREATE TYPE chapter_status AS ENUM (
                    'draft',
                    'generating',
                    'reviewing',
                    'completed',
                    'failed',
                    'needs_rewrite'
                );
            END IF;
        END$$;
    """)

    # 引擎状态枚举
    op.execute("""
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'engine_status') THEN
                CREATE TYPE engine_status AS ENUM (
                    'pending',
                    'running',
                    'success',
                    'failed',
                    'skipped'
                );
            END IF;
        END$$;
    """)

    # 质量报告状态枚举
    op.execute("""
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'quality_status') THEN
                CREATE TYPE quality_status AS ENUM (
                    'pending',
                    'passed',
                    'failed',
                    'needs_rewrite'
                );
            END IF;
        END$$;
    """)

    # 伏笔状态枚举
    op.execute("""
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'foreshadowing_status') THEN
                CREATE TYPE foreshadowing_status AS ENUM (
                    'planted',
                    'developing',
                    'resolved',
                    'abandoned'
                );
            END IF;
        END$$;
    """)

    # 记忆层级枚举
    op.execute("""
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'memory_level') THEN
                CREATE TYPE memory_level AS ENUM (
                    'l1',
                    'l2',
                    'l3'
                );
            END IF;
        END$$;
    """)

    # 创建触发器函数

    # 自动更新 updated_at 字段的函数
    op.execute("""
        CREATE OR REPLACE FUNCTION update_updated_at_column()
        RETURNS TRIGGER AS $$
        BEGIN
            NEW.updated_at = NOW();
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
    """)

    # 自动生成项目 ID 的函数
    op.execute("""
        CREATE OR REPLACE FUNCTION generate_project_id()
        RETURNS TRIGGER AS $$
        BEGIN
            IF NEW.id IS NULL OR NEW.id = '' THEN
                NEW.id := 'proj_' || encode(gen_random_bytes(12), 'hex');
            END IF;
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
    """)

    # 自动生成章节 ID 的函数
    op.execute("""
        CREATE OR REPLACE FUNCTION generate_chapter_id()
        RETURNS TRIGGER AS $$
        BEGIN
            IF NEW.id IS NULL OR NEW.id = '' THEN
                NEW.id := 'chap_' || encode(gen_random_bytes(12), 'hex');
            END IF;
            RETURN NEW;
        END;
        $$ LANGUAGE plpgsql;
    """)


def downgrade() -> None:
    """删除扩展和枚举类型。"""
    # 删除触发器函数
    op.execute("DROP FUNCTION IF EXISTS update_updated_at_column() CASCADE")
    op.execute("DROP FUNCTION IF EXISTS generate_project_id() CASCADE")
    op.execute("DROP FUNCTION IF EXISTS generate_chapter_id() CASCADE")

    # 删除枚举类型
    op.execute("DROP TYPE IF EXISTS memory_level CASCADE")
    op.execute("DROP TYPE IF EXISTS foreshadowing_status CASCADE")
    op.execute("DROP TYPE IF EXISTS quality_status CASCADE")
    op.execute("DROP TYPE IF EXISTS engine_status CASCADE")
    op.execute("DROP TYPE IF EXISTS chapter_status CASCADE")
    op.execute("DROP TYPE IF EXISTS project_status CASCADE")

    # 删除扩展
    op.execute("DROP EXTENSION IF EXISTS btree_gin CASCADE")
    op.execute('DROP EXTENSION IF EXISTS "uuid-ossp" CASCADE')
    op.execute("DROP EXTENSION IF EXISTS vector CASCADE")
