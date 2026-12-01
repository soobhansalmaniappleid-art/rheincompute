"""Instance activity log, manual snapshot requests and the instance-to-node link.

Revision ID: 0021_instance_details
Revises: 0020_agency_billing
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

revision = "0021_instance_details"
down_revision = "0020_agency_billing"
branch_labels = None
depends_on = None


def upgrade():
    # 0001 builds tables from the current models, so a fresh database may already have these.
    inspector = sa.inspect(op.get_bind())
    tables = set(inspector.get_table_names())
    if "node_id" not in {item["name"] for item in inspector.get_columns("compute_instances")}:
        op.add_column("compute_instances", sa.Column("node_id", UUID(as_uuid=True), sa.ForeignKey("gpu_nodes.id")))
    if "compute_events" not in tables:
        op.create_table("compute_events",
            sa.Column("id", UUID(as_uuid=True), primary_key=True),
            sa.Column("instance_id", UUID(as_uuid=True), sa.ForeignKey("compute_instances.id", ondelete="CASCADE"), nullable=False),
            sa.Column("kind", sa.String(40), nullable=False),
            sa.Column("message", sa.String(300), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
        op.create_index("ix_compute_events_instance_id", "compute_events", ["instance_id"])
        op.create_index("ix_compute_events_created_at", "compute_events", ["created_at"])
    if "compute_snapshots" not in tables:
        op.create_table("compute_snapshots",
            sa.Column("id", UUID(as_uuid=True), primary_key=True),
            sa.Column("instance_id", UUID(as_uuid=True), sa.ForeignKey("compute_instances.id", ondelete="CASCADE"), nullable=False),
            sa.Column("organization_id", UUID(as_uuid=True), sa.ForeignKey("organizations.id"), nullable=False),
            sa.Column("name", sa.String(80), nullable=False),
            sa.Column("status", sa.String(16), nullable=False),
            sa.Column("provider_reference", sa.String(200)),
            sa.Column("note", sa.String(300), nullable=False),
            sa.Column("requested_by", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("completed_at", sa.DateTime(timezone=True)))
        op.create_index("ix_compute_snapshots_instance_id", "compute_snapshots", ["instance_id"])
        op.create_index("ix_compute_snapshots_organization_id", "compute_snapshots", ["organization_id"])
        op.create_index("ix_compute_snapshots_status", "compute_snapshots", ["status"])


def downgrade():
    op.drop_table("compute_snapshots")
    op.drop_table("compute_events")
    op.drop_column("compute_instances", "node_id")
