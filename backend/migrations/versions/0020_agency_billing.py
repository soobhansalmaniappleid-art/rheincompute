"""Per-organization key caps, billing addresses and legally numbered invoices.

Revision ID: 0020_agency_billing
Revises: 0019_instance_access
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB

revision = "0020_agency_billing"
down_revision = "0019_instance_access"
branch_labels = None
depends_on = None

ORGANIZATION_COLUMNS = [
    sa.Column("max_active_keys", sa.Integer(), nullable=False, server_default="5"),
    sa.Column("billing_street", sa.String(200)),
    sa.Column("billing_postal_code", sa.String(20)),
    sa.Column("billing_city", sa.String(120)),
    sa.Column("vat_id", sa.String(20)),
]
INVOICE_COLUMNS = [
    sa.Column("invoice_number", sa.String(24)),
    sa.Column("issued_at", sa.DateTime(timezone=True)),
    sa.Column("vat_rate", sa.Numeric(5, 2)),
    sa.Column("recipient", JSONB()),
]


def upgrade():
    # 0001 builds tables from the current models, so a fresh database may already have these.
    inspector = sa.inspect(op.get_bind())
    for table, columns in (("organizations", ORGANIZATION_COLUMNS), ("invoices", INVOICE_COLUMNS)):
        existing = {item["name"] for item in inspector.get_columns(table)}
        for column in columns:
            if column.name not in existing:
                op.add_column(table, column)
    if "invoices_invoice_number_key" not in {item["name"] for item in inspector.get_unique_constraints("invoices")}:
        op.create_unique_constraint("invoices_invoice_number_key", "invoices", ["invoice_number"])
    if "invoice_counters" not in inspector.get_table_names():
        op.create_table("invoice_counters",
            sa.Column("year", sa.Integer(), primary_key=True, autoincrement=False),
            sa.Column("last", sa.Integer(), nullable=False))


def downgrade():
    op.drop_table("invoice_counters")
    op.drop_constraint("invoices_invoice_number_key", "invoices", type_="unique")
    for column in INVOICE_COLUMNS:
        op.drop_column("invoices", column.name)
    for column in ORGANIZATION_COLUMNS:
        op.drop_column("organizations", column.name)
