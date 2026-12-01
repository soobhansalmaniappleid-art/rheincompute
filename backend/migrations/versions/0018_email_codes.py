"""Email verification, password-reset codes and the transactional email outbox.

Revision ID: 0018_email_codes
Revises: 0017_self_service_compute
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID

revision = "0018_email_codes"
down_revision = "0017_self_service_compute"
branch_labels = None
depends_on = None


def upgrade():
    # 0001 builds tables from the current models, so a fresh database may already have these.
    inspector = sa.inspect(op.get_bind())
    tables = set(inspector.get_table_names())
    if "email_verified_at" not in {item["name"] for item in inspector.get_columns("users")}:
        op.add_column("users", sa.Column("email_verified_at", sa.DateTime(timezone=True)))
        # Accounts that existed before verification was introduced keep working.
        op.execute("UPDATE users SET email_verified_at = created_at")
    if "verification_codes" not in tables:
        op.create_table("verification_codes",
            sa.Column("id", UUID(as_uuid=True), primary_key=True),
            sa.Column("user_id", UUID(as_uuid=True), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
            sa.Column("purpose", sa.String(24), nullable=False),
            sa.Column("code_hash", sa.String(64), nullable=False),
            sa.Column("attempts", sa.Integer(), nullable=False),
            sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("consumed_at", sa.DateTime(timezone=True)),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
        op.create_index("ix_verification_codes_user_purpose", "verification_codes", ["user_id", "purpose"])
    if "email_outbox" not in tables:
        op.create_table("email_outbox",
            sa.Column("id", UUID(as_uuid=True), primary_key=True),
            sa.Column("recipient", sa.String(320), nullable=False),
            sa.Column("subject", sa.String(200), nullable=False),
            sa.Column("body", sa.Text(), nullable=False),
            sa.Column("status", sa.String(16), nullable=False),
            sa.Column("attempts", sa.Integer(), nullable=False),
            sa.Column("last_error", sa.String(300)),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
            sa.Column("sent_at", sa.DateTime(timezone=True)))
        op.create_index("ix_email_outbox_status", "email_outbox", ["status"])


def downgrade():
    op.drop_table("email_outbox")
    op.drop_table("verification_codes")
    op.drop_column("users", "email_verified_at")
