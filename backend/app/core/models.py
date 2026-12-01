import uuid
from datetime import date, datetime, timezone
from decimal import Decimal

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, LargeBinary, Numeric, String, Text, UniqueConstraint, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


def now():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str] = mapped_column(String(160))
    is_admin: Mapped[bool] = mapped_column(Boolean, default=False)
    system_role: Mapped[str] = mapped_column(String(20), default="customer")
    email_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Organization(Base):
    __tablename__ = "organizations"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(180))
    country: Mapped[str | None] = mapped_column(String(2))
    status: Mapped[str] = mapped_column(String(24), default="active", index=True)
    suspension_reason: Mapped[str | None] = mapped_column(String(500))
    # Self-service GPU purchasing stays off until an administrator has reviewed the organization.
    compute_enabled: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    # Set when a low-credit warning was emailed; cleared once the balance recovers.
    low_credit_notified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Agencies issue one gateway key per end customer, so the cap is set per organization.
    max_active_keys: Mapped[int] = mapped_column(Integer, default=5, server_default="5")
    # Recipient details printed on invoices (§14 UStG).
    billing_street: Mapped[str | None] = mapped_column(String(200))
    billing_postal_code: Mapped[str | None] = mapped_column(String(20))
    billing_city: Mapped[str | None] = mapped_column(String(120))
    vat_id: Mapped[str | None] = mapped_column(String(20))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Membership(Base):
    __tablename__ = "memberships"
    __table_args__ = (UniqueConstraint("user_id", "organization_id"),)
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id", ondelete="CASCADE"))
    role: Mapped[str] = mapped_column(String(20), default="owner")


class Session(Base):
    __tablename__ = "sessions"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class AuthAttempt(Base):
    __tablename__ = "auth_attempts"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email_hash: Mapped[str] = mapped_column(String(64), index=True)
    attempted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)


class OperationAttempt(Base):
    __tablename__ = "operation_attempts"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    actor_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    scope: Mapped[str] = mapped_column(String(40))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)


class ServicePackage(Base):
    __tablename__ = "service_packages"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(120))
    name_de: Mapped[str] = mapped_column(String(120))
    summary: Mapped[str] = mapped_column(String(1000))
    summary_de: Mapped[str] = mapped_column(String(1000))
    scope: Mapped[str] = mapped_column(Text)
    scope_de: Mapped[str] = mapped_column(Text)
    setup_fee_eur: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    monthly_fee_eur: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    status: Mapped[str] = mapped_column(String(24), default="draft", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)


class Lead(Base):
    __tablename__ = "leads"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("organizations.id", ondelete="SET NULL"))
    company_name: Mapped[str] = mapped_column(String(180))
    business_email: Mapped[str] = mapped_column(String(320), index=True)
    country: Mapped[str] = mapped_column(String(2))
    model_name: Mapped[str] = mapped_column(String(180))
    gpu_requirements: Mapped[str] = mapped_column(Text)
    concurrent_users: Mapped[int | None] = mapped_column(Integer)
    context_length: Mapped[int | None] = mapped_column(Integer)
    monthly_usage: Mapped[str] = mapped_column(String(180))
    residency: Mapped[str] = mapped_column(String(180))
    requirements: Mapped[str] = mapped_column(Text, default="")
    workload_type: Mapped[str] = mapped_column(String(24), default="inference")
    deployment_target: Mapped[str] = mapped_column(String(24), default="provider_cloud")
    requested_runtime: Mapped[str] = mapped_column(String(24), default="vllm")
    existing_infrastructure: Mapped[str] = mapped_column(Text, default="")
    service_package_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("service_packages.id", ondelete="SET NULL"))
    package_snapshot: Mapped[dict] = mapped_column(JSONB, default=dict)
    status: Mapped[str] = mapped_column(String(24), default="new")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class LeadActivity(Base):
    __tablename__ = "lead_activities"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    lead_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("leads.id", ondelete="CASCADE"), index=True)
    actor_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    kind: Mapped[str] = mapped_column(String(20))
    body: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)


