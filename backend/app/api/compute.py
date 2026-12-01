import json
from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.audit.service import record
from app.auth.security import get_operation_admin, get_staff, get_user, organization_ids, require_organization
from app.billing import stripe
from app.compute import credits, instances, ssh_keys
from app.core.config import settings
from app.core.database import get_db
from app.core.models import ComputeInstance, ComputeSnapshot, CreditEntry, GpuOffer, Organization, SshKey, User
from app.core.rate_limits import limit_operation

router = APIRouter(tags=["compute"])


class InstanceInput(BaseModel):
    organization_id: UUID
    offer_id: UUID
    name: str = Field(pattern=r"^[a-z0-9][a-z0-9-]{1,38}[a-z0-9]$")
    runtime: str = Field(pattern=r"^(vllm|ollama|open_webui|none|managed)$")
    model_id: str | None = Field(default=None, max_length=220, pattern=r"^[A-Za-z0-9._:/-]+$")
    ssh_key_ids: list[UUID] = Field(min_length=1, max_length=10)


class SshKeyInput(BaseModel):
    organization_id: UUID
    name: str = Field(pattern=r"^[A-Za-z0-9._-]{1,80}$")
    public_key: str = Field(min_length=20, max_length=16000)


class CheckoutInput(BaseModel):
    organization_id: UUID
    amount_eur: int


class ConfirmInput(BaseModel):
    confirm: bool


class SnapshotInput(BaseModel):
    name: str = Field(pattern=r"^[A-Za-z0-9._-]{1,80}$")
    confirm: bool


class SnapshotResultInput(BaseModel):
    provider_reference: str | None = Field(default=None, min_length=2, max_length=200)
    reason: str | None = Field(default=None, min_length=3, max_length=300)


class NodeLinkInput(BaseModel):
    node_id: UUID | None


class FulfillInput(BaseModel):
    provider_server_id: str = Field(min_length=2, max_length=200)
    public_address: str = Field(min_length=3, max_length=80, pattern=r"^[A-Za-z0-9.:-]+$")
    ssh_user: str = Field(default="root", pattern=r"^[a-z_][a-z0-9_-]{0,31}$")


class FailInput(BaseModel):
    reason: str = Field(min_length=3, max_length=500)


class CreditEntryInput(BaseModel):
    kind: str = Field(pattern=r"^(topup|adjustment)$")
    amount_eur: Decimal = Field(ge=Decimal("-10000"), le=Decimal("10000"), decimal_places=2)
    description: str = Field(min_length=3, max_length=300)
    reference: str | None = Field(default=None, min_length=3, max_length=120)


class ComputeAccessInput(BaseModel):
    enabled: bool


class OfferPublicationInput(BaseModel):
    self_service: bool
    customer_hourly_eur: Decimal | None = Field(default=None, gt=0, le=Decimal("1000"), decimal_places=4)
    provider_sku: str | None = Field(default=None, max_length=120)
    show_breakdown: bool = False


def owned_instance(db, user, instance_id):
    item = db.get(ComputeInstance, instance_id)
    if item is None:
        raise HTTPException(404, "Instance not found")
    require_organization(db, user, item.organization_id)
    return item


def confirmed_mutation(db, user, data: ConfirmInput):
    if not data.confirm:
        raise HTTPException(422, "Confirmation is required")
    limit_operation(db, user, "compute.mutation")


@router.get("/customer/compute/offers")
def offers(db: Session = Depends(get_db), _: User = Depends(get_user)):
    return instances.published_offers(db)


@router.get("/customer/compute/instances")
def customer_instances(db: Session = Depends(get_db), user: User = Depends(get_user)):
    rows = db.execute(select(ComputeInstance, GpuOffer).join(GpuOffer, GpuOffer.id == ComputeInstance.offer_id)
                      .where(ComputeInstance.organization_id.in_(organization_ids(db, user)))
                      .order_by(ComputeInstance.created_at.desc()))
    return [instances.view(item, offer) for item, offer in rows]


