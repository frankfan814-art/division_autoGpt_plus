"""fix data model constraints and indexes

Revision ID: 0009
Revises: 0008
Create Date: 2026-02-13

修复数据模型问题：
1. 添加 projects.owner_id 外键约束到 users.id
2. 添加 chapters(project_id, chapter_number) 复合索引
3. 修复 users.api_key_expires_at 字段类型从 String(50) 到 DateTime
4. 修复 quality_reports.is_passed 和 needs_rewrite 字段类型从 Integer 到 Boolean
5. 修复 quality_rules.is_enabled 字段类型从 Integer 到 Boolean
6. 修复 chapter_versions.is_current 字段类型从 Integer 到 Boolean
7. 修复 reader_feedback.is_processed 字段类型从 Integer 到 Boolean
8. 修复 chapters.quality_passed 和 needs_manual_review 字段类型从 Integer 到 Boolean
9. 添加 engine_traces(project_id, engine_id, status) 复合索引
"""
from typing import Sequence, Union

from alembic import op


# revision identifiers, used by Alembic.
revision: str = '0009'
down_revision: Union[str, None] = '0008'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = '0008'


def upgrade() -> None:
    """应用数据模型修复。"""

    # 1. 添加 projects.owner_id 外键约束
    # 首先删除可能存在的无效外键引用（设置 owner_id 为 NULL）
    op.execute("""
        UPDATE projects SET owner_id = NULL
        WHERE owner_id IS NOT NULL
        AND owner_id NOT IN (SELECT id FROM users)
    """)

    # 添加外键约束
    op.create_foreign_key(
        'fk_projects_owner_id_users',
        'projects',
        'users',
        ['owner_id'],
        ['id'],
        ondelete='SET NULL'
    )

    # 2. 添加 chapters(project_id, chapter_number) 复合索引
    op.create_index(
        'ix_chapters_project_chapter_number',
        'chapters',
        ['project_id', 'chapter_number'],
        unique=False
    )

    # 3. 修复 users.api_key_expires_at 字段类型
    # PostgreSQL 允许使用 USING 子句进行类型转换
    op.execute(r"""
        ALTER TABLE users
        ALTER COLUMN api_key_expires_at TYPE TIMESTAMP
        USING CASE
            WHEN api_key_expires_at IS NULL THEN NULL
            WHEN api_key_expires_at ~ '^\d{4}-\d{2}-\d{2}' THEN
                api_key_expires_at::TIMESTAMP
            ELSE NULL
        END
    """)

    # 4. 修复 quality_reports 表中的布尔字段
    # is_passed: Integer -> Boolean
    op.execute("""
        ALTER TABLE quality_reports
        ALTER COLUMN is_passed TYPE BOOLEAN
        USING CASE
            WHEN is_passed = 0 THEN FALSE
            WHEN is_passed = 1 THEN TRUE
            ELSE FALSE
        END
    """)

    # needs_rewrite: Integer -> Boolean
    op.execute("""
        ALTER TABLE quality_reports
        ALTER COLUMN needs_rewrite TYPE BOOLEAN
        USING CASE
            WHEN needs_rewrite = 0 THEN FALSE
            WHEN needs_rewrite = 1 THEN TRUE
            ELSE FALSE
        END
    """)

    # 5. 修复 quality_rules.is_enabled 字段
    op.execute("""
        ALTER TABLE quality_rules
        ALTER COLUMN is_enabled TYPE BOOLEAN
        USING CASE
            WHEN is_enabled = 0 THEN FALSE
            WHEN is_enabled = 1 THEN TRUE
            ELSE TRUE
        END
    """)

    # 6. 修复 chapter_versions.is_current 字段
    op.execute("""
        ALTER TABLE chapter_versions
        ALTER COLUMN is_current TYPE BOOLEAN
        USING CASE
            WHEN is_current = 0 THEN FALSE
            WHEN is_current = 1 THEN TRUE
            ELSE FALSE
        END
    """)

    # 7. 修复 reader_feedback.is_processed 字段
    op.execute("""
        ALTER TABLE reader_feedback
        ALTER COLUMN is_processed TYPE BOOLEAN
        USING CASE
            WHEN is_processed = 0 THEN FALSE
            WHEN is_processed = 1 THEN TRUE
            ELSE FALSE
        END
    """)

    # 8. 修复 chapters.quality_passed 和 needs_manual_review 字段
    op.execute("""
        ALTER TABLE chapters
        ALTER COLUMN quality_passed TYPE BOOLEAN
        USING CASE
            WHEN quality_passed = 0 THEN FALSE
            WHEN quality_passed = 1 THEN TRUE
            ELSE TRUE
        END
    """)

    op.execute("""
        ALTER TABLE chapters
        ALTER COLUMN needs_manual_review TYPE BOOLEAN
        USING CASE
            WHEN needs_manual_review = 0 THEN FALSE
            WHEN needs_manual_review = 1 THEN TRUE
            ELSE FALSE
        END
    """)

    # 9. 添加 engine_traces(project_id, engine_id, status) 复合索引
    op.create_index(
        'ix_engine_traces_project_engine_status',
        'engine_traces',
        ['project_id', 'engine_id', 'status'],
        unique=False
    )