class Provider(Base):
    __tablename__ = "providers"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(180), unique=True)
    region: Mapped[str] = mapped_column(String(120))
    notes: Mapped[str] = mapped_column(Text, default="")
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    regions: Mapped[list] = mapped_column(JSONB, default=list)
    # Automatic provisioning only runs when the named adapter was verified against the real API.
    adapter: Mapped[str] = mapped_column(String(40), default="manual", server_default="manual")
    adapter_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)


class ProviderCredential(Base):
    __tablename__ = "provider_credentials"
    __table_args__ = (UniqueConstraint("provider_id", "name"),)
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    provider_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("providers.id", ondelete="CASCADE"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    encrypted_value: Mapped[bytes] = mapped_column(LargeBinary)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class GpuOffer(Base):
    __tablename__ = "gpu_offers"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    provider_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("providers.id"), index=True)
    name: Mapped[str] = mapped_column(String(180))
    region: Mapped[str] = mapped_column(String(120))
    gpu_model: Mapped[str] = mapped_column(String(180))
    gpu_count: Mapped[int] = mapped_column(Integer)
    vram_gb: Mapped[int] = mapped_column(Integer)
    cpu_cores: Mapped[int] = mapped_column(Integer)
    ram_gb: Mapped[int] = mapped_column(Integer)
    storage_gb: Mapped[int] = mapped_column(Integer)
    hourly_cost_eur: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    source_reference: Mapped[str] = mapped_column(String(500))
    provider_sku: Mapped[str | None] = mapped_column(String(120))
    self_service: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    # Publishing the breakdown shows the provider cost and our fee on the public pricing page.
    show_breakdown: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    customer_hourly_eur: Mapped[Decimal | None] = mapped_column(Numeric(12, 4))
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class GpuNode(Base):
    __tablename__ = "gpu_nodes"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id"), index=True)
    provider_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("providers.id"))
    ownership_type: Mapped[str] = mapped_column(String(32), default="external_provider", index=True)
    provider_server_id: Mapped[str | None] = mapped_column(String(180))
    availability_zone: Mapped[str | None] = mapped_column(String(120))
    currency: Mapped[str] = mapped_column(String(3), default="EUR")
    lifecycle_status: Mapped[str] = mapped_column(String(24), default="pending", index=True)
    last_agent_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    hardware_inventory: Mapped[dict] = mapped_column(JSONB, default=dict)
    offer_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("gpu_offers.id"))
    name: Mapped[str] = mapped_column(String(180))
    region: Mapped[str] = mapped_column(String(120))
    gpu_model: Mapped[str] = mapped_column(String(180))
    gpu_count: Mapped[int] = mapped_column(Integer)
    vram_gb: Mapped[int | None] = mapped_column(Integer)
    cpu_cores: Mapped[int | None] = mapped_column(Integer)
    ram_gb: Mapped[int | None] = mapped_column(Integer)
    storage_gb: Mapped[int | None] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(24), default="provisioning")
    api_base_url: Mapped[str | None] = mapped_column(String(512))
    private_address: Mapped[str | None] = mapped_column(String(45))
    api_domain: Mapped[str | None] = mapped_column(String(253))
    ssh_user: Mapped[str | None] = mapped_column(String(64))
    key_rpm_limit: Mapped[int | None] = mapped_column(Integer)
    key_tpm_limit: Mapped[int | None] = mapped_column(Integer)
    key_max_budget_usd: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    last_seen_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_usage_sync_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    usage_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    provider_monthly_eur: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    hourly_cost_eur: Mapped[Decimal | None] = mapped_column(Numeric(12, 4))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class ModelSpec(Base):
    __tablename__ = "models"
    __table_args__ = (UniqueConstraint("repository_id", "revision", name="uq_models_repository_revision", postgresql_nulls_not_distinct=True),)
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(180))
    repository_id: Mapped[str] = mapped_column(String(220), index=True)
    revision: Mapped[str | None] = mapped_column(String(120))
    license_reference: Mapped[str] = mapped_column(String(500))
    max_context_length: Mapped[int] = mapped_column(Integer)
    enabled: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class NodeEvent(Base):
    __tablename__ = "node_events"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id"), index=True)
    node_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("gpu_nodes.id"), index=True)
    actor_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    kind: Mapped[str] = mapped_column(String(40))
    message: Mapped[str] = mapped_column(String(1000))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)


