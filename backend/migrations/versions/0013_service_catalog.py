"""Reviewed service catalog and structured infrastructure requests.

Revision ID: 0013_service_catalog
Revises: 0012_billing_snapshots
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB

revision = "0013_service_catalog"
down_revision = "0012_billing_snapshots"
branch_labels = None
depends_on = None


def upgrade():
    if "service_packages" not in sa.inspect(op.get_bind()).get_table_names():
        op.create_table("service_packages",
            sa.Column("id", UUID(as_uuid=True), primary_key=True),
            sa.Column("name", sa.String(120), nullable=False),
            sa.Column("name_de", sa.String(120), nullable=False),
            sa.Column("summary", sa.String(1000), nullable=False),
            sa.Column("summary_de", sa.String(1000), nullable=False),
            sa.Column("scope", sa.Text(), nullable=False),
            sa.Column("scope_de", sa.Text(), nullable=False),
            sa.Column("setup_fee_eur", sa.Numeric(12, 2), nullable=True),
            sa.Column("monthly_fee_eur", sa.Numeric(12, 2), nullable=True),
            sa.Column("status", sa.String(24), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False))
        op.create_index("ix_service_packages_status", "service_packages", ["status"])
    columns = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("leads")}
    for name, default in (("workload_type", "inference"), ("deployment_target", "provider_cloud"), ("requested_runtime", "vllm")):
        if name not in columns:
            op.add_column("leads", sa.Column(name, sa.String(24), nullable=False, server_default=default))
    if "existing_infrastructure" not in columns:
        op.add_column("leads", sa.Column("existing_infrastructure", sa.Text(), nullable=False, server_default=""))
    if "package_snapshot" not in columns:
        op.add_column("leads", sa.Column("package_snapshot", JSONB(), nullable=False, server_default="{}"))
    if "service_package_id" not in columns:
        op.add_column("leads", sa.Column("service_package_id", UUID(as_uuid=True), nullable=True))
        op.create_foreign_key("leads_service_package_id_fkey", "leads", "service_packages", ["service_package_id"], ["id"], ondelete="SET NULL")


def downgrade():
    for name in ("service_package_id", "package_snapshot", "existing_infrastructure", "requested_runtime", "deployment_target", "workload_type"):
        op.drop_column("leads", name)
    op.drop_table("service_packages")
