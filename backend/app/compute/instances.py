"""Self-service GPU instances: ordering, fulfilment, per-second billing and credit stops.

Billing starts only when an instance is actually running and ends when the customer
asks to terminate it or credit runs out; operator delays are never charged.
"""
from datetime import timedelta
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import func, select

from app.audit.service import record
from app.compute import credits, notices
from app.notifications.alerts import alert_staff
from app.core.models import (ComputeEvent, ComputeInstance, ComputeSnapshot, CreditEntry, GpuNode, GpuOffer,
                             Organization, Provider, SshKey, now)

# "managed": we install, update and monitor the chosen model; the customer only uses the API.
RUNTIMES = {"vllm", "ollama", "open_webui", "none", "managed"}
MAX_SNAPSHOTS_PER_INSTANCE = 2
ACTIVE = ("requested", "awaiting_operator", "provisioning", "running", "terminating")
MAX_ACTIVE_PER_ORGANIZATION = 3
MINIMUM_START_CREDIT_EUR = Decimal("5")
CHARGE_INTERVAL = timedelta(minutes=5)


def log(db, item, kind, message):
    db.add(ComputeEvent(instance_id=item.id, kind=kind, message=message[:300]))


def offer_view(offer, provider):
    return {"id": str(offer.id), "name": offer.name, "provider": provider.name, "region": offer.region,
            "gpu_model": offer.gpu_model, "gpu_count": offer.gpu_count, "vram_gb": offer.vram_gb,
            "cpu_cores": offer.cpu_cores, "ram_gb": offer.ram_gb, "storage_gb": offer.storage_gb,
            "hourly_price_eur": str(offer.customer_hourly_eur),
            "automatic": provider.adapter != "manual" and provider.adapter_verified_at is not None}


def published_offers(db):
    return [offer_view(offer, provider) for offer, provider in db.execute(
        select(GpuOffer, Provider).join(Provider, Provider.id == GpuOffer.provider_id).where(
            GpuOffer.self_service.is_(True), GpuOffer.customer_hourly_eur.is_not(None),
            Provider.enabled.is_(True)).order_by(GpuOffer.customer_hourly_eur))]


def view(item, offer=None, *, staff=False):
    data = {"id": str(item.id), "organization_id": str(item.organization_id), "name": item.name,
            "gpu": f"{offer.gpu_count}× {offer.gpu_model}" if offer else None,
            "region": offer.region if offer else None,
            "runtime": item.runtime, "model_id": item.model_id, "status": item.status,
            "status_detail": item.status_detail, "hourly_price_eur": str(item.hourly_price_eur),
            "public_address": item.public_address, "created_at": item.created_at.isoformat(),
            "started_at": item.started_at.isoformat() if item.started_at else None,
            "stopped_at": item.stopped_at.isoformat() if item.stopped_at else None,
            "ssh_user": item.ssh_user,
            "ssh_command": f"ssh {item.ssh_user}@{item.public_address}"
            if item.status == "running" and item.ssh_user and item.public_address else None,
            "ssh_key_count": len(item.authorized_keys.splitlines()),
            "managed": item.runtime == "managed",
            "node_id": str(item.node_id) if item.node_id else None}
    if staff:
        data.update(provider_id=str(item.provider_id), offer_id=str(item.offer_id),
                    provider_server_id=item.provider_server_id, authorized_keys=item.authorized_keys)
    return data


def create(db, actor, organization_id, offer_id, name, runtime, model_id, ssh_key_ids):
    if runtime not in RUNTIMES:
        raise HTTPException(422, "Unsupported runtime")
    if runtime == "managed" and not model_id:
        raise HTTPException(422, "Name the model you want us to operate")
    organization = db.scalar(select(Organization).where(Organization.id == organization_id).with_for_update())
    if organization is None or organization.status != "active":
        raise HTTPException(409, "This organization cannot order compute")
    if not organization.compute_enabled:
        raise HTTPException(403, "Self-service compute is not enabled for this organization yet")
    offer = db.get(GpuOffer, offer_id)
    provider = db.get(Provider, offer.provider_id) if offer else None
    if offer is None or not offer.self_service or offer.customer_hourly_eur is None or not provider.enabled:
        raise HTTPException(404, "GPU offer not available")
    active = db.scalar(select(func.count(ComputeInstance.id)).where(
        ComputeInstance.organization_id == organization_id, ComputeInstance.status.in_(ACTIVE)))
    if active >= MAX_ACTIVE_PER_ORGANIZATION:
        raise HTTPException(409, f"At most {MAX_ACTIVE_PER_ORGANIZATION} active GPU instances per organization")
    required = max(MINIMUM_START_CREDIT_EUR, offer.customer_hourly_eur * 2)
    if credits.balance(db, organization_id) < required:
        raise HTTPException(402, f"At least €{required:.2f} prepaid credit is required to start this GPU")
    keys = list(db.scalars(select(SshKey).where(SshKey.id.in_(ssh_key_ids),
                                                SshKey.organization_id == organization_id)))
    if not keys or len(keys) != len(set(ssh_key_ids)):
        raise HTTPException(422, "Choose at least one SSH key of this organization")
    authorized = "\n".join(f"{key.public_key} rheincompute:{key.name}" for key in keys)
    item = ComputeInstance(organization_id=organization_id, offer_id=offer.id, provider_id=provider.id,
                           name=name, runtime=runtime, model_id=model_id or None, status="requested",
                           hourly_price_eur=offer.customer_hourly_eur, requested_by=actor.id,
                           authorized_keys=authorized)
    db.add(item)
    db.flush()
    log(db, item, "ordered", f"Ordered {runtime} at €{item.hourly_price_eur}/hour")
    record(db, actor, "compute.create", "compute_instance", item.id)
    db.commit()
    return item