class NodeAgentCredential(Base):
    __tablename__ = "node_agent_credentials"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    node_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("gpu_nodes.id"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class NodeEnrollmentToken(Base):
    __tablename__ = "node_enrollment_tokens"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    node_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("gpu_nodes.id"), index=True)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    consumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    registration_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    credential_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("node_agent_credentials.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class NodeAgentSample(Base):
    __tablename__ = "node_agent_samples"
    __table_args__ = (Index("ix_node_agent_samples_node_time", "node_id", "recorded_at"),
        Index("uq_node_agent_sample_id", "node_id", "sample_id", unique=True),
        Index("ix_node_agent_samples_observed", "node_id", "observed_at"))
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id"), index=True)
    node_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("gpu_nodes.id"), index=True)
    sample_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    observed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)
    metrics: Mapped[dict] = mapped_column(JSONB)


class Deployment(Base):
    __tablename__ = "deployments"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id"), index=True)
    node_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("gpu_nodes.id"), index=True)
    model_id: Mapped[str] = mapped_column(String(220))
    served_name: Mapped[str] = mapped_column(String(120))
    status: Mapped[str] = mapped_column(String(24), default="pending", index=True)
    model_spec_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("models.id"))
    max_model_len: Mapped[int] = mapped_column(Integer, default=8192)
    tensor_parallel_size: Mapped[int] = mapped_column(Integer, default=1)
    gpu_memory_utilization: Mapped[Decimal] = mapped_column(Numeric(4, 3), default=Decimal("0.900"))
    gpu_device_count: Mapped[int] = mapped_column(Integer, default=1)
    model_revision: Mapped[str | None] = mapped_column(String(120))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class DeploymentJob(Base):
    __tablename__ = "deployment_jobs"
    __table_args__ = (UniqueConstraint("idempotency_key", name="uq_deployment_jobs_idempotency"),)
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    deployment_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("deployments.id"), index=True)
    requested_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    idempotency_key: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True))
    retry_of_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("deployment_jobs.id"))
    attempt: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String(24), default="queued")
    phase: Mapped[str] = mapped_column(String(80), default="waiting")
    error: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class DeploymentEvent(Base):
    __tablename__ = "deployment_events"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("deployment_jobs.id", ondelete="CASCADE"), index=True)
    phase: Mapped[str] = mapped_column(String(80))
    message: Mapped[str] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)


class NodeActionJob(Base):
    __tablename__ = "node_action_jobs"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    node_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("gpu_nodes.id"), index=True)
    requested_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    action: Mapped[str] = mapped_column(String(32))
    retry_of_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("node_action_jobs.id"))
    attempt: Mapped[int] = mapped_column(Integer, default=1)
    status: Mapped[str] = mapped_column(String(24), default="queued")
    error: Mapped[str | None] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class NodeActionEvent(Base):
    __tablename__ = "node_action_events"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("node_action_jobs.id"), index=True)
    phase: Mapped[str] = mapped_column(String(80))
    message: Mapped[str] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)


class DeploymentTransition(Base):
    __tablename__ = "deployment_transitions"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id"), index=True)
    deployment_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("deployments.id"), index=True)
    job_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("deployment_jobs.id"))
    action_job_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("node_action_jobs.id"))
    previous_state: Mapped[str | None] = mapped_column(String(24))
    state: Mapped[str] = mapped_column(String(24))
    detail: Mapped[str] = mapped_column(String(500))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)


