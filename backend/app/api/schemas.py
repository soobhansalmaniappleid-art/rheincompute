from decimal import Decimal
from datetime import date
from ipaddress import IPv4Address, ip_address, ip_network
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator


class LeadInput(BaseModel):
    company_name: str = Field(min_length=2, max_length=180)
    business_email: EmailStr
    country: str = Field(pattern=r"^[A-Z]{2}$")
    model_name: str = Field(min_length=2, max_length=180)
    gpu_requirements: str = Field(min_length=2, max_length=2000)
    concurrent_users: int | None = Field(default=None, ge=1, le=1000000)
    context_length: int | None = Field(default=None, ge=128, le=10000000)
    monthly_usage: str = Field(min_length=2, max_length=180)
    residency: str = Field(min_length=2, max_length=180)
    requirements: str = Field(default="", max_length=5000)
    workload_type: Literal["inference", "fine_tuning", "training", "image_generation", "batch"] = "inference"
    deployment_target: Literal["provider_cloud", "customer_cloud", "on_premise", "hybrid"] = "provider_cloud"
    requested_runtime: Literal["vllm", "ollama", "openwebui", "comfyui", "custom"] = "vllm"
    existing_infrastructure: str = Field(default="", max_length=5000)
    service_package_id: UUID | None = None

    @model_validator(mode="after")
    def describe_existing_infrastructure(self):
        if self.deployment_target != "provider_cloud" and len(self.existing_infrastructure.strip()) < 10:
            raise ValueError("Describe the existing infrastructure and private access requirements")
        return self


class ServicePackageInput(BaseModel):
    name: str = Field(min_length=3, max_length=120)
    name_de: str = Field(min_length=3, max_length=120)
    summary: str = Field(min_length=10, max_length=1000)
    summary_de: str = Field(min_length=10, max_length=1000)
    scope: str = Field(min_length=20, max_length=5000)
    scope_de: str = Field(min_length=20, max_length=5000)
    setup_fee_eur: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    monthly_fee_eur: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)


class ServicePackageUpdateInput(ServicePackageInput):
    status: Literal["draft", "published", "archived"]
    confirm: Literal[True]


class LeadActivityInput(BaseModel):
    kind: Literal["note", "email", "phone", "meeting"]
    body: str = Field(min_length=3, max_length=5000)


class ProviderInput(BaseModel):
    name: str = Field(min_length=2, max_length=180)
    region: str = Field(min_length=2, max_length=120)
    notes: str = Field(default="", max_length=2000)
    regions: list[str] = Field(default_factory=list, max_length=100)

    @field_validator("regions")
    @classmethod
    def valid_regions(cls, values):
        cleaned = list(dict.fromkeys(value.strip() for value in values))
        if any(not 2 <= len(value) <= 120 for value in cleaned):
            raise ValueError("Each region must contain 2 to 120 characters")
        return cleaned


class ProviderUpdateInput(ProviderInput):
    enabled: bool
    confirm: Literal[True]


class SuspensionInput(BaseModel):
    confirm: Literal[True]
    reason: str = Field(min_length=3, max_length=500)


class ProviderCredentialInput(BaseModel):
    name: str = Field(min_length=2, max_length=120, pattern=r"^[a-zA-Z0-9_-]+$")
    secret: str = Field(min_length=12, max_length=10000)


class GpuOfferInput(BaseModel):
    name: str = Field(min_length=2, max_length=180)
    region: str = Field(min_length=2, max_length=120)
    gpu_model: str = Field(min_length=2, max_length=180)
    gpu_count: int = Field(ge=1, le=64)
    vram_gb: int = Field(ge=1)
    cpu_cores: int = Field(ge=1)
    ram_gb: int = Field(ge=1)
    storage_gb: int = Field(ge=1)
    hourly_cost_eur: Decimal = Field(ge=0, decimal_places=2)
    source_reference: str = Field(min_length=3, max_length=500)


class CustomerInput(BaseModel):
    name: str = Field(min_length=2, max_length=180)
    country: str = Field(pattern=r"^[A-Z]{2}$")
    owner_email: EmailStr


class CustomerUpdateInput(BaseModel):
    name: str = Field(min_length=2, max_length=180)
    country: str = Field(pattern=r"^[A-Z]{2}$")


class MemberInput(BaseModel):
    email: EmailStr
    role: Literal["owner", "member"] = "member"


class SystemRoleInput(BaseModel):
    system_role: Literal["super_admin", "admin", "operator", "customer"]


class StaffAssignInput(BaseModel):
    email: EmailStr
    system_role: Literal["admin", "operator"]


