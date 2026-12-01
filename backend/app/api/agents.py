from datetime import timedelta
import secrets
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents.schemas import AgentTelemetry
from app.api.schemas import KeyRotationInput
from app.api.serializers import node as serialize_node, deployment as serialize_deployment
from app.audit.service import record
from app.auth.security import get_operation_admin, get_staff, get_user, organization_ids
from app.core.database import get_db
from app.core.models import Deployment, GpuNode, NodeAgentCredential, NodeAgentSample, Provider, User, now
from app.infrastructure.gateway import hash_key

router=APIRouter(tags=["node agents"])
bearer=HTTPBearer(auto_error=False)


def credential(item):
    return {"id":str(item.id),"node_id":str(item.node_id),"created_at":item.created_at.isoformat(),
        "expires_at":item.expires_at.isoformat(),"revoked_at":item.revoked_at.isoformat() if item.revoked_at else None,
        "last_used_at":item.last_used_at.isoformat() if item.last_used_at else None}


@router.get("/admin/nodes/{node_id}/agent-credentials")
def credentials(node_id:UUID,db:Session=Depends(get_db),_:User=Depends(get_staff)):
    return [credential(item) for item in db.scalars(select(NodeAgentCredential).where(
        NodeAgentCredential.node_id==node_id).order_by(NodeAgentCredential.created_at.desc()))]


@router.post("/admin/nodes/{node_id}/agent-credentials",status_code=201)
def enroll(node_id:UUID,data:KeyRotationInput,db:Session=Depends(get_db),actor:User=Depends(get_operation_admin)):
    target=db.scalar(select(GpuNode).where(GpuNode.id==node_id).with_for_update())
    if target is None:
        raise HTTPException(404,"Node not found")
    if target.lifecycle_status=="retired":
        raise HTTPException(409,"Retired nodes cannot enroll agents")
    active=db.scalar(select(NodeAgentCredential.id).where(NodeAgentCredential.node_id==node_id,
        NodeAgentCredential.revoked_at.is_(None),NodeAgentCredential.expires_at>now()))
    if active:
        raise HTTPException(409,"Revoke the existing agent credential before enrolling another")
    raw="rcagent_"+secrets.token_urlsafe(48)
    item=NodeAgentCredential(node_id=node_id,token_hash=hash_key(raw),expires_at=now()+timedelta(days=90))
    db.add(item);db.flush();record(db,actor,"agent.enroll","gpu_node",node_id);db.commit()
    return {**credential(item),"secret":raw}


@router.post("/admin/nodes/{node_id}/agent-credentials/{credential_id}/revoke")
def revoke(node_id:UUID,credential_id:UUID,data:KeyRotationInput,db:Session=Depends(get_db),actor:User=Depends(get_operation_admin)):
    item=db.scalar(select(NodeAgentCredential).where(NodeAgentCredential.id==credential_id,
        NodeAgentCredential.node_id==node_id).with_for_update())
    if item is None:
        raise HTTPException(404,"Agent credential not found")
    item.revoked_at=now();record(db,actor,"agent.revoke","gpu_node",node_id);db.commit()
    return credential(item)


@router.post("/agents/telemetry",status_code=202)
def ingest(data:AgentTelemetry,auth:HTTPAuthorizationCredentials|None=Depends(bearer),db:Session=Depends(get_db)):
    if auth is None or len(auth.credentials)>256:
        raise HTTPException(401,"Agent bearer credential required")
    item=db.scalar(select(NodeAgentCredential).where(NodeAgentCredential.token_hash==hash_key(auth.credentials),
        NodeAgentCredential.revoked_at.is_(None),NodeAgentCredential.expires_at>now()).with_for_update())
    if item is None:
        raise HTTPException(401,"Agent credential is invalid or expired")
    if item.last_used_at and (now()-item.last_used_at).total_seconds()<10:
        raise HTTPException(429,"Agent sample interval is too short",headers={"Retry-After":"10"})
    target=db.scalar(select(GpuNode).where(GpuNode.id==item.node_id).with_for_update())
    if target.lifecycle_status=="retired":
        raise HTTPException(409,"Retired nodes do not accept telemetry")
    previous=db.scalar(select(NodeAgentSample.observed_at).where(NodeAgentSample.node_id==target.id)
        .order_by(NodeAgentSample.observed_at.desc()).limit(1))
    if previous and data.observed_at<=previous:
        raise HTTPException(409,"Agent sample is older than the latest accepted sample")
    db.add(NodeAgentSample(organization_id=target.organization_id,node_id=target.id,observed_at=data.observed_at,
        metrics=data.model_dump(mode="json",exclude={"observed_at"})))
    target.last_agent_seen_at=now()
    if target.lifecycle_status in ("pending","registering","offline"):
        from app.infrastructure.lifecycle import event
        event(db,target,"heartbeat",f"{target.lifecycle_status} → online: authenticated agent contact")
        target.lifecycle_status="online"
    item.last_used_at=now();db.commit()
    return {"accepted":True}


def command_nodes(db,ids=None):
    query=select(GpuNode).order_by(GpuNode.created_at.desc())
    if ids is not None: query=query.where(GpuNode.organization_id.in_(ids))
    result=[]
    for item in db.scalars(query.limit(500)):
        sample=db.scalar(select(NodeAgentSample).where(NodeAgentSample.node_id==item.id,
            NodeAgentSample.organization_id==item.organization_id).order_by(NodeAgentSample.observed_at.desc()).limit(1))
        provider=db.get(Provider,item.provider_id) if item.provider_id else None
        deployments=db.scalars(select(Deployment).where(Deployment.node_id==item.id,Deployment.organization_id==item.organization_id))
        result.append({**serialize_node(item),"provider_name":provider.name if provider else "Customer infrastructure","deployments":[serialize_deployment(row) for row in deployments],
            "telemetry":None if sample is None else {"observed_at":sample.observed_at.isoformat(),
                "stale":(now()-sample.observed_at).total_seconds()>180,"metrics":sample.metrics}})
    return {"nodes":result,"limit":500,"scope":"Registered nodes; agent samples do not prove inference health or provider availability"}


@router.get("/customer/command-center")
def customer_command(db:Session=Depends(get_db),user:User=Depends(get_user)):
    return command_nodes(db,organization_ids(db,user))


@router.get("/admin/command-center")
def admin_command(db:Session=Depends(get_db),_:User=Depends(get_staff)):
    return command_nodes(db)
