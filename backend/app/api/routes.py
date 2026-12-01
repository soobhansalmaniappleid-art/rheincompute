from uuid import UUID
from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session as DbSession
from app.api.schemas import KeyInput, KeyRotationInput, LeadInput, SupportInput
from app.api.serializers import deployment, gateway_key, invoice, metric, node, organization, support_ticket
from app.auth.security import get_key_user, get_user, organization_ids, require_organization
from app.core.database import get_db
from app.core.models import Contract, Deployment, GatewayKey, GpuNode, Incident, InfrastructureMetric, Invoice, Lead, Organization, ServicePackage, SupportTicket, UsageRecord, User, now
from app.infrastructure import keys as key_lifecycle
from app.monitoring.usage import summary as usage_summary
from app.audit.service import record as audit
router = APIRouter(tags=["customer"])


@router.post("/public/leads", status_code=201)
@router.post("/leads", status_code=201, include_in_schema=False)
def create_lead(data: LeadInput, db: DbSession = Depends(get_db)):
    payload = data.model_dump()
    payload["business_email"] = str(data.business_email).lower()
    if data.service_package_id:
        from app.api.catalog import package
        selected = db.get(ServicePackage, data.service_package_id)
        if selected is None or selected.status != "published":
            raise HTTPException(409, "The selected service package is unavailable; choose another or request a custom proposal")
        payload["package_snapshot"] = package(selected)
    else:
        payload["package_snapshot"] = {}
    candidates = db.scalars(select(Lead).where(
        Lead.business_email == payload["business_email"],
        Lead.company_name == payload["company_name"],
        Lead.model_name == payload["model_name"],
        Lead.created_at > now() - timedelta(minutes=15)).order_by(Lead.created_at.desc()))
    for duplicate in candidates:
        if all(getattr(duplicate, field) == value for field, value in payload.items()):
            return {"id": str(duplicate.id), "status": duplicate.status}
    item = Lead(**payload)
    db.add(item)
    db.commit()
    return {"id": str(item.id), "status": item.status}


@router.get("/customer/overview")
@router.get("/dashboard/overview", include_in_schema=False)
def dashboard(db: DbSession = Depends(get_db), user: User = Depends(get_user)):
    ids = organization_ids(db, user)
    organizations = list(db.scalars(select(Organization).where(Organization.id.in_(ids))))
    nodes = list(db.scalars(select(GpuNode).where(GpuNode.organization_id.in_(ids)).order_by(GpuNode.created_at.desc())))
    deployments = list(db.scalars(select(Deployment).where(Deployment.organization_id.in_(ids)).order_by(Deployment.created_at.desc())))
    open_incidents = db.scalar(select(func.count(Incident.id)).where(Incident.organization_id.in_(ids), Incident.status == "open"))
    metrics = {}
    for item in db.scalars(select(InfrastructureMetric).where(
            InfrastructureMetric.node_id.in_([x.id for x in nodes]), InfrastructureMetric.recorded_at > now() - timedelta(minutes=3))
            .order_by(InfrastructureMetric.recorded_at.desc())):
        metrics.setdefault(item.node_id, metric(item))
    today = now().date()
    contracts = list(db.scalars(select(Contract).where(Contract.organization_id.in_(ids),
        Contract.status == "active", Contract.starts_on <= today,
        Contract.ends_on.is_(None) | (Contract.ends_on >= today))))
    fees = str(sum(row.managed_monthly_eur for row in contracts)) if contracts and len(contracts) == len(ids) else None
    provider_estimate = str(sum(row.provider_monthly_eur for row in nodes)) if nodes and all(
        row.provider_monthly_eur is not None for row in nodes) else None
    return {"organizations": [organization(x) for x in organizations], "nodes": [node(x) for x in nodes],
            "deployments": [deployment(x) for x in deployments], "open_incidents": open_incidents,
            "metrics": {str(key): value for key, value in metrics.items()},
            "monthly_management_fee_eur": fees, "estimated_gpu_cost_eur": provider_estimate,
            "usage": usage_summary(db, ids)}


@router.get("/customer/infrastructure")
@router.get("/infrastructure", include_in_schema=False)
def infrastructure(db: DbSession = Depends(get_db), user: User = Depends(get_user)):
    return [node(x) for x in db.scalars(select(GpuNode).where(GpuNode.organization_id.in_(organization_ids(db, user))).order_by(GpuNode.created_at.desc()))]


@router.get("/customer/infrastructure/{node_id}")
@router.get("/infrastructure/{node_id}", include_in_schema=False)
def infrastructure_detail(node_id: UUID, db: DbSession = Depends(get_db), user: User = Depends(get_user)):
    item = db.get(GpuNode, node_id)
    if not item:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Node not found")
    require_organization(db, user, item.organization_id)
    return node(item)


@router.get("/customer/deployments")
@router.get("/deployments", include_in_schema=False)
def deployments(db: DbSession = Depends(get_db), user: User = Depends(get_user)):
    return [deployment(x) for x in db.scalars(select(Deployment).where(Deployment.organization_id.in_(organization_ids(db, user))).order_by(Deployment.created_at.desc()))]