class GatewayKey(Base):
    __tablename__ = "api_keys"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id"), index=True)
    deployment_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("deployments.id"))
    key_hash: Mapped[str] = mapped_column(String(64), unique=True)
    label: Mapped[str] = mapped_column(String(120))
    rpm_limit: Mapped[int] = mapped_column(Integer)
    tpm_limit: Mapped[int] = mapped_column(Integer)
    max_budget_usd: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    replaces_key_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("api_keys.id"))
    rotation_pending: Mapped[bool] = mapped_column(Boolean, default=False)


class UsageRecord(Base):
    __tablename__ = "usage_records"
    __table_args__ = (UniqueConstraint("node_id", "request_id"),)
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    node_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("gpu_nodes.id"), index=True)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id"), index=True)
    request_id: Mapped[str] = mapped_column(String(180))
    model: Mapped[str | None] = mapped_column(String(180))
    prompt_tokens: Mapped[int] = mapped_column(Integer, default=0)
    completion_tokens: Mapped[int] = mapped_column(Integer, default=0)
    estimated_spend_usd: Mapped[Decimal] = mapped_column(Numeric(14, 6), default=0)
    api_key_hash: Mapped[str | None] = mapped_column(String(64), index=True)
    latency_ms: Mapped[Decimal | None] = mapped_column(Numeric(14, 3))
    succeeded: Mapped[bool | None] = mapped_column(Boolean)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class InfrastructureMetric(Base):
    __tablename__ = "infrastructure_metrics"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    node_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("gpu_nodes.id"), index=True)
    gpu_utilization_pct: Mapped[Decimal | None] = mapped_column(Numeric(6, 2))
    vram_used_mib: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    vllm_up: Mapped[bool | None] = mapped_column(Boolean)
    dcgm_up: Mapped[bool | None] = mapped_column(Boolean)
    details: Mapped[dict] = mapped_column(JSONB, default=dict)
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)


class Invoice(Base):
    __tablename__ = "invoices"
    __table_args__ = (UniqueConstraint("organization_id", "period"),)
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id"), index=True)
    contract_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("contracts.id"))
    period: Mapped[str] = mapped_column(String(7))
    provider_cost_eur: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    provider_lines: Mapped[list] = mapped_column(JSONB, default=list)
    managed_service_eur: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    storage_network_eur: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0)
    storage_eur: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0)
    network_eur: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0)
    setup_eur: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0)
    additional_eur: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=0)
    additional_description: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(24), default="draft")
    # Assigned once at issue; the recipient and tax rate are frozen with it.
    invoice_number: Mapped[str | None] = mapped_column(String(24), unique=True)
    issued_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    vat_rate: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    recipient: Mapped[dict | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Contract(Base):
    __tablename__ = "contracts"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id"), index=True)
    managed_monthly_eur: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    starts_on: Mapped[date] = mapped_column(Date)
    ends_on: Mapped[date | None] = mapped_column(Date)
    support_scope: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(24), default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class ProviderCharge(Base):
    __tablename__ = "provider_charges"
    __table_args__ = (UniqueConstraint("provider_id", "external_reference"),)
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id"), index=True)
    node_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("gpu_nodes.id"))
    provider_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("providers.id"))
    period: Mapped[str] = mapped_column(String(7), index=True)
    category: Mapped[str] = mapped_column(String(16), default="other")
    external_reference: Mapped[str] = mapped_column(String(180))
    description: Mapped[str] = mapped_column(String(300))
    amount_eur: Mapped[Decimal] = mapped_column(Numeric(12, 2))
    source: Mapped[str] = mapped_column(String(24), default="provider_invoice")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class Incident(Base):
    __tablename__ = "incidents"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id"), index=True)
    node_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("gpu_nodes.id"))
    title: Mapped[str] = mapped_column(String(180))
    details: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(24), default="open")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class SupportTicket(Base):
    __tablename__ = "support_tickets"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id"), index=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    subject: Mapped[str] = mapped_column(String(180))
    message: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(24), default="open")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    actor_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), index=True)
    action: Mapped[str] = mapped_column(String(120))
    subject_type: Mapped[str] = mapped_column(String(80))
    subject_id: Mapped[str] = mapped_column(String(80))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class CreditEntry(Base):
    """Append-only prepaid ledger; the balance is the sum of an organization's entries."""
    __tablename__ = "credit_entries"
    __table_args__ = (UniqueConstraint("kind", "reference", name="uq_credit_entries_kind_reference"),)
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id"), index=True)
    amount_eur: Mapped[Decimal] = mapped_column(Numeric(14, 4))
    kind: Mapped[str] = mapped_column(String(24))
    reference: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(String(300), default="")
    created_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)


