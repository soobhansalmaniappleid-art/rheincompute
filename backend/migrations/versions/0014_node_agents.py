"""Read-only node agents and tenant-scoped hardware samples.

Revision ID: 0014_node_agents
Revises: 0013_service_catalog
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB

revision="0014_node_agents"
down_revision="0013_service_catalog"
branch_labels=None
depends_on=None


def upgrade():
    tables=sa.inspect(op.get_bind()).get_table_names()
    if "node_agent_credentials" not in tables:
        op.create_table("node_agent_credentials",
            sa.Column("id",UUID(as_uuid=True),primary_key=True),
            sa.Column("node_id",UUID(as_uuid=True),sa.ForeignKey("gpu_nodes.id"),nullable=False),
            sa.Column("token_hash",sa.String(64),nullable=False,unique=True),
            sa.Column("expires_at",sa.DateTime(timezone=True),nullable=False),
            sa.Column("revoked_at",sa.DateTime(timezone=True),nullable=True),
            sa.Column("last_used_at",sa.DateTime(timezone=True),nullable=True),
            sa.Column("created_at",sa.DateTime(timezone=True),nullable=False))
        op.create_index("ix_node_agent_credentials_node_id","node_agent_credentials",["node_id"])
    if "node_agent_samples" not in tables:
        op.create_table("node_agent_samples",
            sa.Column("id",UUID(as_uuid=True),primary_key=True),
            sa.Column("organization_id",UUID(as_uuid=True),sa.ForeignKey("organizations.id"),nullable=False),
            sa.Column("node_id",UUID(as_uuid=True),sa.ForeignKey("gpu_nodes.id"),nullable=False),
            sa.Column("observed_at",sa.DateTime(timezone=True),nullable=False),
            sa.Column("recorded_at",sa.DateTime(timezone=True),nullable=False),
            sa.Column("metrics",JSONB(),nullable=False))
        for field in ("node_id","organization_id","recorded_at"):
            op.create_index("ix_node_agent_samples_"+field,"node_agent_samples",[field])


def downgrade():
    op.drop_table("node_agent_samples")
    op.drop_table("node_agent_credentials")
