"""Admin lifecycle, reviewed models and deployment transitions."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import JSONB
from app.core.models import ModelSpec, DeploymentTransition, OperationAttempt, NodeActionEvent

revision = "0011_admin_lifecycle"
down_revision = "0010_key_usage_metadata"
branch_labels = None
depends_on = None


def upgrade():
    connection = op.get_bind()
    ModelSpec.__table__.create(connection, checkfirst=True)
    fields = {
        "organizations": [
            sa.Column("status", sa.String(24), nullable=False, server_default="active"),
            sa.Column("suspension_reason", sa.String(500)),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        ],
        "providers": [
            sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("regions", JSONB(), nullable=False, server_default="[]"),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        ],
        "gpu_nodes": [
            sa.Column("hourly_cost_eur", sa.Numeric(12, 4)),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        ],
        "deployments": [
            sa.Column("model_spec_id", sa.UUID(), sa.ForeignKey("models.id")),
            sa.Column("max_model_len", sa.Integer(), nullable=False, server_default="8192"),
            sa.Column("tensor_parallel_size", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("gpu_device_count", sa.Integer(), nullable=False, server_default="1"),
            sa.Column("gpu_memory_utilization", sa.Numeric(4, 3), nullable=False, server_default="0.900"),
            sa.Column("model_revision", sa.String(120)),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        ],
        "deployment_jobs": [
            sa.Column("idempotency_key", sa.UUID()),
            sa.Column("retry_of_id", sa.UUID(), sa.ForeignKey("deployment_jobs.id")),
            sa.Column("attempt", sa.Integer(), nullable=False, server_default="1"),
        ],
        "node_action_jobs": [sa.Column("started_at", sa.DateTime(timezone=True)),
            sa.Column("retry_of_id", sa.UUID(), sa.ForeignKey("node_action_jobs.id")),
            sa.Column("attempt", sa.Integer(), nullable=False, server_default="1")],
        "infrastructure_metrics": [sa.Column("details", JSONB(), nullable=False, server_default="{}")],
    }
    for table, columns in fields.items():
        existing = {column["name"] for column in sa.inspect(connection).get_columns(table)}
        for column in columns:
            if column.name not in existing:
                op.add_column(table, column)
    for table in ("organizations", "deployments"):
        name = f"ix_{table}_status"
        if name not in {index["name"] for index in sa.inspect(connection).get_indexes(table)}:
            op.create_index(name, table, ["status"])
    if not any(item["column_names"] == ["idempotency_key"] for item in sa.inspect(connection).get_unique_constraints("deployment_jobs")):
        op.create_unique_constraint("uq_deployment_jobs_idempotency", "deployment_jobs", ["idempotency_key"])
    connection.execute(sa.text("UPDATE providers SET regions = jsonb_build_array(region) WHERE regions = '[]'::jsonb"))
    connection.execute(sa.text("UPDATE deployments SET status = 'pending' WHERE status IN ('planned', 'queued')"))
    connection.execute(sa.text("UPDATE deployments SET status = 'degraded' WHERE status = 'verification_required'"))
    connection.execute(sa.text("UPDATE node_action_jobs SET started_at = created_at WHERE status = 'running' AND started_at IS NULL"))
    DeploymentTransition.__table__.create(connection, checkfirst=True)
    OperationAttempt.__table__.create(connection, checkfirst=True)
    NodeActionEvent.__table__.create(connection, checkfirst=True)


def downgrade():
    NodeActionEvent.__table__.drop(op.get_bind(), checkfirst=True)
    OperationAttempt.__table__.drop(op.get_bind(), checkfirst=True)
    DeploymentTransition.__table__.drop(op.get_bind(), checkfirst=True)
    op.drop_index("ix_organizations_status", table_name="organizations")
    op.drop_index("ix_deployments_status", table_name="deployments")
    columns = {
        "organizations": ["status", "suspension_reason", "updated_at"],
        "providers": ["enabled", "regions", "updated_at"],
        "gpu_nodes": ["hourly_cost_eur", "updated_at"],
        "deployments": ["model_spec_id", "max_model_len", "tensor_parallel_size", "gpu_device_count",
                        "gpu_memory_utilization", "model_revision", "updated_at"],
        "deployment_jobs": ["idempotency_key", "retry_of_id", "attempt"],
        "node_action_jobs": ["started_at", "retry_of_id", "attempt"],
        "infrastructure_metrics": ["details"],
    }
    for table, names in columns.items():
        for name in names:
            op.drop_column(table, name)
    ModelSpec.__table__.drop(op.get_bind(), checkfirst=True)
