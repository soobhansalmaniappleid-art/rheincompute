"""Record internal lead notes and contact events.

Revision ID: 0008_lead_activity
Revises: 0007_invoice_lines
"""
from alembic import op

from app.core.models import LeadActivity

revision = "0008_lead_activity"
down_revision = "0007_invoice_lines"
branch_labels = None
depends_on = None


def upgrade():
    LeadActivity.__table__.create(op.get_bind(), checkfirst=True)


def downgrade():
    LeadActivity.__table__.drop(op.get_bind(), checkfirst=True)