def require_verified_email(user):
    if user.email_verified_at is None:
        raise HTTPException(403, "Verify your email address first")


@router.post("/customer/compute/instances", status_code=201)
def create_instance(data: InstanceInput, db: Session = Depends(get_db), user: User = Depends(get_user)):
    require_verified_email(user)
    if data.organization_id not in organization_ids(db, user):
        raise HTTPException(404, "Organization not found")
    limit_operation(db, user, "compute.mutation")
    item = instances.create(db, user, data.organization_id, data.offer_id, data.name, data.runtime, data.model_id,
                            data.ssh_key_ids)
    return instances.view(item, db.get(GpuOffer, item.offer_id))


@router.get("/customer/compute/instances/{instance_id}")
def instance_detail(instance_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_user)):
    item = owned_instance(db, user, instance_id)
    return instances.detail(db, item, db.get(GpuOffer, item.offer_id))


@router.post("/customer/compute/instances/{instance_id}/snapshots", status_code=201)
def request_snapshot(instance_id: UUID, data: SnapshotInput, db: Session = Depends(get_db),
                     user: User = Depends(get_user)):
    item = owned_instance(db, user, instance_id)
    if not data.confirm:
        raise HTTPException(422, "Confirmation is required")
    limit_operation(db, user, "compute.mutation")
    return instances.snapshot_view(instances.request_snapshot(db, user, item, data.name))


@router.post("/customer/compute/instances/{instance_id}/terminate")
def terminate_instance(instance_id: UUID, data: ConfirmInput, db: Session = Depends(get_db),
                       user: User = Depends(get_user)):
    item = owned_instance(db, user, instance_id)
    confirmed_mutation(db, user, data)
    return instances.view(instances.terminate(db, user, item), db.get(GpuOffer, item.offer_id))


@router.get("/customer/ssh-keys")
def list_ssh_keys(db: Session = Depends(get_db), user: User = Depends(get_user)):
    return [ssh_keys.view(item) for item in db.scalars(select(SshKey).where(
        SshKey.organization_id.in_(organization_ids(db, user))).order_by(SshKey.created_at.desc()))]


@router.post("/customer/ssh-keys", status_code=201)
def add_ssh_key(data: SshKeyInput, db: Session = Depends(get_db), user: User = Depends(get_user)):
    if data.organization_id not in organization_ids(db, user):
        raise HTTPException(404, "Organization not found")
    limit_operation(db, user, "compute.mutation")
    public_key, fingerprint = ssh_keys.parse(data.public_key)
    existing = select(func.count(SshKey.id)).where(SshKey.organization_id == data.organization_id)
    if db.scalar(existing) >= ssh_keys.MAX_KEYS_PER_ORGANIZATION:
        raise HTTPException(409, "Key limit reached for this organization")
    if db.scalar(select(SshKey.id).where(SshKey.organization_id == data.organization_id,
                                         SshKey.fingerprint == fingerprint)):
        raise HTTPException(409, "This key is already registered")
    item = SshKey(organization_id=data.organization_id, name=data.name, public_key=public_key,
                  fingerprint=fingerprint, created_by=user.id)
    db.add(item)
    db.flush()
    record(db, user, "ssh_key.create", "ssh_key", item.id)
    db.commit()
    return ssh_keys.view(item)


@router.delete("/customer/ssh-keys/{key_id}")
def delete_ssh_key(key_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_user)):
    item = db.get(SshKey, key_id)
    if item is None or item.organization_id not in organization_ids(db, user):
        raise HTTPException(404, "Key not found")
    limit_operation(db, user, "compute.mutation")
    record(db, user, "ssh_key.delete", "ssh_key", item.id)
    db.delete(item)
    db.commit()
    return {"deleted": True}


