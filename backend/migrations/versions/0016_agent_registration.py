"""Short-lived registration and idempotent buffered telemetry.

Revision ID: 0016_agent_registration
Revises: 0015_node_registry
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID
revision="0016_agent_registration"
down_revision="0015_node_registry"
branch_labels=None
depends_on=None


def upgrade():
    connection=op.get_bind()
    if "node_enrollment_tokens" not in sa.inspect(connection).get_table_names():
        op.create_table("node_enrollment_tokens",
            sa.Column("id",UUID(as_uuid=True),primary_key=True),
            sa.Column("node_id",UUID(as_uuid=True),sa.ForeignKey("gpu_nodes.id"),nullable=False),
            sa.Column("token_hash",sa.String(64),nullable=False,unique=True),
            sa.Column("expires_at",sa.DateTime(timezone=True),nullable=False),
            sa.Column("consumed_at",sa.DateTime(timezone=True)),
            sa.Column("registration_id",UUID(as_uuid=True)),
            sa.Column("credential_id",UUID(as_uuid=True),sa.ForeignKey("node_agent_credentials.id")),
            sa.Column("created_at",sa.DateTime(timezone=True),nullable=False))
        op.create_index("ix_node_enrollment_tokens_node_id","node_enrollment_tokens",["node_id"])
    if "sample_id" not in {item["name"] for item in sa.inspect(connection).get_columns("node_agent_samples")}:
        op.add_column("node_agent_samples",sa.Column("sample_id",UUID(as_uuid=True)))
    indexes={item["name"] for item in sa.inspect(connection).get_indexes("node_agent_samples")}
    if "uq_node_agent_sample_id" not in indexes:
        op.create_index("uq_node_agent_sample_id","node_agent_samples",["node_id","sample_id"],unique=True)
    if "ix_node_agent_samples_observed" not in indexes:
        op.create_index("ix_node_agent_samples_observed","node_agent_samples",["node_id","observed_at"])


def downgrade():
    op.drop_index("ix_node_agent_samples_observed",table_name="node_agent_samples")
    op.drop_index("uq_node_agent_sample_id",table_name="node_agent_samples")
    op.drop_column("node_agent_samples","sample_id")
    op.drop_table("node_enrollment_tokens")
