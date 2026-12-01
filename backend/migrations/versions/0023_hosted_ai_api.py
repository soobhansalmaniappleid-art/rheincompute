"""Hosted AI API: EU inference providers, priced models, agency projects, keys and token usage.

Revision ID: 0023_hosted_ai_api
Revises: 0022_offer_breakdown
"""
from alembic import op
import sqlalchemy as sa

from app.core.models import AiKey, AiModel, AiProject, AiProvider, AiUsage

revision = "0023_hosted_ai_api"
down_revision = "0022_offer_breakdown"
branch_labels = None
depends_on = None

TABLES = (AiProvider, AiModel, AiProject, AiKey, AiUsage)


def upgrade():
    # 0001 builds tables from the current models, so a fresh database may already have these.
    bind = op.get_bind()
    existing = set(sa.inspect(bind).get_table_names())
    for model in TABLES:
        if model.__tablename__ not in existing:
            model.__table__.create(bind)


def downgrade():
    bind = op.get_bind()
    for model in reversed(TABLES):
        model.__table__.drop(bind, checkfirst=True)
