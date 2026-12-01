"""Virtual-key lifecycle. Secrets exist only in the gateway response and request memory."""
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.auth.security import require_organization
from app.core.models import AuditLog, Deployment, GatewayKey, GpuNode, Organization, User, now
from app.infrastructure.gateway import gateway_request, hash_key


def lock_organization(db: Session, user: User, organization_id: UUID):
    require_organization(db, user, organization_id)
    db.scalar(select(Organization).where(Organization.id == organization_id).with_for_update())


def owned_key(db: Session, user: User, key_id: UUID):
    item = db.get(GatewayKey, key_id)
    if item is None:
        raise HTTPException(404, "API key not found")
    lock_organization(db, user, item.organization_id)
    return db.scalar(select(GatewayKey).where(GatewayKey.id == key_id)
                     .with_for_update().execution_options(populate_existing=True))


def record(db: Session, user: User, action: str, item: GatewayKey):
    db.add(AuditLog(actor_id=user.id, action=action, subject_type="api_key", subject_id=str(item.id)))


def delete_remote(node: GpuNode, item: GatewayKey):
    result = gateway_request(node, "POST", "/key/delete", {"keys": [item.key_hash]})
    deleted = result.get("deleted_keys") if isinstance(result, dict) else None
    if not isinstance(deleted, list) or item.key_hash not in deleted:
        raise HTTPException(502, "Gateway did not confirm key revocation")


def issue(db: Session, user: User, target: Deployment, label: str, source: GatewayKey | None = None):
    organization = db.get(Organization, target.organization_id)
    if organization is None or organization.status != "active":
        raise HTTPException(409, "Customer is suspended or suspension is in progress")
    node = db.get(GpuNode, target.node_id)
    if target.status != "running" or node is None or node.status != "running":
        raise HTTPException(409, "Deployment is not running")
    limits = (source.rpm_limit, source.tpm_limit, source.max_budget_usd) if source else (
        node.key_rpm_limit, node.key_tpm_limit, node.key_max_budget_usd)
    if not all(limits):
        raise HTTPException(409, "Gateway key limits are not configured")
    active = db.scalar(select(func.count(GatewayKey.id)).where(
        GatewayKey.organization_id == target.organization_id, GatewayKey.revoked_at.is_(None)))
    if source is None and active >= organization.max_active_keys:
        raise HTTPException(409, f"Maximum of {organization.max_active_keys} active application keys reached")
    result = gateway_request(node, "POST", "/key/generate", {
        "key_alias": label, "models": [target.served_name], "user_id": str(target.organization_id),
        "rpm_limit": limits[0], "tpm_limit": limits[1], "max_budget": float(limits[2]),
        "budget_duration": "30d", "allowed_routes": ["llm_api_routes"],
        "metadata": {"rheincompute_organization_id": str(target.organization_id)}})
    raw = result.get("key") if isinstance(result, dict) else None
    if not isinstance(raw, str) or not raw.startswith("sk-"):
        raise HTTPException(502, "Gateway did not return a usable key")
    item = GatewayKey(organization_id=target.organization_id, deployment_id=target.id,
                      key_hash=hash_key(raw), label=label, rpm_limit=limits[0],
                      tpm_limit=limits[1], max_budget_usd=limits[2],
                      replaces_key_id=source.id if source else None, rotation_pending=source is not None)
    try:
        db.add(item)
        db.flush()
        record(db, user, "api_key.replacement.prepare" if source else "api_key.create", item)
        db.commit()
    except Exception:
        db.rollback()
        try:
            delete_remote(node, item)
        except Exception:
            raise HTTPException(502, "Key persistence and gateway cleanup failed; contact support")
        raise HTTPException(500, "Gateway key could not be recorded; please retry")
    return item, raw, node


def create(db: Session, user: User, deployment_id: UUID, label: str):
    target = db.get(Deployment, deployment_id)
    if target is None:
        raise HTTPException(404, "Deployment not found")
    lock_organization(db, user, target.organization_id)
    return issue(db, user, target, label)


def revoke(db: Session, user: User, key_id: UUID):
    item = owned_key(db, user, key_id)
    if not item.revoked_at:
        target = db.get(Deployment, item.deployment_id)
        delete_remote(db.get(GpuNode, target.node_id), item)
        item.revoked_at = now()
        item.rotation_pending = False
        record(db, user, "api_key.revoke", item)
        db.commit()
    return item


def rotate(db: Session, user: User, key_id: UUID):
    source = owned_key(db, user, key_id)
    if source.revoked_at or source.rotation_pending:
        raise HTTPException(409, "Only an active key can be rotated")
    pending = db.scalar(select(GatewayKey.id).where(GatewayKey.replaces_key_id == source.id,
                        GatewayKey.rotation_pending.is_(True), GatewayKey.revoked_at.is_(None)))
    if pending:
        raise HTTPException(409, "An incomplete replacement exists; revoke it before retrying")
    target = db.get(Deployment, source.deployment_id)
    replacement, raw, node = issue(db, user, target, source.label, source=source)
    # The replacement is durable before the remote old key is touched. A process
    # interruption leaves a visible pending record that can be explicitly revoked.
    lock_organization(db, user, source.organization_id)
    if db.get(Organization, source.organization_id).status != "active":
        raise HTTPException(409, "Customer access is blocked; pending replacement must be revoked")
    db.refresh(replacement)
    if replacement.revoked_at:
        raise HTTPException(409, "Replacement was revoked before rotation completed; create a new key")
    try:
        delete_remote(node, source)
    except HTTPException:
        try:
            delete_remote(node, replacement)
        except HTTPException:
            raise HTTPException(502, "Rotation incomplete. Revoke the pending replacement and check the original key with support")
        replacement.revoked_at = now()
        replacement.rotation_pending = False
        record(db, user, "api_key.rotation.rollback", replacement)
        db.commit()
        raise HTTPException(502, "Old-key revocation was not confirmed. Replacement revoked; check the original key before retrying")
    source.revoked_at = now()
    replacement.rotation_pending = False
    record(db, user, "api_key.rotate", source)
    db.commit()
    return replacement, raw, node
