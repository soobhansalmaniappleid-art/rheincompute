"""Record requested context length on infrastructure leads.

Revision ID: 0003_lead_context_length
Revises: 0002_contracts_usage_checkpoint
"""
from alembic import op
import sqlalchemy as sa

revision = "0003_lead_context_length"
down_revision = "0002_contracts_usage_checkpoint"
branch_labels = None
depends_on = None


def upgrade():
    if "context_length" not in {column["name"] for column in sa.inspect(op.get_bind()).get_columns("leads")}:
        op.add_column("leads", sa.Column("context_length", sa.Integer()))


def downgrade():
    if "context_length" in {column["name"] for column in sa.inspect(op.get_bind()).get_columns("leads")}:
        op.drop_column("leads", "context_length")
