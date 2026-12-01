from datetime import timedelta
import hashlib,hmac,secrets
from fastapi import HTTPException
from sqlalchemy import select
from app.audit.service import record
from app.core.models import GpuNode,NodeAgentCredential,NodeEnrollmentToken,now
from app.infrastructure.gateway import hash_key
from app.infrastructure.lifecycle import event


def issue(db,actor,node_id):
    target=db.scalar(select(GpuNode).where(GpuNode.id==node_id).with_for_update())
    if target is None:raise HTTPException(404,"Node not found")
    if target.lifecycle_status=="retired":raise HTTPException(409,"Retired nodes cannot enroll agents")
    for previous in db.scalars(select(NodeEnrollmentToken).where(NodeEnrollmentToken.node_id==node_id,
            NodeEnrollmentToken.consumed_at.is_(None),NodeEnrollmentToken.expires_at>now())):
        previous.expires_at=now()
    raw="rcenroll_"+secrets.token_urlsafe(48)
    item=NodeEnrollmentToken(node_id=node_id,token_hash=hash_key(raw),expires_at=now()+timedelta(minutes=10))
    db.add(item);db.flush();record(db,actor,"agent.registration.issue","gpu_node",node_id);db.commit()
    return {"id":str(item.id),"secret":raw,"expires_at":item.expires_at.isoformat(),"node_id":str(node_id)}


def exchange(db,raw,data):
    target_id=db.scalar(select(NodeEnrollmentToken.node_id).where(NodeEnrollmentToken.token_hash==hash_key(raw)))
    if target_id is None:raise HTTPException(401,"Registration token is invalid or expired")
    target=db.scalar(select(GpuNode).where(GpuNode.id==target_id).with_for_update())
    item=db.scalar(select(NodeEnrollmentToken).where(NodeEnrollmentToken.token_hash==hash_key(raw)).with_for_update())
    if item.expires_at<=now() or target.lifecycle_status=="retired":
        raise HTTPException(401,"Registration token is invalid or expired")
    # Deterministic for one registration attempt: retries after a lost response
    # do not create another credential or extend its validity. No raw secret is stored.
    secret="rcagent_"+hmac.new(raw.encode(),f"rhein-agent-v1:{data.registration_id}".encode(),hashlib.sha256).hexdigest()
    if item.consumed_at:
        credential=db.get(NodeAgentCredential,item.credential_id)
        if item.registration_id!=data.registration_id or credential is None or credential.revoked_at or credential.expires_at<=now():
            raise HTTPException(409,"Registration was already consumed; request a new enrollment")
    else:
        active=db.scalar(select(NodeAgentCredential.id).where(NodeAgentCredential.node_id==target_id,
            NodeAgentCredential.revoked_at.is_(None),NodeAgentCredential.expires_at>now()))
        if active:raise HTTPException(409,"Revoke the existing agent credential before registering a replacement")
        credential=NodeAgentCredential(node_id=target_id,token_hash=hash_key(secret),expires_at=now()+timedelta(days=90))
        db.add(credential);db.flush()
        item.consumed_at=now();item.registration_id=data.registration_id;item.credential_id=credential.id
        if target.lifecycle_status=="pending":target.lifecycle_status="registering"
        target.hardware_inventory={**(target.hardware_inventory or {}),"agent_version":data.agent_version}
        event(db,target,"agent_registered","Short-lived registration exchanged for a node-scoped credential")
    db.commit()
    return {"node_id":str(target_id),"credential_id":str(credential.id),"secret":secret,"expires_at":credential.expires_at.isoformat()}
