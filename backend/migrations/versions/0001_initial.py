"""Initial control plane schema.

Revision ID: 0001_initial
Revises:
"""
from alembic import op

from app.core.database import Base
from app.core import models  # noqa: F401

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    connection = op.get_bind()
    Base.metadata.create_all(connection)


def downgrade():
    connection = op.get_bind()
    Base.metadata.drop_all(connection)