class ComputeInstance(Base):
    """A self-service GPU server ordered by a customer and billed per second from prepaid credit."""
    __tablename__ = "compute_instances"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id"), index=True)
    offer_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("gpu_offers.id"))
    provider_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("providers.id"))
    name: Mapped[str] = mapped_column(String(80))
    runtime: Mapped[str] = mapped_column(String(24))
    model_id: Mapped[str | None] = mapped_column(String(220))
    status: Mapped[str] = mapped_column(String(24), default="requested", index=True)
    status_detail: Mapped[str] = mapped_column(String(500), default="")
    hourly_price_eur: Mapped[Decimal] = mapped_column(Numeric(12, 4))
    provider_server_id: Mapped[str | None] = mapped_column(String(200))
    public_address: Mapped[str | None] = mapped_column(String(80))
    # Public keys copied at order time; later key deletion must not change a running server's access.
    authorized_keys: Mapped[str] = mapped_column(Text, default="", server_default="")
    ssh_user: Mapped[str | None] = mapped_column(String(32))
    # Set by an operator once the server reports through a node agent; powers the stats tab.
    node_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("gpu_nodes.id"))
    requested_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    billed_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    stopped_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)


class VerificationCode(Base):
    """One-time numeric code for email verification or password reset; only its hash is stored."""
    __tablename__ = "verification_codes"
    __table_args__ = (Index("ix_verification_codes_user_purpose", "user_id", "purpose"),)
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    purpose: Mapped[str] = mapped_column(String(24))
    code_hash: Mapped[str] = mapped_column(String(64))
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    consumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class EmailOutbox(Base):
    """Queued transactional email; the worker sends it and clears the body afterwards."""
    __tablename__ = "email_outbox"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    recipient: Mapped[str] = mapped_column(String(320))
    subject: Mapped[str] = mapped_column(String(200))
    body: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(16), default="queued", index=True)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    last_error: Mapped[str | None] = mapped_column(String(300))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class SshKey(Base):
    """Customer public key offered for installation on their GPU instances."""
    __tablename__ = "ssh_keys"
    __table_args__ = (UniqueConstraint("organization_id", "fingerprint", name="uq_ssh_keys_organization_fingerprint"),)
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id"), index=True)
    name: Mapped[str] = mapped_column(String(80))
    public_key: Mapped[str] = mapped_column(Text)
    fingerprint: Mapped[str] = mapped_column(String(64))
    created_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)


class InvoiceCounter(Base):
    """Gap-free yearly invoice sequence, incremented under a row lock."""
    __tablename__ = "invoice_counters"
    year: Mapped[int] = mapped_column(Integer, primary_key=True)
    last: Mapped[int] = mapped_column(Integer, default=0)


class ComputeEvent(Base):
    """Customer-visible history of an instance: orders, provisioning, billing stops, snapshots."""
    __tablename__ = "compute_events"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    instance_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("compute_instances.id", ondelete="CASCADE"), index=True)
    kind: Mapped[str] = mapped_column(String(40))
    message: Mapped[str] = mapped_column(String(300))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)