def charge(db, item, until):
    """Charges whole seconds from billed_until to until at the price fixed at order time."""
    if item.billed_until is None or until <= item.billed_until:
        return
    seconds = Decimal(int((until - item.billed_until).total_seconds()))
    if seconds:
        amount = (item.hourly_price_eur * seconds / 3600).quantize(Decimal("0.0001"))
        credits.post(db, item.organization_id, -amount, "usage", f"{item.id}:{item.billed_until.isoformat()}",
                     f"{item.name}: {seconds} s GPU time")
        item.billed_until = item.billed_until + timedelta(seconds=int(seconds))


def stop_billing(db, item, detail):
    if item.status == "running":
        charge(db, item, now())
    item.status, item.status_detail, item.stopped_at = "terminating", detail, now()


def terminate(db, actor, item):
    if item.status in ("requested", "awaiting_operator"):
        item.status, item.status_detail = "cancelled", "Cancelled before it started; nothing was charged"
    elif item.status in ("provisioning", "running"):
        stop_billing(db, item, "Termination requested by the customer")
    else:
        raise HTTPException(409, "This instance is not active")
    log(db, item, "termination", item.status_detail)
    record(db, actor, "compute.terminate", "compute_instance", item.id)
    db.commit()
    return item


def fulfill(db, actor, item, provider_server_id, public_address, ssh_user="root"):
    """Operator confirms a manually provisioned server is running; billing starts now."""
    if item.status != "awaiting_operator":
        raise HTTPException(409, "Only instances awaiting an operator can be fulfilled")
    started = now()
    item.status, item.status_detail = "running", "Provisioned by an operator"
    item.provider_server_id, item.public_address, item.ssh_user = provider_server_id, public_address, ssh_user
    item.started_at = item.billed_until = started
    log(db, item, "running", "Server provisioned; billing started")
    record(db, actor, "compute.fulfill", "compute_instance", item.id)
    db.commit()
    return item


def confirm_terminated(db, actor, item):
    if item.status != "terminating":
        raise HTTPException(409, "Only terminating instances can be confirmed")
    item.status, item.status_detail = "terminated", "Provider server deleted"
    log(db, item, "terminated", "Provider server deleted")
    record(db, actor, "compute.confirm_terminated", "compute_instance", item.id)
    db.commit()
    return item


def fail(db, actor, item, reason):
    if item.status not in ("awaiting_operator", "provisioning"):
        raise HTTPException(409, "Only unstarted instances can be marked failed")
    item.status, item.status_detail = "failed", reason[:500]
    log(db, item, "failed", item.status_detail)
    record(db, actor, "compute.fail", "compute_instance", item.id)
    db.commit()
    return item


def meter(db, at=None):
    """Worker step: charge running instances and stop those whose credit cannot cover the next interval."""
    at = at or now()
    ids = list(db.scalars(select(ComputeInstance.id).where(ComputeInstance.status == "running")))
    stopped = []
    for instance_id in ids:
        item = db.scalar(select(ComputeInstance).where(ComputeInstance.id == instance_id,
            ComputeInstance.status == "running").with_for_update(skip_locked=True))
        if item is None:
            continue
        if at - item.billed_until >= CHARGE_INTERVAL:
            charge(db, item, at)
        reserve = item.hourly_price_eur * Decimal(CHARGE_INTERVAL.total_seconds()) / 3600
        if credits.balance(db, item.organization_id) < reserve:
            charge(db, item, at)
            item.status, item.status_detail, item.stopped_at = "terminating", "Prepaid credit exhausted", at
            stopped.append(item.id)
            log(db, item, "credit_stop", "Prepaid credit exhausted; billing stopped")
            notices.instance_stopped(db, item)
        db.commit()
    for organization_id in set(db.scalars(select(ComputeInstance.organization_id).where(ComputeInstance.id.in_(ids)))):
        notices.check_low_credit(db, organization_id)
        db.commit()
    return stopped


