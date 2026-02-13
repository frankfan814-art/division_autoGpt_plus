"""initial schema

Revision ID: 0001_initial
Revises: 
Create Date: 2026-02-07
"""

from alembic import op

# revision identifiers, used by Alembic.
revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create all tables from SQLAlchemy metadata."""
    from src.models.base import Base

    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    """Drop all tables."""
    from src.models.base import Base

    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)