class ComputeSnapshot(Base):
    """A snapshot the customer asked for; an operator creates it at the provider and confirms it here."""
    __tablename__ = "compute_snapshots"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    instance_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("compute_instances.id", ondelete="CASCADE"), index=True)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id"), index=True)
    name: Mapped[str] = mapped_column(String(80))
    status: Mapped[str] = mapped_column(String(16), default="requested", index=True)
    provider_reference: Mapped[str | None] = mapped_column(String(200))
    note: Mapped[str] = mapped_column(String(300), default="")
    requested_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


# --- Hosted AI API: an OpenAI-compatible gateway in front of EU inference providers ---------------


class AiProvider(Base):
    """An upstream inference API (for example IONOS, OVHcloud, Scaleway). Its API key is stored encrypted."""
    __tablename__ = "ai_providers"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    base_url: Mapped[str] = mapped_column(String(300))
    # Where the provider processes requests; shown to customers in the data-processing overview.
    country: Mapped[str] = mapped_column(String(2))
    region: Mapped[str] = mapped_column(String(120))
    dpa_url: Mapped[str | None] = mapped_column(String(500))
    privacy_url: Mapped[str | None] = mapped_column(String(500))
    encrypted_api_key: Mapped[bytes | None] = mapped_column(LargeBinary)
    enabled: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    # Set by the admin connection test against the real API.
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)


class AiModel(Base):
    """A model customers can call under a stable alias, with the provider cost and our price per million tokens."""
    __tablename__ = "ai_models"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    provider_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("ai_providers.id"), index=True)
    alias: Mapped[str] = mapped_column(String(120), unique=True)
    upstream_model: Mapped[str] = mapped_column(String(200))
    kind: Mapped[str] = mapped_column(String(16), default="chat")
    cost_input_eur_per_m: Mapped[Decimal] = mapped_column(Numeric(12, 4))
    cost_output_eur_per_m: Mapped[Decimal] = mapped_column(Numeric(12, 4))
    price_input_eur_per_m: Mapped[Decimal] = mapped_column(Numeric(12, 4))
    price_output_eur_per_m: Mapped[Decimal] = mapped_column(Numeric(12, 4))
    # The provider page the cost was copied from, and when; prices are never invented.
    price_source_url: Mapped[str] = mapped_column(String(500))
    price_checked_on: Mapped[date] = mapped_column(Date)
    # Streaming is only offered once the provider was seen returning token usage in streams.
    stream_usage_verified: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    enabled: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, onupdate=now)


class AiProject(Base):
    """One end customer of an agency: its own keys, budget, usage and data-processing overview."""
    __tablename__ = "ai_projects"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    monthly_budget_eur: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    rpm_limit: Mapped[int] = mapped_column(Integer, default=60, server_default="60")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    archived_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AiKey(Base):
    __tablename__ = "ai_keys"
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("ai_projects.id"), index=True)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id"), index=True)
    label: Mapped[str] = mapped_column(String(120))
    prefix: Mapped[str] = mapped_column(String(16))
    key_hash: Mapped[str] = mapped_column(String(64), unique=True)
    created_by: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now)
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AiUsage(Base):
    """Token counts per request. Prompts and outputs are never stored."""
    __tablename__ = "ai_usage"
    __table_args__ = (Index("ix_ai_usage_project_created", "project_id", "created_at"),
                      Index("ix_ai_usage_key_created", "key_id", "created_at"))
    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("organizations.id"), index=True)
    project_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("ai_projects.id"))
    key_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("ai_keys.id"))
    model_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("ai_models.id"))
    provider_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("ai_providers.id"))
    endpoint: Mapped[str] = mapped_column(String(24))
    status_code: Mapped[int] = mapped_column(Integer)
    input_tokens: Mapped[int] = mapped_column(Integer, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0)
    usage_missing: Mapped[bool] = mapped_column(Boolean, default=False)
    cost_eur: Mapped[Decimal] = mapped_column(Numeric(14, 8), default=0)
    price_eur: Mapped[Decimal] = mapped_column(Numeric(14, 8), default=0)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0)
    settled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=now, index=True)
