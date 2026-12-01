"""Opt-in public price breakdown per GPU offer.

Revision ID: 0022_offer_breakdown
Revises: 0021_instance_details
"""
from alembic import op
import sqlalchemy as sa

revision = "0022_offer_breakdown"
down_revision = "0021_instance_details"
branch_labels = None
depends_on = None


def upgrade():
    # 0001 builds tables from the current models, so a fresh database may already have this.
    columns = {item["name"] for item in sa.inspect(op.get_bind()).get_columns("gpu_offers")}
    if "show_breakdown" not in columns:
        op.add_column("gpu_offers", sa.Column("show_breakdown", sa.Boolean(), nullable=False, server_default="false"))


def downgrade():
    op.drop_column("gpu_offers", "show_breakdown")
