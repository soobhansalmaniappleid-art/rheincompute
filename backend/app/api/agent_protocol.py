from uuid import UUID
from fastapi import APIRouter,Depends,HTTPException
from sqlalchemy.orm import Session
from app.agents.schemas import AgentBatch,AgentRegistration
from app.agents import enrollment,ingestion
from app.api.agents import bearer
from fastapi.security import HTTPAuthorizationCredentials
from app.api.schemas import KeyRotationInput
from app.auth.security import get_operation_admin
from app.core.database import get_db
from app.core.models import User

router=APIRouter(tags=["agent protocol"])


def token(auth:HTTPAuthorizationCredentials|None=Depends(bearer)):
    if auth is None or len(auth.credentials)>256:raise HTTPException(401,"Machine bearer credential required")
    return auth.credentials


@router.post("/admin/nodes/{node_id}/agent-enrollments",status_code=201)
def issue_registration(node_id:UUID,data:KeyRotationInput,db:Session=Depends(get_db),actor:User=Depends(get_operation_admin)):
    return enrollment.issue(db,actor,node_id)


@router.post("/agent/enroll",status_code=201)
def register(data:AgentRegistration,raw:str=Depends(token),db:Session=Depends(get_db)):
    return enrollment.exchange(db,raw,data)


@router.post("/agent/telemetry",status_code=202)
@router.post("/agent/heartbeat",status_code=202)
def batch(data:AgentBatch,raw:str=Depends(token),db:Session=Depends(get_db)):
    return ingestion.ingest_batch(db,raw,data)
