"""Boundary for verified provider integrations.

The initial workflow records a server acquired by an operator. No provider API
is called until its authentication and endpoints have been reviewed.
"""
from dataclasses import dataclass
from decimal import Decimal
from typing import Protocol


@dataclass(frozen=True)
class ProviderOffer:
    reference: str
    region: str
    gpu_model: str
    gpu_count: int
    vram_gb: int
    hourly_cost_eur: Decimal


@dataclass(frozen=True)
class ProvisionRequest:
    offer_reference: str
    customer_reference: str
    region: str


@dataclass(frozen=True)
class ProviderServer:
    external_id: str
    status: str


class ProviderAdapter(Protocol):
    def list_offers(self) -> list[ProviderOffer]: ...
    def get_offer(self, reference: str) -> ProviderOffer: ...
    def create_server(self, request: ProvisionRequest) -> ProviderServer: ...
    def get_server(self, external_id: str) -> ProviderServer: ...
    def delete_server(self, external_id: str) -> None: ...


class ManualProvisioningRequired(RuntimeError):
    """A human must complete and verify this provider action."""


class ManualProviderAdapter:
    def __init__(self, database=None, provider_id=None):
        self.database, self.provider_id = database, provider_id

    def list_offers(self) -> list[ProviderOffer]:
        if self.database is None or self.provider_id is None:
            raise ManualProvisioningRequired("Review and record offers from the provider directly")
        from sqlalchemy import select
        from app.core.models import GpuOffer
        return [ProviderOffer(reference=str(row.id), region=row.region, gpu_model=row.gpu_model,
            gpu_count=row.gpu_count, vram_gb=row.vram_gb, hourly_cost_eur=row.hourly_cost_eur)
            for row in self.database.scalars(select(GpuOffer).where(GpuOffer.provider_id == self.provider_id))]

    def get_offer(self, reference: str) -> ProviderOffer:
        for offer in self.list_offers():
            if offer.reference == reference:
                return offer
        raise LookupError("Recorded provider offer not found")

    def create_server(self, request: ProvisionRequest) -> ProviderServer:
        raise ManualProvisioningRequired("Acquire the GPU server through the provider and register its actual details")

    def get_server(self, external_id: str) -> ProviderServer:
        raise ManualProvisioningRequired(f"Verify server {external_id} with the provider")

    def delete_server(self, external_id: str) -> None:
        raise ManualProvisioningRequired(f"Confirm termination of server {external_id} with the provider")
