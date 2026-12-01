"""Customer-owned nodes, administrative lifecycle and scoped event history.

Revision ID: 0015_node_registry
Revises: 0014_node_agents
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID,JSONB

revision="0015_node_registry"
down_revision="0014_node_agents"
branch_labels=None
depends_on=None


def upgrade():
    connection=op.get_bind()
    columns={column["name"] for column in sa.inspect(connection).get_columns("gpu_nodes")}
    op.alter_column("gpu_nodes","provider_id",existing_type=UUID(as_uuid=True),nullable=True)
    for name,length,default in (("ownership_type",32,"external_provider"),("currency",3,"EUR"),("lifecycle_status",24,"pending")):
        if name not in columns:
            op.add_column("gpu_nodes",sa.Column(name,sa.String(length),nullable=False,server_default=default))
    for name,length in (("provider_server_id",180),("availability_zone",120)):
        if name not in columns:op.add_column("gpu_nodes",sa.Column(name,sa.String(length)))
    if "last_agent_seen_at" not in columns:
        op.add_column("gpu_nodes",sa.Column("last_agent_seen_at",sa.DateTime(timezone=True)))
    if "hardware_inventory" not in columns:
        op.add_column("gpu_nodes",sa.Column("hardware_inventory",JSONB(),nullable=False,server_default="{}"))
    indexes={item["name"] for item in sa.inspect(connection).get_indexes("gpu_nodes")}
    for field in ("ownership_type","lifecycle_status"):
        if "ix_gpu_nodes_"+field not in indexes:op.create_index("ix_gpu_nodes_"+field,"gpu_nodes",[field])
    if "node_events" not in sa.inspect(connection).get_table_names():
        op.create_table("node_events",
            sa.Column("id",UUID(as_uuid=True),primary_key=True),
            sa.Column("organization_id",UUID(as_uuid=True),sa.ForeignKey("organizations.id"),nullable=False),
            sa.Column("node_id",UUID(as_uuid=True),sa.ForeignKey("gpu_nodes.id"),nullable=False),
            sa.Column("actor_id",UUID(as_uuid=True),sa.ForeignKey("users.id")),
            sa.Column("kind",sa.String(40),nullable=False),sa.Column("message",sa.String(1000),nullable=False),
            sa.Column("created_at",sa.DateTime(timezone=True),nullable=False))
        for field in ("organization_id","node_id","created_at"):
            op.create_index("ix_node_events_"+field,"node_events",[field])
    if "ix_node_agent_samples_node_time" not in {item["name"] for item in sa.inspect(connection).get_indexes("node_agent_samples")}:
        op.create_index("ix_node_agent_samples_node_time","node_agent_samples",["node_id","recorded_at"])


def downgrade():
    if op.get_bind().scalar(sa.text("SELECT count(*) FROM gpu_nodes WHERE provider_id IS NULL")):
        raise RuntimeError("Cannot downgrade while customer-owned nodes have no provider; preserve data and review the rollback")
    op.drop_index("ix_node_agent_samples_node_time",table_name="node_agent_samples")
    op.drop_table("node_events")
    for field in ("ownership_type","lifecycle_status"):op.drop_index("ix_gpu_nodes_"+field,table_name="gpu_nodes")
    for field in ("hardware_inventory","last_agent_seen_at","lifecycle_status","currency","availability_zone","provider_server_id","ownership_type"):
        op.drop_column("gpu_nodes",field)
    op.alter_column("gpu_nodes","provider_id",existing_type=UUID(as_uuid=True),nullable=False)
