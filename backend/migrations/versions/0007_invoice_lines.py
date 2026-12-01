"""Split invoice charges into auditable customer line categories.

Revision ID: 0007_invoice_lines
Revises: 0006_node_resources
"""
from alembic import op
import sqlalchemy as sa

revision = "0007_invoice_lines"
down_revision = "0006_node_resources"
branch_labels = None
depends_on = None


def upgrade():
    connection = op.get_bind()
    columns = {column["name"] for column in sa.inspect(connection).get_columns("invoices")}
    for name in ("storage_eur", "network_eur", "setup_eur", "additional_eur"):
        if name not in columns:
            op.add_column("invoices", sa.Column(name, sa.Numeric(12, 2), nullable=False, server_default="0"))
    if "additional_description" not in columns:
        op.add_column("invoices", sa.Column("additional_description", sa.Text(), nullable=False, server_default=""))
    if "storage_eur" not in columns:
        connection.execute(sa.text("UPDATE invoices SET storage_eur = storage_network_eur WHERE storage_network_eur > 0"))


def downgrade():
    columns = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("invoices")}
    for name in ("additional_description", "additional_eur", "setup_eur", "network_eur", "storage_eur"):
        if name in columns:
            op.drop_column("invoices", name)
