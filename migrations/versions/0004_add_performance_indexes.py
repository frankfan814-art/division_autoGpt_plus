"""add performance indexes

Revision ID: 0004_performance_indexes
Revises: 00035_add_chapter_skeleton
Create Date: 2026-02-07

添加性能优化索引，包括 pgvector 向量索引、全文搜索索引等。
"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "0004_performance_indexes"
down_revision = "00035_add_chapter_skeleton"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """创建性能优化索引。"""
    # pgvector 向量相似度搜索优化索引
    # 注意：ivfflat 索引需要表中有数据后才能创建最佳 lists 参数
    # 这里使用默认值，实际应用中可以根据数据量调整
    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_vector_chunk_embedding_vector
        ON vector_chunk
        USING ivfflat (embedding vector_cosine_ops)
        WITH (lists = 100);
    """)

    # 全文搜索索引 - 章节内容
    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_chapter_content_fts
        ON chapter
        USING gin(to_tsvector('simple', content));
    """)

    # 全文搜索索引 - 事实内容
    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_fact_content_fts
        ON fact
        USING gin(to_tsvector('simple', content));
    """)

    # 全文搜索索引 - 伏笔内容
    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_foreshadowing_content_fts
        ON foreshadowing
        USING gin(to_tsvector('simple', description));
    """)

    # 项目统计查询优化索引
    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_chapter_project_status
        ON chapter(project_id, status, deleted_at);
    """)

    # 引擎追踪查询优化索引
    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_engine_trace_project_status
        ON engine_trace(project_id, engine_id, status);
    """)

    # 伏笔回收章节索引
    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_foreshadowing_resolution_chapter
        ON foreshadowing(resolution_chapter)
        WHERE status != 'resolved';
    """)

    # 人物状态查询优化索引
    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_character_state_project_character
        ON character_state(project_id, character_id, last_appeared_chapter);
    """)

    # 质量报告查询优化索引
    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_quality_report_chapter_number
        ON quality_report(chapter_id, chapter_number);
    """)

    # 时间线事件时间范围索引
    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_timeline_event_time_range
        ON timeline_event(project_id, timeline_order);
    """)

    # 创建 GIN 索引用于 JSONB 字段查询优化
    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_chapter_skeleton_gin
        ON chapter USING gin(skeleton);
    """)

    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_project_engine_status_gin
        ON project USING gin(engine_status);
    """)

    op.execute("""
        CREATE INDEX IF NOT EXISTS idx_batch_task_results_gin
        ON batch_task USING gin(results);
    """)


def downgrade() -> None:
    """删除性能优化索引。"""
    # 删除 JSONB GIN 索引
    op.execute("DROP INDEX IF EXISTS idx_batch_task_results_gin")
    op.execute("DROP INDEX IF EXISTS idx_project_engine_status_gin")
    op.execute("DROP INDEX IF EXISTS idx_chapter_skeleton_gin")

    # 删除其他索引
    op.execute("DROP INDEX IF EXISTS idx_timeline_event_time_range")
    op.execute("DROP INDEX IF EXISTS idx_quality_report_chapter_number")
    op.execute("DROP INDEX IF EXISTS idx_character_state_project_character")
    op.execute("DROP INDEX IF EXISTS idx_foreshadowing_resolution_chapter")
    op.execute("DROP INDEX IF EXISTS idx_engine_trace_project_status")
    op.execute("DROP INDEX IF EXISTS idx_chapter_project_status")
    op.execute("DROP INDEX IF EXISTS idx_foreshadowing_content_fts")
    op.execute("DROP INDEX IF EXISTS idx_fact_content_fts")
    op.execute("DROP INDEX IF EXISTS idx_chapter_content_fts")
    op.execute("DROP INDEX IF EXISTS idx_vector_chunk_embedding_vector")
