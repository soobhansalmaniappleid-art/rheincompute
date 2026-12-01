"""Administrative lifecycle is separate from inference service state."""
from datetime import timedelta
from fastapi import HTTPException
from sqlalchemy import select

from app.audit.service import record
from app.core.models import Deployment, GpuNode, NodeAgentCredential, NodeEvent, now


def event(db,node,kind,message,actor=None):
    db.add(NodeEvent(organization_id=node.organization_id,node_id=node.id,
        actor_id=actor.id if actor else None,kind=kind,message=message))


def state(node):
    if node.lifecycle_status=="online" and (node.last_agent_seen_at is None or node.last_agent_seen_at<now()-timedelta(minutes=3)):
        return "offline"
    return node.lifecycle_status


def update(db,actor,node_id,data):
    from app.deployments.queue import locked_node,require_idle
    node=locked_node(db,node_id,require_active=False)
    require_idle(db,node.id)
    if node.lifecycle_status=="retired":
        raise HTTPException(409,"Retired nodes are immutable; register a new inventory record")
    if data.state==node.lifecycle_status:
        raise HTTPException(409,"Node is already in this lifecycle state")
    if data.state=="online" and (node.last_agent_seen_at is None or node.last_agent_seen_at<now()-timedelta(minutes=3)):
        raise HTTPException(409,"Online state requires a recent authenticated agent heartbeat")
    if data.state=="retired":
        active=db.scalar(select(Deployment.id).where(Deployment.node_id==node.id,
            Deployment.status.not_in(["pending","planned","stopped","failed"])).limit(1))
        credential=db.scalar(select(NodeAgentCredential.id).where(NodeAgentCredential.node_id==node.id,
            NodeAgentCredential.revoked_at.is_(None),NodeAgentCredential.expires_at>now()).limit(1))
        if active or credential or node.status not in ("provisioning","stopped","ready"):
            raise HTTPException(409,"Stop and verify deployments and revoke agent credentials before retiring inventory")
    previous=node.lifecycle_status
    node.lifecycle_status=data.state
    event(db,node,"lifecycle",f"{previous} → {data.state}: {data.reason}",actor)
    record(db,actor,"node.lifecycle","gpu_node",node.id)
    db.commit()
    return node
