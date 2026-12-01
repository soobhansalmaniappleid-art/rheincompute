"""SSH keys for GPU instance access and low-credit notification state.

Revision ID: 0019_instance_access
Revises: 0018_email_codes
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

revision = "0019_instance_access"
down_revision = "0018_email_codes"
branch_labels = None
depends_on = None


def upgrade():
    # 0001 builds tables from the current models, so a fresh database may already have these.
    inspector = sa.inspect(op.get_bind())

    def add(table, column):
        if column.name not in {item["name"] for item in inspector.get_columns(table)}:
            op.add_column(table, column)

    add("compute_instances", sa.Column("authorized_keys", sa.Text(), nullable=False, server_default=""))
    add("compute_instances", sa.Column("ssh_user", sa.String(32)))
    add("organizations", sa.Column("low_credit_notified_at", sa.DateTime(timezone=True)))
    if "ssh_keys" not in inspector.get_table_names():
        op.create_table("ssh_keys",
            sa.Column("id", UUID(as_uuid=True), primary_key=True),
            sa.Column("organization_id", UUID(as_uuid=True), sa.ForeignKey("organizations.id"), nullable=False),
            sa.Column("name", sa.String(80), nullable=False),
            sa.Column("public_key", sa.Text(), nullable=False),
            sa.Column("fingerprint", sa.String(64), nullable=False),
            sa.Column("created_by", UUID(as_uuid=True), sa.ForeignKey("users.id"), nullable=False),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.UniqueConstraint("organization_id", "fingerprint", name="uq_ssh_keys_organization_fingerprint"))
        op.create_index("ix_ssh_keys_organization_id", "ssh_keys", ["organization_id"])


def downgrade():
    op.drop_table("ssh_keys")
    op.drop_column("organizations", "low_credit_notified_at")
    op.drop_column("compute_instances", "ssh_user")
    op.drop_column("compute_instances", "authorized_keys")