def downgrade() -> None:
    """回滚数据模型修复。"""

    # 9. 删除 engine_traces 复合索引
    op.drop_index('ix_engine_traces_project_engine_status', 'engine_traces')

    # 8. 回滚 chapters 布尔字段
    op.execute("""
        ALTER TABLE chapters
        ALTER COLUMN needs_manual_review TYPE INTEGER
        USING CASE
            WHEN needs_manual_review THEN 1
            ELSE 0
        END
    """)

    op.execute("""
        ALTER TABLE chapters
        ALTER COLUMN quality_passed TYPE INTEGER
        USING CASE
            WHEN quality_passed THEN 1
            ELSE 0
        END
    """)

    # 7. 回滚 reader_feedback.is_processed
    op.execute("""
        ALTER TABLE reader_feedback
        ALTER COLUMN is_processed TYPE INTEGER
        USING CASE
            WHEN is_processed THEN 1
            ELSE 0
        END
    """)

    # 6. 回滚 chapter_versions.is_current
    op.execute("""
        ALTER TABLE chapter_versions
        ALTER COLUMN is_current TYPE INTEGER
        USING CASE
            WHEN is_current THEN 1
            ELSE 0
        END
    """)

    # 5. 回滚 quality_rules.is_enabled
    op.execute("""
        ALTER TABLE quality_rules
        ALTER COLUMN is_enabled TYPE INTEGER
        USING CASE
            WHEN is_enabled THEN 1
            ELSE 0
        END
    """)

    # 4. 回滚 quality_reports 布尔字段
    op.execute("""
        ALTER TABLE quality_reports
        ALTER COLUMN needs_rewrite TYPE INTEGER
        USING CASE
            WHEN needs_rewrite THEN 1
            ELSE 0
        END
    """)

    op.execute("""
        ALTER TABLE quality_reports
        ALTER COLUMN is_passed TYPE INTEGER
        USING CASE
            WHEN is_passed THEN 1
            ELSE 0
        END
    """)

    # 3. 回滚 users.api_key_expires_at 字段类型
    op.execute("""
        ALTER TABLE users
        ALTER COLUMN api_key_expires_at TYPE VARCHAR(50)
        USING CASE
            WHEN api_key_expires_at IS NULL THEN NULL
            ELSE to_char(api_key_expires_at, 'YYYY-MM-DD HH24:MI:SS')
        END
    """)

    # 2. 删除 chapters 复合索引
    op.drop_index('ix_chapters_project_chapter_number', 'chapters')

    # 1. 删除外键约束
    op.drop_constraint('fk_projects_owner_id_users', 'projects', type_='foreignkey')
