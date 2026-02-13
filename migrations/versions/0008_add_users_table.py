"""add users table

Revision ID: 0008
Revises: 0007
Create Date: 2026-02-08 18:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '0008'
down_revision: Union[str, None] = '0007'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = '0007'


def upgrade() -> None:
    """创建用户表。"""
    op.create_table(
        'users',
        sa.Column('id', sa.String(64), primary_key=True),
        sa.Column('username', sa.String(50), nullable=False, unique=True, index=True),
        sa.Column('email', sa.String(255), nullable=False, unique=True, index=True),
        sa.Column('hashed_password', sa.String(255), nullable=False),
        sa.Column('full_name', sa.String(100), nullable=True),
        sa.Column('is_active', sa.Boolean(), default=True, nullable=False),
        sa.Column('is_superuser', sa.Boolean(), default=False, nullable=False),
        sa.Column('api_key', sa.String(100), unique=True, index=True, nullable=True),
        sa.Column('api_key_expires_at', sa.String(50), nullable=True),
        sa.Column('preferences', sa.String(), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(), server_default=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('updated_at', sa.TIMESTAMP(), server_default=sa.text('CURRENT_TIMESTAMP'), onupdate=sa.text('CURRENT_TIMESTAMP'), nullable=False),
        sa.Column('deleted_at', sa.TIMESTAMP(), nullable=True),
    )

    # 创建初始管理员用户（密码: admin123，需要在实际使用中修改）
    from passlib.context import CryptContext

    pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
    hashed_password = pwd_context.hash("admin123")

    op.execute(
        sa.insert(sa.table(
            'users',
            sa.column('id'),
            sa.column('username'),
            sa.column('email'),
            sa.column('hashed_password'),
            sa.column('full_name'),
            sa.column('is_active'),
            sa.column('is_superuser'),
        )).values(
            id='usr_admin_001',
            username='admin',
            email='admin@novel-ai.local',
            hashed_password=hashed_password,
            full_name='系统管理员',
            is_active=True,
            is_superuser=True,
        )
    )


def downgrade() -> None:
    """删除用户表。"""
    op.drop_table('users')
