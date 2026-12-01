"""Store actual registered CPU, RAM and storage on GPU nodes.

Revision ID: 0006_node_resources
Revises: 0005_gpu_offers
"""
from alembic import op
import sqlalchemy as sa

revision = "0006_node_resources"
down_revision = "0005_gpu_offers"
branch_labels = None
depends_on = None


def upgrade():
    columns = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("gpu_nodes")}
    for name in ("cpu_cores", "ram_gb", "storage_gb"):
        if name not in columns:
            op.add_column("gpu_nodes", sa.Column(name, sa.Integer()))


def downgrade():
    columns = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("gpu_nodes")}
    for name in ("cpu_cores", "ram_gb", "storage_gb"):
        if name in columns:
            op.drop_column("gpu_nodes", name)
