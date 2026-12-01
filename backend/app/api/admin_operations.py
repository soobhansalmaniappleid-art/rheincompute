from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession
from app.api.schemas import IncidentInput, IncidentStatusInput
from app.api.pagination import ListParams, rows
from uuid import UUID
from app.api.serializers import admin_node, incident, metric, support_ticket
from app.auth.security import get_operation_admin, get_staff
from app.core.database import get_db
from app.core.models import AuditLog, GpuNode, Incident, InfrastructureMetric, Organization, SupportTicket, User
from app.audit.service import record as audit
router = APIRouter(tags=["operations"])


@router.get("/admin/audit-logs")
def audit_logs(params: ListParams = Depends(), db: DbSession = Depends(get_db), _: User = Depends(get_staff)):
    return [{"id":str(item.id),"actor_id":str(item.actor_id),"action":item.action,
             "subject_type":item.subject_type,"subject_id":item.subject_id,"created_at":item.created_at.isoformat()}
            for item in rows(db, AuditLog, params, fields=("action","subject_type","subject_id"))]


@router.get("/admin/incidents")
def admin_incidents(params: ListParams = Depends(), db: DbSession = Depends(get_db), _: User = Depends(get_staff)):
    return [incident(x) for x in rows(db, Incident, params, fields=("title", "details"))]


@router.get("/admin/support")
def admin_support(params: ListParams = Depends(), db: DbSession = Depends(get_db), _: User = Depends(get_staff)):
    return [support_ticket(x) for x in rows(db, SupportTicket, params, fields=("subject", "message"))]


@router.patch("/admin/incidents/{incident_id}")
def update_incident(incident_id: UUID, data: IncidentStatusInput, db: DbSession = Depends(get_db), actor: User = Depends(get_operation_admin)):
    item = db.get(Incident, incident_id)
    if item is None:
        raise HTTPException(404, "Incident not found")
    item.status = data.status
    audit(db, actor, "incident.status", "incident", item.id)
    db.commit()
    return incident(item)


@router.post("/admin/incidents", status_code=201)
def create_incident(data: IncidentInput, db: DbSession = Depends(get_db), actor: User = Depends(get_operation_admin)):
    if not db.get(Organization, data.organization_id):
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Customer not found")
    if data.node_id:
        target = db.get(GpuNode, data.node_id)
        if not target or target.organization_id != data.organization_id:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Node does not belong to customer")
    item = Incident(**data.model_dump())
    db.add(item)
    db.flush()
    audit(db, actor, "incident.create", "incident", item.id)
    db.commit()
    return incident(item)


@router.get("/admin/monitoring")
def monitoring(db: DbSession = Depends(get_db), _: User = Depends(get_staff)):
    node_items = list(db.scalars(select(GpuNode).order_by(GpuNode.created_at.desc())))
    latest = {}
    for node_item in node_items:
        item = db.scalar(select(InfrastructureMetric).where(InfrastructureMetric.node_id == node_item.id)
                         .order_by(InfrastructureMetric.recorded_at.desc()).limit(1))
        if item:
            latest[str(node_item.id)] = metric(item)
    return {"nodes": [admin_node(x) for x in node_items], "metrics": latest}
