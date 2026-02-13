"""add batch generation task table

Revision ID: 0002_add_batch_task
Revises: 0001_initial
Create Date: 2026-02-07

添加批量生成任务表，用于跟踪批量章节生成任务的状态和结果。
"""

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "0002_add_batch_task"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """创建批量生成任务表。"""
    # 创建 batch_task 表
    op.create_table(
        "batch_task",
        sa.Column(
            "id",
            sa.String(36),
            primary_key=True,
            comment="主键（UUID）",
        ),
        sa.Column(
            "project_id",
            sa.String(36),
            nullable=False,
            index=True,
            comment="关联的项目 ID",
        ),
        sa.Column(
            "task_id",
            sa.String(100),
            nullable=False,
            unique=True,
            index=True,
            comment="任务唯一标识符",
        ),
        sa.Column(
            "task_name",
            sa.String(255),
            nullable=True,
            comment="任务名称",
        ),
        sa.Column(
            "start_chapter",
            sa.Integer(),
            nullable=False,
            comment="起始章节号",
        ),
        sa.Column(
            "end_chapter",
            sa.Integer(),
            nullable=False,
            comment="结束章节号",
        ),
        sa.Column(
            "total_chapters",
            sa.Integer(),
            nullable=False,
            comment="总章节数",
        ),
        sa.Column(
            "status",
            sa.String(20),
            nullable=False,
            default="pending",
            index=True,
            comment="任务状态",
        ),
        sa.Column(
            "progress",
            sa.Integer(),
            nullable=False,
            default=0,
            comment="进度百分比 (0-100)",
        ),
        sa.Column(
            "completed_chapters",
            sa.Integer(),
            nullable=False,
            default=0,
            comment="已完成章节数",
        ),
        sa.Column(
            "failed_chapters",
            sa.Integer(),
            nullable=False,
            default=0,
            comment="失败章节数",
        ),
        sa.Column(
            "config",
            postgresql.JSON(),
            nullable=True,
            comment="生成配置参数",
        ),
        sa.Column(
            "context",
            postgresql.JSON(),
            nullable=True,
            comment="生成上下文",
        ),
        sa.Column(
            "include_quality",
            sa.Boolean(),
            nullable=False,
            default=True,
            comment="是否包含质量审核",
        ),
        sa.Column(
            "started_at",
            sa.DateTime(timezone=True),
            nullable=True,
            comment="任务开始时间",
        ),
        sa.Column(
            "completed_at",
            sa.DateTime(timezone=True),
            nullable=True,
            comment="任务完成时间",
        ),
        sa.Column(
            "error_message",
            sa.Text(),
            nullable=True,
            comment="错误信息",
        ),
        sa.Column(
            "total_words",
            sa.Integer(),
            nullable=True,
            comment="总字数",
        ),
        sa.Column(
            "average_quality_score",
            sa.Integer(),
            nullable=True,
            comment="平均质量分数",
        ),
        sa.Column(
            "total_cost",
            sa.Integer(),
            nullable=True,
            comment="总成本（分）",
        ),
        sa.Column(
            "results",
            postgresql.JSON(),
            nullable=True,
            comment="生成结果详情列表",
        ),
        sa.Column(
            "summary",
            sa.Text(),
            nullable=True,
            comment="任务摘要",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
            comment="创建时间",
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("NOW()"),
            comment="更新时间",
        ),
        sa.Column(
            "deleted_at",
            sa.DateTime(timezone=True),
            nullable=True,
            comment="删除时间（软删除）",
        ),
        comment="批量生成任务表",
    )

    # 创建外键约束
    op.create_foreign_key(
        "fk_batch_task_project_id",
        "batch_task",
        "projects",
        ["project_id"],
        ["id"],
        ondelete="CASCADE",
    )

    # 创建复合索引优化查询
    op.create_index(
        "idx_batch_task_project_status",
        "batch_task",
        ["project_id", "status"],
        comment="项目+状态复合索引",
    )

    op.create_index(
        "idx_batch_task_created_at",
        "batch_task",
        ["created_at"],
        comment="创建时间索引（用于按时间排序）",
    )

    op.create_index(
        "idx_batch_task_project_created",
        "batch_task",
        ["project_id", "created_at"],
        comment="项目+创建时间复合索引",
    )


def downgrade() -> None:
    """删除批量生成任务表。"""
    # 删除索引
    op.drop_index("idx_batch_task_project_created", table_name="batch_task")
    op.drop_index("idx_batch_task_created_at", table_name="batch_task")
    op.drop_index("idx_batch_task_project_status", table_name="batch_task")

    # 删除外键约束
    op.drop_constraint("fk_batch_task_project_id", "batch_task", type_="foreignkey")

    # 删除表
    op.drop_table("batch_task")
