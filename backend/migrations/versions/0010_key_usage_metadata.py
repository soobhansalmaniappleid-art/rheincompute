"""Record replacement keys and observed gateway telemetry.

Revision ID: 0010_key_usage_metadata
Revises: 0009_deployment_events
"""
from alembic import op
import sqlalchemy as sa

revision = "0010_key_usage_metadata"
down_revision = "0009_deployment_events"
branch_labels = None
depends_on = None


def upgrade():
    connection = op.get_bind()
    additions = {
        "gpu_nodes": [sa.Column("usage_synced_at", sa.DateTime(timezone=True))],
        "api_keys": [
            sa.Column("replaces_key_id", sa.UUID(), sa.ForeignKey("api_keys.id")),
            sa.Column("rotation_pending", sa.Boolean(), nullable=False, server_default=sa.false()),
        ],
        "usage_records": [
            sa.Column("api_key_hash", sa.String(64)),
            sa.Column("latency_ms", sa.Numeric(14, 3)),
            sa.Column("succeeded", sa.Boolean()),
        ],
    }
    for table, candidates in additions.items():
        existing = {column["name"] for column in sa.inspect(connection).get_columns(table)}
        for column in candidates:
            if column.name not in existing:
                op.add_column(table, column)
    indexes = {index["name"] for index in sa.inspect(connection).get_indexes("usage_records")}
    if "ix_usage_records_api_key_hash" not in indexes:
        op.create_index("ix_usage_records_api_key_hash", "usage_records", ["api_key_hash"])


def downgrade():
    op.drop_index("ix_usage_records_api_key_hash", table_name="usage_records")
    for table, names in {
        "usage_records": ["succeeded", "latency_ms", "api_key_hash"],
        "api_keys": ["rotation_pending", "replaces_key_id"],
        "gpu_nodes": ["usage_synced_at"],
    }.items():
        for name in names:
            op.drop_column(table, name)
