"""Categorize recorded supplier costs and preserve invoice cost snapshots.

Revision ID: 0012_billing_snapshots
Revises: 0011_admin_lifecycle
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = "0012_billing_snapshots"
down_revision = "0011_admin_lifecycle"
branch_labels = None
depends_on = None


def upgrade():
    # The original baseline migration uses metadata.create_all; support both a
    # fresh database and an existing schema upgraded from the previous revision.
    inspector = sa.inspect(op.get_bind())
    if "category" not in {column["name"] for column in inspector.get_columns("provider_charges")}:
        op.add_column("provider_charges", sa.Column("category", sa.String(16), nullable=False, server_default="other"))
    if "provider_lines" not in {column["name"] for column in inspector.get_columns("invoices")}:
        op.add_column("invoices", sa.Column("provider_lines", postgresql.JSONB(), nullable=False, server_default="[]"))
    # Existing category attribution is unknown. Preserve the actual stored total,
    # without guessing from current provider records or rewriting old invoices.
    op.execute("""UPDATE invoices SET provider_lines = jsonb_build_array(jsonb_build_object(
        'category', 'other', 'amount_eur', provider_cost_eur::text,
        'description', 'Legacy provider total; category not recorded',
        'external_reference', NULL)) WHERE provider_cost_eur <> 0 AND provider_lines = '[]'::jsonb""")


def downgrade():
    op.drop_column("invoices", "provider_lines")
    op.drop_column("provider_charges", "category")
