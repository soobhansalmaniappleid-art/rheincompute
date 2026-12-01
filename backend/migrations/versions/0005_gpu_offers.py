"""Record reviewed provider GPU offers and optional node attribution.

Revision ID: 0005_gpu_offers
Revises: 0004_system_roles
"""
from alembic import op
import sqlalchemy as sa

from app.core.models import GpuOffer

revision = "0005_gpu_offers"
down_revision = "0004_system_roles"
branch_labels = None
depends_on = None


def upgrade():
    connection = op.get_bind()
    GpuOffer.__table__.create(connection, checkfirst=True)
    if "offer_id" not in {column["name"] for column in sa.inspect(connection).get_columns("gpu_nodes")}:
        op.add_column("gpu_nodes", sa.Column("offer_id", sa.UUID(), sa.ForeignKey("gpu_offers.id")))


def downgrade():
    connection = op.get_bind()
    if "offer_id" in {column["name"] for column in sa.inspect(connection).get_columns("gpu_nodes")}:
        op.drop_column("gpu_nodes", "offer_id")
    GpuOffer.__table__.drop(connection, checkfirst=True)