@router.get("/customer/deployments/{deployment_id}")
def customer_deployment(deployment_id: UUID, db: DbSession = Depends(get_db), user: User = Depends(get_user)):
    item = db.get(Deployment, deployment_id)
    if item is None:
        raise HTTPException(404, "Deployment not found")
    require_organization(db, user, item.organization_id)
    return deployment(item)


@router.get("/customer/usage")
@router.get("/usage", include_in_schema=False)
def usage(db: DbSession = Depends(get_db), user: User = Depends(get_user)):
    return usage_summary(db, organization_ids(db, user))


@router.get("/customer/api-keys")
@router.get("/api-keys", include_in_schema=False)
def list_keys(db: DbSession = Depends(get_db), user: User = Depends(get_user)):
    ids = organization_ids(db, user)
    last_used = select(UsageRecord.api_key_hash, func.max(UsageRecord.created_at).label("at")).where(
        UsageRecord.organization_id.in_(ids), UsageRecord.api_key_hash.is_not(None)
    ).group_by(UsageRecord.api_key_hash).subquery()
    rows = db.execute(select(GatewayKey, last_used.c.at).outerjoin(last_used,
        GatewayKey.key_hash == last_used.c.api_key_hash).where(
            GatewayKey.organization_id.in_(ids)).order_by(GatewayKey.created_at.desc()))
    return [gateway_key(item, at) for item, at in rows]


@router.post("/customer/api-keys", status_code=201)
@router.post("/api-keys", status_code=201, include_in_schema=False)
def create_key(data: KeyInput, db: DbSession = Depends(get_db), user: User = Depends(get_key_user)):
    item, raw, node_item = key_lifecycle.create(db, user, data.deployment_id, data.label)
    return {**gateway_key(item), "secret": raw, "api_base_url": f"https://{node_item.api_domain}/v1"}


@router.post("/customer/api-keys/{key_id}/rotate", status_code=201)
@router.post("/api-keys/{key_id}/rotate", status_code=201, include_in_schema=False)
def rotate_key(key_id: UUID, data: KeyRotationInput, db: DbSession = Depends(get_db), user: User = Depends(get_key_user)):
    item, raw, node_item = key_lifecycle.rotate(db, user, key_id)
    return {**gateway_key(item), "secret": raw, "api_base_url": f"https://{node_item.api_domain}/v1"}


@router.delete("/customer/api-keys/{key_id}")
@router.delete("/api-keys/{key_id}", include_in_schema=False)
def revoke_key(key_id: UUID, db: DbSession = Depends(get_db), user: User = Depends(get_key_user)):
    return gateway_key(key_lifecycle.revoke(db, user, key_id))


@router.get("/customer/billing")
@router.get("/billing/invoices", include_in_schema=False)
def invoices(db: DbSession = Depends(get_db), user: User = Depends(get_user)):
    return [invoice(x) for x in db.scalars(select(Invoice).where(Invoice.organization_id.in_(organization_ids(db, user)), Invoice.status == "issued").order_by(Invoice.period.desc()))]


@router.get("/customer/support")
@router.get("/support", include_in_schema=False)
def support_tickets(db: DbSession = Depends(get_db), user: User = Depends(get_user)):
    return [support_ticket(x) for x in db.scalars(select(SupportTicket).where(SupportTicket.organization_id.in_(organization_ids(db, user))).order_by(SupportTicket.created_at.desc()))]


@router.post("/customer/support", status_code=201)
@router.post("/support", status_code=201, include_in_schema=False)
def create_support_ticket(data: SupportInput, db: DbSession = Depends(get_db), user: User = Depends(get_user)):
    require_organization(db, user, data.organization_id)
    item = SupportTicket(**data.model_dump(), user_id=user.id)
    db.add(item)
    db.flush()
    audit(db, user, "support.create", "support_ticket", item.id)
    db.commit()
    return support_ticket(item)

from app.api.admin_identity import router as identity_router
router.include_router(identity_router)

from app.api.admin_supply import router as supply_router
router.include_router(supply_router)

from app.api.admin_deployments import router as deployments_router
router.include_router(deployments_router)

from app.api.admin_billing import router as billing_router
router.include_router(billing_router)

from app.api.catalog import router as catalog_router
router.include_router(catalog_router)
from app.api.compute import router as compute_router
router.include_router(compute_router)
from app.api.agency import router as agency_router
router.include_router(agency_router)
from app.api.playground import router as playground_router
router.include_router(playground_router)
from app.api.agents import router as agents_router
router.include_router(agents_router)
from app.api.nodes import router as nodes_router
router.include_router(nodes_router)
from app.api.agent_protocol import router as agent_protocol_router
router.include_router(agent_protocol_router)

from app.api.admin_operations import router as operations_router
router.include_router(operations_router)

from app.api.ai import router as ai_router
router.include_router(ai_router)