def route_requests(db):
    """Worker step: hand new orders to provisioning.

    No provider adapter is verified yet, so every order waits for an operator. A verified
    adapter will take `requested` instances here instead (create, poll, delete via its API).
    """
    for item in db.scalars(select(ComputeInstance).where(ComputeInstance.status == "requested")
                           .with_for_update(skip_locked=True)):
        item.status, item.status_detail = "awaiting_operator", "Waiting for an operator to provision the GPU server"
        log(db, item, "queued", "Waiting for our team to provision the server")
        alert_staff(db, f"New GPU order: {item.name}",
                    f"An order for {item.name} at €{item.hourly_price_eur}/hour waits for provisioning.", "/compute")
    db.commit()


def charges(db, item):
    """Usage charges booked for this instance; references look like `<instance id>:<period start>`."""
    rows = list(db.scalars(select(CreditEntry).where(CreditEntry.kind == "usage",
        CreditEntry.reference.like(f"{item.id}:%")).order_by(CreditEntry.created_at.desc()).limit(200)))
    total = -sum((row.amount_eur for row in rows), Decimal(0))
    return {"total_eur": str(total), "entries": [{"id": str(row.id), "amount_eur": str(-row.amount_eur),
            "description": row.description, "created_at": row.created_at.isoformat()} for row in rows[:50]]}


def snapshot_view(item):
    return {"id": str(item.id), "instance_id": str(item.instance_id), "name": item.name, "status": item.status,
            "provider_reference": item.provider_reference, "note": item.note,
            "created_at": item.created_at.isoformat(),
            "completed_at": item.completed_at.isoformat() if item.completed_at else None}


def detail(db, item, offer, *, staff=False):
    provider = db.get(Provider, item.provider_id)
    events = db.scalars(select(ComputeEvent).where(ComputeEvent.instance_id == item.id)
                        .order_by(ComputeEvent.created_at.desc()).limit(100))
    snapshots = db.scalars(select(ComputeSnapshot).where(ComputeSnapshot.instance_id == item.id)
                           .order_by(ComputeSnapshot.created_at.desc()))
    return {**view(item, offer, staff=staff),
            "specs": {"gpu": view(item, offer)["gpu"], "vram_gb": offer.vram_gb, "cpu_cores": offer.cpu_cores,
                      "ram_gb": offer.ram_gb, "storage_gb": offer.storage_gb, "provider": provider.name},
            "charges": charges(db, item),
            "events": [{"id": str(row.id), "kind": row.kind, "message": row.message,
                        "created_at": row.created_at.isoformat()} for row in events],
            "snapshots": [snapshot_view(row) for row in snapshots]}


def request_snapshot(db, actor, item, name):
    if item.status != "running":
        raise HTTPException(409, "Snapshots can only be requested for running instances")
    open_snapshots = db.scalar(select(func.count(ComputeSnapshot.id)).where(
        ComputeSnapshot.instance_id == item.id, ComputeSnapshot.status.in_(("requested", "completed"))))
    if open_snapshots >= MAX_SNAPSHOTS_PER_INSTANCE:
        raise HTTPException(409, f"At most {MAX_SNAPSHOTS_PER_INSTANCE} snapshots per instance")
    snapshot = ComputeSnapshot(instance_id=item.id, organization_id=item.organization_id, name=name,
                               requested_by=actor.id)
    db.add(snapshot)
    db.flush()
    log(db, item, "snapshot_requested", f"Snapshot {name} requested")
    alert_staff(db, f"Snapshot requested: {item.name}",
                f"The customer asked for a snapshot named {name} of instance {item.name}. Create it at the provider, "
                "confirm any storage cost with the customer first, then record it as completed.", "/compute")
    record(db, actor, "compute.snapshot_request", "compute_snapshot", snapshot.id)
    db.commit()
    return snapshot


def finish_snapshot(db, actor, snapshot, *, completed, detail_text):
    if snapshot.status != "requested":
        raise HTTPException(409, "This snapshot request was already handled")
    item = db.get(ComputeInstance, snapshot.instance_id)
    snapshot.status = "completed" if completed else "failed"
    snapshot.completed_at = now()
    if completed:
        snapshot.provider_reference = detail_text
        log(db, item, "snapshot_completed", f"Snapshot {snapshot.name} is ready")
    else:
        snapshot.note = detail_text[:300]
        log(db, item, "snapshot_declined", f"Snapshot {snapshot.name} was not created: {detail_text[:200]}")
    record(db, actor, "compute.snapshot_complete" if completed else "compute.snapshot_fail", "compute_snapshot", snapshot.id)
    db.commit()
    return snapshot


def link_node(db, actor, item, node_id):
    if node_id is not None:
        node = db.get(GpuNode, node_id)
        if node is None or node.organization_id != item.organization_id:
            raise HTTPException(422, "The node must belong to the same organization")
    item.node_id = node_id
    log(db, item, "monitoring", "Hardware monitoring connected" if node_id else "Hardware monitoring disconnected")
    record(db, actor, "compute.link_node", "compute_instance", item.id)
    db.commit()
    return item
