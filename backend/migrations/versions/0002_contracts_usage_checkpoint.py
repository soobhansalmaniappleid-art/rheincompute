"""Add service contracts and durable usage synchronization position.

Revision ID: 0002_contracts_usage_checkpoint
Revises: 0001_initial
"""
from alembic import op
import sqlalchemy as sa

from app.core.models import Contract

revision = "0002_contracts_usage_checkpoint"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade():
    connection = op.get_bind()
    inspector = sa.inspect(connection)
    columns = {column["name"] for column in inspector.get_columns("gpu_nodes")}
    if "last_usage_sync_at" not in columns:
        op.add_column("gpu_nodes", sa.Column("last_usage_sync_at", sa.DateTime(timezone=True)))
    Contract.__table__.create(connection, checkfirst=True)
    invoice_columns = {column["name"] for column in sa.inspect(connection).get_columns("invoices")}
    if "contract_id" not in invoice_columns:
        op.add_column("invoices", sa.Column("contract_id", sa.UUID(), sa.ForeignKey("contracts.id")))


def downgrade():
    connection = op.get_bind()
    invoice_columns = {column["name"] for column in sa.inspect(connection).get_columns("invoices")}
    if "contract_id" in invoice_columns:
        op.drop_column("invoices", "contract_id")
    Contract.__table__.drop(connection, checkfirst=True)
    inspector = sa.inspect(connection)
    columns = {column["name"] for column in inspector.get_columns("gpu_nodes")}
    if "last_usage_sync_at" in columns:
        op.drop_column("gpu_nodes", "last_usage_sync_at")