@router.get("/customer/credits")
def customer_credits(db: Session = Depends(get_db), user: User = Depends(get_user)):
    result = []
    for organization in db.scalars(select(Organization).where(Organization.id.in_(organization_ids(db, user)))):
        entries = db.scalars(select(CreditEntry).where(CreditEntry.organization_id == organization.id)
                             .order_by(CreditEntry.created_at.desc()).limit(100))
        result.append({"organization_id": str(organization.id), "organization": organization.name,
                       "compute_enabled": organization.compute_enabled, "card_topup": stripe.enabled(),
                       "balance_eur": str(credits.balance(db, organization.id)),
                       "entries": [credits.entry(row) for row in entries]})
    return result


@router.post("/customer/credits/checkout")
def credit_checkout(data: CheckoutInput, db: Session = Depends(get_db), user: User = Depends(get_user)):
    require_verified_email(user)
    if data.organization_id not in organization_ids(db, user):
        raise HTTPException(404, "Organization not found")
    limit_operation(db, user, "credit.checkout", limit=10)
    return {"url": stripe.create_checkout(data.organization_id, user.email, data.amount_eur)}


@router.post("/billing/stripe/webhook", include_in_schema=False)
async def stripe_webhook(request: Request, db: Session = Depends(get_db)):
    if not stripe.enabled():
        raise HTTPException(503, "Card top-up is not active")
    payload = await request.body()
    stripe.verify_signature(payload, request.headers.get("stripe-signature"), settings.stripe_webhook_secret)
    stripe.handle_event(db, json.loads(payload))
    return {"received": True}


@router.get("/admin/compute/snapshots")
def admin_snapshots(status: str = "requested", db: Session = Depends(get_db), _: User = Depends(get_staff)):
    rows = db.execute(select(ComputeSnapshot, ComputeInstance.name).join(
        ComputeInstance, ComputeInstance.id == ComputeSnapshot.instance_id)
        .where(ComputeSnapshot.status == status).order_by(ComputeSnapshot.created_at).limit(200))
    return [{**instances.snapshot_view(snapshot), "instance_name": name,
             "organization_id": str(snapshot.organization_id)} for snapshot, name in rows]


@router.post("/admin/compute/snapshots/{snapshot_id}/complete")
def complete_snapshot(snapshot_id: UUID, data: SnapshotResultInput, db: Session = Depends(get_db),
                      actor: User = Depends(get_operation_admin)):
    snapshot = db.get(ComputeSnapshot, snapshot_id)
    if snapshot is None:
        raise HTTPException(404, "Snapshot not found")
    if not data.provider_reference:
        raise HTTPException(422, "Record the provider's snapshot reference")
    return instances.snapshot_view(instances.finish_snapshot(db, actor, snapshot, completed=True,
                                                             detail_text=data.provider_reference))


@router.post("/admin/compute/snapshots/{snapshot_id}/decline")
def decline_snapshot(snapshot_id: UUID, data: SnapshotResultInput, db: Session = Depends(get_db),
                     actor: User = Depends(get_operation_admin)):
    snapshot = db.get(ComputeSnapshot, snapshot_id)
    if snapshot is None:
        raise HTTPException(404, "Snapshot not found")
    if not data.reason:
        raise HTTPException(422, "Give the customer a reason")
    return instances.snapshot_view(instances.finish_snapshot(db, actor, snapshot, completed=False,
                                                             detail_text=data.reason))


@router.patch("/admin/compute/instances/{instance_id}/node")
def link_instance_node(instance_id: UUID, data: NodeLinkInput, db: Session = Depends(get_db),
                       actor: User = Depends(get_operation_admin)):
    item = owned_instance(db, actor, instance_id)
    item = instances.link_node(db, actor, item, data.node_id)
    return instances.view(item, db.get(GpuOffer, item.offer_id), staff=True)


