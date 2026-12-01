"""Separate staff roles from organization memberships.

Revision ID: 0004_system_roles
Revises: 0003_lead_context_length
"""
from alembic import op
import sqlalchemy as sa

revision = "0004_system_roles"
down_revision = "0003_lead_context_length"
branch_labels = None
depends_on = None


def upgrade():
    connection = op.get_bind()
    columns = {column["name"] for column in sa.inspect(connection).get_columns("users")}
    if "system_role" not in columns:
        op.add_column("users", sa.Column("system_role", sa.String(length=20), nullable=True))
    connection.execute(sa.text("UPDATE users SET system_role = 'super_admin' WHERE is_admin = true AND (system_role IS NULL OR system_role = 'customer')"))
    connection.execute(sa.text("UPDATE users SET system_role = 'customer' WHERE system_role IS NULL"))
    op.alter_column("users", "system_role", nullable=False)


def downgrade():
    if "system_role" in {column["name"] for column in sa.inspect(op.get_bind()).get_columns("users")}:
        op.drop_column("users", "system_role")
