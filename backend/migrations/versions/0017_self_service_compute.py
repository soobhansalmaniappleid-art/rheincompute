"""Prepaid credit ledger and self-service GPU instances.

Revision ID: 0017_self_service_compute
Revises: 0016_agent_registration
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

revision = "0017_self_service_compute"
down_revision = "0016_agent_registration"
branch_labels = None
depends_on = None


def upgrade():
    # 0001 builds tables from the current models, so a fresh database may already have these.
    inspector = sa.inspect(op.get_bind())
    tables = set(inspector.get_table_names())

    def add(table, column):
        if column.name not in {item["name"] for item in inspector.get_columns(table)}:
            op.add_column(table, column)

    add("organizations", sa.Column("compute_enabled", sa.Boolean(), nullable=False, server_default="false"))
    add("providers", sa.Column("adapter", sa.String(40), nullable=False, server_default="manual"))
    add("providers", sa.Column("adapter_verified_at", sa.DateTime(timezone=True)))
    add("gpu_offers", sa.Column("provider_sku", sa.String(120)))
    add("gpu_offers", sa.Column("self_service", sa.Boolean(), nullable=False, server_default="false"))
    add("gpu_offers", sa.Column("customer_hourly_eur", sa.Numeric(12, 4)))
    if "credit_entries" not in tables:
        op.create_table("credit_entries",
            sa.Column("id", UUID(as_uuid=True), primary_key=True),
            sa.Column("organization_id", UUID(as_uuid=True), sa.ForeignKey("organizations.id"), nullable=False),
            sa.Column("amount_eur", sa.Numeric(14, 4), nullable=False),
            sa.Column("kind", sa.String(24), nullable=False),
            sa.Column("reference", sa.String(200), nullable=False),
            sa.Column("description", sa.String(300), nullable=False),
            sa.Column("created_by", UUID(as_uuid=True), sa.ForeignKey("users.id")),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("kind", "reference", name="uq_credit_entries_kind_reference"))
        op.create_index("ix_credit_entries_organization_id", "credit_entries", ["organization_id"])
        op.create_index("ix_credit_entries_created_at", "credit_entries", ["created_at"])
    if "compute_instances" not in tables:
        op.create_table("compute_instances",
            sa.Column("id", UUID(as_uuid=True), primary_key=True),
            sa.Column("organization_id", UUID(as_uuid=True), sa.ForeignKey("organizations.id"), nullable=False),
            sa.Column("offer_id", UUID(as_uuid=True), sa.ForeignKey("gpu_offers.id"), nullable=False),
            sa.Column("provider_id", UUID(as_uuid=True), sa.ForeignKey("providers.id"), nullable=False),
            sa.Column("name", sa.String(80), nullable=False),
            sa.Column("runtime", sa.String(24), nullable=False),
            sa.Column("model_id", sa.String(220)),
            sa.Column("status", sa.String(24), nullable=False),
            sa.Column("status_detail", sa.String(500), nullable=False),
            sa.Column("hourly_price_eur", sa.Numeric(12, 4), nullable=False),
            sa.Column("provider_server_id", sa.String(200)),
            sa.Column("public_address", sa.String(80)),
            sa.Column("requested_by", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("started_at", sa.DateTime(timezone=True)),
            sa.Column("billed_until", sa.DateTime(timezone=True)),
            sa.Column("stopped_at", sa.DateTime(timezone=True)),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False))
        op.create_index("ix_compute_instances_organization_id", "compute_instances", ["organization_id"])
        op.create_index("ix_compute_instances_status", "compute_instances", ["status"])


def downgrade():
    op.drop_table("compute_instances")
    op.drop_table("credit_entries")
    op.drop_column("gpu_offers", "customer_hourly_eur")
    op.drop_column("gpu_offers", "self_service")
    op.drop_column("gpu_offers", "provider_sku")
    op.drop_column("providers", "adapter_verified_at")
    op.drop_column("providers", "adapter")
    op.drop_column("organizations", "compute_enabled")
