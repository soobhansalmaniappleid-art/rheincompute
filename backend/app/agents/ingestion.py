from datetime import timedelta
from fastapi import HTTPException
from sqlalchemy import select
from app.core.models import GpuNode,NodeAgentCredential,NodeAgentSample,now
from app.infrastructure.gateway import hash_key
from app.infrastructure.lifecycle import event


def ingest_batch(db,raw,data):
    credential=db.scalar(select(NodeAgentCredential).where(NodeAgentCredential.token_hash==hash_key(raw),
        NodeAgentCredential.revoked_at.is_(None),NodeAgentCredential.expires_at>now()).with_for_update())
    if credential is None:raise HTTPException(401,"Agent credential is invalid or expired")
    if credential.last_used_at and credential.last_used_at>now()-timedelta(seconds=10):
        raise HTTPException(429,"Agent sample interval is too short",headers={"Retry-After":"10"})
    target=db.scalar(select(GpuNode).where(GpuNode.id==credential.node_id).with_for_update())
    if target.lifecycle_status=="retired":raise HTTPException(409,"Retired nodes do not accept telemetry")
    sample_ids={sample.sample_id for sample in data.samples}
    existing={row.sample_id:row for row in db.scalars(select(NodeAgentSample).where(NodeAgentSample.node_id==target.id,
        NodeAgentSample.sample_id.in_(sample_ids)))} if sample_ids else {}
    accepted=[]
    for sample in data.samples:
        metrics=sample.model_dump(mode="json",exclude={"observed_at","sample_id"})
        previous=existing.get(sample.sample_id)
        if previous is not None and (previous.observed_at!=sample.observed_at or previous.metrics!=metrics):
            raise HTTPException(409,"Sample ID already belongs to different observed data")
        if previous is None:
            row=NodeAgentSample(node_id=target.id,organization_id=target.organization_id,sample_id=sample.sample_id,
                observed_at=sample.observed_at,metrics=metrics)
            db.add(row);existing[sample.sample_id]=row
        accepted.append(str(sample.sample_id))
    previous_inventory=target.hardware_inventory or {}
    previous_dropped=previous_inventory.get("dropped_samples",0) if previous_inventory.get("credential_id")==str(credential.id) else 0
    if data.dropped_samples>previous_dropped:
        event(db,target,"telemetry_loss",f"Agent reported {data.dropped_samples} discarded samples after retention or buffer limits")
    target.hardware_inventory={**data.inventory.model_dump(),"agent_version":data.agent_version,
        "reported_at":now().isoformat(),"credential_id":str(credential.id),"dropped_samples":data.dropped_samples}
    target.last_agent_seen_at=now()
    if target.lifecycle_status in ("pending","registering","offline"):
        event(db,target,"heartbeat",f"{target.lifecycle_status} → online: authenticated agent contact")
        target.lifecycle_status="online"
    credential.last_used_at=now();db.commit()
    return {"accepted_sample_ids":accepted,"heartbeat_accepted":True}