@router.get("/admin/compute/instances")
def admin_instances(status: str | None = None, db: Session = Depends(get_db), _: User = Depends(get_staff)):
    query = (select(ComputeInstance, GpuOffer).join(GpuOffer, GpuOffer.id == ComputeInstance.offer_id)
             .order_by(ComputeInstance.created_at.desc()).limit(200))
    if status:
        query = query.where(ComputeInstance.status == status)
    return [instances.view(item, offer, staff=True) for item, offer in db.execute(query)]


@router.post("/admin/compute/instances/{instance_id}/fulfill")
def fulfill_instance(instance_id: UUID, data: FulfillInput, db: Session = Depends(get_db),
                     actor: User = Depends(get_operation_admin)):
    item = owned_instance(db, actor, instance_id)
    return instances.view(instances.fulfill(db, actor, item, data.provider_server_id, data.public_address, data.ssh_user), db.get(GpuOffer, item.offer_id), staff=True)


@router.post("/admin/compute/instances/{instance_id}/confirm-terminated")
def confirm_terminated(instance_id: UUID, data: ConfirmInput, db: Session = Depends(get_db),
                       actor: User = Depends(get_operation_admin)):
    if not data.confirm:
        raise HTTPException(422, "Confirmation is required")
    item = instances.confirm_terminated(db, actor, owned_instance(db, actor, instance_id))
    return instances.view(item, db.get(GpuOffer, item.offer_id), staff=True)


@router.post("/admin/compute/instances/{instance_id}/fail")
def fail_instance(instance_id: UUID, data: FailInput, db: Session = Depends(get_db),
                  actor: User = Depends(get_operation_admin)):
    item = instances.fail(db, actor, owned_instance(db, actor, instance_id), data.reason)
    return instances.view(item, db.get(GpuOffer, item.offer_id), staff=True)


@router.post("/admin/organizations/{organization_id}/credits", status_code=201)
def record_credit(organization_id: UUID, data: CreditEntryInput, db: Session = Depends(get_db),
                  actor: User = Depends(get_operation_admin)):
    reference = f"manual:{organization_id}:{data.reference}" if data.reference else None
    credits.record_manual(db, actor, organization_id, data.amount_eur, data.kind, data.description, reference)
    return {"balance_eur": str(credits.balance(db, organization_id))}


@router.patch("/admin/organizations/{organization_id}/compute")
def set_compute_access(organization_id: UUID, data: ComputeAccessInput, db: Session = Depends(get_db),
                       actor: User = Depends(get_operation_admin)):
    organization = db.get(Organization, organization_id)
    if organization is None:
        raise HTTPException(404, "Organization not found")
    organization.compute_enabled = data.enabled
    record(db, actor, "compute.access_enable" if data.enabled else "compute.access_disable", "organization", organization.id)
    db.commit()
    return {"organization_id": str(organization.id), "compute_enabled": organization.compute_enabled}


@router.patch("/admin/offers/{offer_id}/publication")
def publish_offer(offer_id: UUID, data: OfferPublicationInput, db: Session = Depends(get_db),
                  actor: User = Depends(get_operation_admin)):
    offer = db.get(GpuOffer, offer_id)
    if offer is None:
        raise HTTPException(404, "Offer not found")
    if data.self_service and data.customer_hourly_eur is None:
        raise HTTPException(422, "A customer hourly price is required to publish an offer")
    if data.customer_hourly_eur is not None and data.customer_hourly_eur < offer.hourly_cost_eur:
        raise HTTPException(422, "The customer price cannot be below the recorded provider cost")
    offer.self_service, offer.provider_sku = data.self_service, data.provider_sku
    # A breakdown is only meaningful for an offer that is on sale.
    offer.show_breakdown = data.show_breakdown and data.self_service
    if data.customer_hourly_eur is not None:
        offer.customer_hourly_eur = data.customer_hourly_eur
    record(db, actor, "offer.publication", "gpu_offer", offer.id)
    db.commit()
    return {"id": str(offer.id), "self_service": offer.self_service,
            "customer_hourly_eur": str(offer.customer_hourly_eur) if offer.customer_hourly_eur is not None else None}