class NodeInput(BaseModel):
    organization_id: UUID
    provider_id: UUID | None = None
    ownership_type: Literal["rheincompute_managed", "customer_owned", "customer_provided", "external_provider"] = "external_provider"
    provider_server_id: str | None = Field(default=None, max_length=180)
    availability_zone: str | None = Field(default=None, max_length=120)
    currency: Literal["EUR"] = "EUR"
    offer_id: UUID | None = None
    name: str = Field(min_length=2, max_length=180)
    region: str = Field(min_length=2, max_length=120)
    gpu_model: str = Field(min_length=2, max_length=180)
    gpu_count: int = Field(ge=1, le=64)
    vram_gb: int | None = Field(default=None, ge=1)
    cpu_cores: int | None = Field(default=None, ge=1)
    ram_gb: int | None = Field(default=None, ge=1)
    storage_gb: int | None = Field(default=None, ge=1)
    provider_monthly_eur: Decimal | None = Field(default=None, ge=0)
    hourly_cost_eur: Decimal | None = Field(default=None, ge=0, decimal_places=4)
    private_address: IPv4Address | None = None
    api_domain: str | None = Field(default=None, min_length=4, max_length=253, pattern=r"^[a-zA-Z0-9.-]+$")
    ssh_user: str | None = Field(default=None, pattern=r"^[a-z_][a-z0-9_-]{0,63}$")
    key_rpm_limit: int | None = Field(default=None, ge=1)
    key_tpm_limit: int | None = Field(default=None, ge=1)
    key_max_budget_usd: Decimal | None = Field(default=None, gt=0)

    @field_validator("provider_id", "provider_server_id", "availability_zone", "offer_id", "private_address", "api_domain", "ssh_user", mode="before")
    @classmethod
    def blank_as_none(cls, value):
        return None if value == "" else value

    @field_validator("private_address")
    @classmethod
    def require_rfc1918(cls, value):
        if value is not None and not any(value in ip_network(cidr) for cidr in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")):
            raise ValueError("Management address must be a private IPv4 address")
        return value


class NodeLifecycleInput(BaseModel):
    state: Literal["pending", "registering", "online", "offline", "degraded", "maintenance", "provisioning", "failed", "retired"]
    reason: str = Field(min_length=10, max_length=1000)
    confirm: Literal[True]


class NodeUpdateInput(NodeInput):
    confirm: Literal[True]


class ModelSpecInput(BaseModel):
    name: str = Field(min_length=2, max_length=180)
    repository_id: str = Field(max_length=220, pattern=r"^[a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+$")
    revision: str | None = Field(default=None, pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._/-]{0,119}$")
    license_reference: str = Field(min_length=5, max_length=500)
    max_context_length: int = Field(ge=128, le=10000000)

    @field_validator("revision", mode="before")
    @classmethod
    def empty_revision(cls, value):
        return None if value == "" else value


class DeploymentInput(BaseModel):
    organization_id: UUID
    node_id: UUID
    model_id: str = Field(min_length=3, max_length=220, pattern=r"^[a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+$")
    served_name: str = Field(min_length=2, max_length=120, pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._-]+$")
    model_spec_id: UUID | None = None
    max_model_len: int = Field(default=8192, ge=128, le=10000000)
    tensor_parallel_size: int = Field(default=1, ge=1, le=64)
    gpu_device_count: int = Field(default=1, ge=1, le=64)
    gpu_memory_utilization: Decimal = Field(default=Decimal("0.900"), ge=Decimal("0.1"), le=Decimal("0.95"), decimal_places=3)
    model_revision: str | None = Field(default=None, pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._/-]{0,119}$")

    @field_validator("model_spec_id", "model_revision", mode="before")
    @classmethod
    def empty_parameter(cls, value):
        return None if value == "" else value


class StartDeploymentInput(BaseModel):
    confirm: bool
    request_id: UUID | None = None


class KeyRotationInput(BaseModel):
    confirm: Literal[True]


class NodeActionInput(BaseModel):
    action: Literal["stop_inference", "restart_inference"]
    confirm: bool


class KeyInput(BaseModel):
    deployment_id: UUID
    label: str = Field(min_length=2, max_length=120)


class InvoiceChargesInput(BaseModel):
    storage_eur: Decimal = Field(default=Decimal("0.00"), ge=0, max_digits=12, decimal_places=2)
    network_eur: Decimal = Field(default=Decimal("0.00"), ge=0, max_digits=12, decimal_places=2)
    setup_eur: Decimal = Field(default=Decimal("0.00"), ge=0, max_digits=12, decimal_places=2)
    additional_eur: Decimal = Field(default=Decimal("0.00"), ge=0, max_digits=12, decimal_places=2)
    additional_description: str = Field(default="", max_length=500)

    @model_validator(mode="after")
    def describe_additional_charge(self):
        if self.additional_eur > 0 and len(self.additional_description.strip()) < 3:
            raise ValueError("Describe the additional customer charge")
        return self


class InvoiceInput(InvoiceChargesInput):
    organization_id: UUID
    period: str = Field(pattern=r"^[1-9]\d{3}-(0[1-9]|1[0-2])$")


class InvoiceDraftInput(InvoiceChargesInput):
    confirm: Literal[True]


class ContractInput(BaseModel):
    organization_id: UUID
    managed_monthly_eur: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    starts_on: date
    ends_on: date | None = None
    support_scope: str = Field(min_length=10, max_length=5000)


class ProviderChargeInput(BaseModel):
    node_id: UUID
    period: str = Field(pattern=r"^[1-9]\d{3}-(0[1-9]|1[0-2])$")
    category: Literal["gpu", "storage", "network", "other"] = "gpu"
    external_reference: str = Field(min_length=3, max_length=180)
    description: str = Field(min_length=3, max_length=300)
    amount_eur: Decimal = Field(ge=0, max_digits=12, decimal_places=2)


class IncidentInput(BaseModel):
    organization_id: UUID
    node_id: UUID | None = None
    title: str = Field(min_length=3, max_length=180)
    details: str = Field(default="", max_length=5000)


class IncidentStatusInput(BaseModel):
    status: Literal["open", "resolved"]
    confirm: Literal[True]


class SupportInput(BaseModel):
    organization_id: UUID
    subject: str = Field(min_length=3, max_length=180)
    message: str = Field(min_length=10, max_length=5000)


class LeadStatusInput(BaseModel):
    status: Literal["new", "reviewing", "proposal", "closed"]


class InvoiceStatusInput(BaseModel):
    status: Literal["draft", "issued", "void"]
    confirm: Literal[True]
