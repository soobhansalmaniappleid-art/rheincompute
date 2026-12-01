"""Persist safe deployment lifecycle events.

Revision ID: 0009_deployment_events
Revises: 0008_lead_activity
"""
from alembic import op

from app.core.models import DeploymentEvent

revision = "0009_deployment_events"
down_revision = "0008_lead_activity"
branch_labels = None
depends_on = None


def upgrade():
    DeploymentEvent.__table__.create(op.get_bind(), checkfirst=True)


def downgrade():
    DeploymentEvent.__table__.drop(op.get_bind(), checkfirst=True)
