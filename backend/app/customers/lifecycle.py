from fastapi import HTTPException
from sqlalchemy import select

from app.audit.service import record
from app.core.models import Deployment, DeploymentJob, GatewayKey, GpuNode, NodeActionJob, Organization
from app.infrastructure.keys import revoke


def active_organization(db, organization_id, *, lock=False):
    query = select(Organization).where(Organization.id == organization_id)
    item = db.scalar(query.with_for_update() if lock else query)
    if item is None:
        raise HTTPException(404, "Customer not found")
    if item.status != "active":
        raise HTTPException(409, "Customer is suspended or suspension is in progress")
    return item


def suspend(db, actor, organization_id, reason):
    item = db.scalar(select(Organization).where(Organization.id == organization_id).with_for_update())
    if item is None:
        raise HTTPException(404, "Customer not found")
    if item.status == "suspended":
        return item
    node_ids = select(GpuNode.id).where(GpuNode.organization_id == item.id)
    busy = db.scalar(select(DeploymentJob.id).join(Deployment).where(
        Deployment.organization_id == item.id, DeploymentJob.status.in_(["queued", "running"])))
    action = db.scalar(select(NodeActionJob.id).where(NodeActionJob.node_id.in_(node_ids),
        NodeActionJob.status.in_(["queued", "running"])))
    if busy or action:
        raise HTTPException(409, "Wait for active infrastructure jobs before suspending this customer")
    item.status = "suspending"
    item.suspension_reason = reason.strip()
    record(db, actor, "customer.suspension.begin", "organization", item.id)
    db.commit()
    # The persisted status prevents new key generation even if revocation fails.
    key_ids = list(db.scalars(select(GatewayKey.id).where(
        GatewayKey.organization_id == item.id, GatewayKey.revoked_at.is_(None))))
    for key_id in key_ids:
        try:
            revoke(db, actor, key_id)
        except HTTPException:
            db.rollback()
            raise HTTPException(502, "Suspension incomplete. New access is blocked; retry to finish gateway key revocation")
    item = db.get(Organization, organization_id)
    item.status = "suspended"
    record(db, actor, "customer.suspend", "organization", item.id)
    db.commit()
    return item


def resume(db, actor, organization_id):
    item = db.scalar(select(Organization).where(Organization.id == organization_id).with_for_update())
    if item is None:
        raise HTTPException(404, "Customer not found")
    if item.status == "suspending":
        raise HTTPException(409, "Finish pending key revocation before reactivating this customer")
    item.status = "active"
    item.suspension_reason = None
    record(db, actor, "customer.resume", "organization", item.id)
    db.commit()
    return item
