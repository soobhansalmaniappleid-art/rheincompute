from datetime import timedelta
from fastapi import HTTPException
from sqlalchemy import select,func

from app.api.serializers import node,admin_node,deployment,incident
from app.auth.security import require_organization
from app.core.models import AuditLog,Deployment,DeploymentEvent,DeploymentJob,GpuNode,Incident,NodeAgentCredential,NodeAgentSample,Provider,ProviderCharge,now


def owned_node(db,node_id,user,*,admin=False):
    item=db.get(GpuNode,node_id)
    if item is None:raise HTTPException(404,"Node not found")
    if not admin:require_organization(db,user,item.organization_id)
    return item


def detail(db,item,*,admin=False):
    sample=db.scalar(select(NodeAgentSample).where(NodeAgentSample.node_id==item.id,
        NodeAgentSample.organization_id==item.organization_id).order_by(NodeAgentSample.observed_at.desc()).limit(1))
    provider=db.get(Provider,item.provider_id) if item.provider_id else None
    deployments=list(db.scalars(select(Deployment).where(Deployment.node_id==item.id,
        Deployment.organization_id==item.organization_id).order_by(Deployment.created_at.desc()).limit(100)))
    incidents=db.scalars(select(Incident).where(Incident.node_id==item.id,
        Incident.organization_id==item.organization_id).order_by(Incident.created_at.desc()).limit(50))
    credentials=list(db.scalars(select(NodeAgentCredential).where(NodeAgentCredential.node_id==item.id,
        NodeAgentCredential.revoked_at.is_(None)).order_by(NodeAgentCredential.created_at.desc()).limit(10)))
    period=now().strftime("%Y-%m")
    count,total=db.execute(select(func.count(ProviderCharge.id),func.sum(ProviderCharge.amount_eur)).where(
        ProviderCharge.node_id==item.id,ProviderCharge.organization_id==item.organization_id,ProviderCharge.period==period)).one()
    return {**(admin_node(item) if admin else node(item)),"provider_name":provider.name if provider else None,
        "hardware_inventory":item.hardware_inventory or {},"deployments":[deployment(row) for row in deployments],
        "incidents":[incident(row) for row in incidents],
        "telemetry":None if sample is None else {"observed_at":sample.observed_at.isoformat(),
            "recorded_at":sample.recorded_at.isoformat(),"stale":sample.observed_at<now()-timedelta(minutes=3),"metrics":sample.metrics},
        "agent":{"active_credentials":len([key for key in credentials if key.expires_at>now()]),
            "last_heartbeat_at":item.last_agent_seen_at.isoformat() if item.last_agent_seen_at else None},
        "cost":{"period":period,"confirmed_provider_cost_eur":str(total) if count else None,
            "allocation":"Node-level provider records only; management fees and model allocation are not inferred"}}


def safe_logs(db,item,limit=100):
    rows=db.scalars(select(DeploymentEvent).join(DeploymentJob,DeploymentJob.id==DeploymentEvent.job_id)
        .join(Deployment,Deployment.id==DeploymentJob.deployment_id).where(Deployment.node_id==item.id,
            Deployment.organization_id==item.organization_id).order_by(DeploymentEvent.created_at.desc()).limit(limit))
    return [{"id":str(row.id),"job_id":str(row.job_id),"phase":row.phase,"message":row.message,"created_at":row.created_at.isoformat()} for row in rows]


def audit_history(db,item,limit=100):
    subjects=[str(item.id)]+[str(value) for value in db.scalars(select(Deployment.id).where(
        Deployment.node_id==item.id,Deployment.organization_id==item.organization_id))]
    return [{"id":str(row.id),"action":row.action,"subject_type":row.subject_type,"created_at":row.created_at.isoformat()}
        for row in db.scalars(select(AuditLog).where(AuditLog.subject_id.in_(subjects))
            .order_by(AuditLog.created_at.desc()).limit(limit))]
