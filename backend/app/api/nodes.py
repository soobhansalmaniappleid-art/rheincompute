from datetime import timedelta
from uuid import UUID
from fastapi import APIRouter,Depends,Query,Request,HTTPException
from sqlalchemy import select,or_,and_
from sqlalchemy.orm import Session

from app.api.pagination import ListParams,rows
from app.api.schemas import NodeLifecycleInput
from app.api.serializers import node,admin_node
from app.auth.security import get_user,get_staff,get_operation_admin,organization_ids
from app.core.database import get_db
from app.core.models import GpuNode,NodeEvent,NodeAgentSample,User,now
from app.infrastructure import details,lifecycle

router=APIRouter(tags=["infrastructure registry"])


def node_reader(request:Request,user:User=Depends(get_user)):
    if request.url.path.startswith("/api/v1/admin/") and user.system_role not in ("admin","super_admin","operator"):
        raise HTTPException(403,"Staff access is required")
    return user


def list_nodes(db,params,ids=None,organization_id=None,provider_id=None,state_filter=None):
    conditions=[]
    if ids is not None:conditions.append(GpuNode.organization_id.in_(ids))
    if organization_id:conditions.append(GpuNode.organization_id==organization_id)
    if provider_id:conditions.append(GpuNode.provider_id==provider_id)
    if state_filter=="offline":conditions.append(or_(GpuNode.lifecycle_status=="offline",and_(
        GpuNode.lifecycle_status=="online",or_(GpuNode.last_agent_seen_at.is_(None),GpuNode.last_agent_seen_at<now()-timedelta(minutes=3)))))
    elif state_filter=="online":conditions.extend([GpuNode.lifecycle_status=="online",GpuNode.last_agent_seen_at>=now()-timedelta(minutes=3)])
    elif state_filter:conditions.append(GpuNode.lifecycle_status==state_filter)
    return rows(db,GpuNode,params,fields=("name","gpu_model","region","ownership_type"),extra=conditions)


@router.get("/customer/nodes")
def customer_nodes(params:ListParams=Depends(),organization_id:UUID|None=None,provider_id:UUID|None=None,
                   state_filter:str|None=Query(None,max_length=24),db:Session=Depends(get_db),user:User=Depends(get_user)):
    return [node(item) for item in list_nodes(db,params,organization_ids(db,user),organization_id,provider_id,state_filter)]


@router.get("/admin/infrastructure/nodes")
def admin_nodes(params:ListParams=Depends(),organization_id:UUID|None=None,provider_id:UUID|None=None,
                state_filter:str|None=Query(None,max_length=24),db:Session=Depends(get_db),_:User=Depends(get_staff)):
    return [admin_node(item) for item in list_nodes(db,params,None,organization_id,provider_id,state_filter)]


@router.get("/customer/nodes/{node_id}")
def customer_detail(node_id:UUID,db:Session=Depends(get_db),user:User=Depends(get_user)):
    return details.detail(db,details.owned_node(db,node_id,user))


@router.get("/admin/nodes/{node_id}")
def admin_detail(node_id:UUID,db:Session=Depends(get_db),user:User=Depends(get_staff)):
    return details.detail(db,details.owned_node(db,node_id,user,admin=True),admin=True)


@router.post("/admin/nodes/{node_id}/lifecycle")
def node_lifecycle(node_id:UUID,data:NodeLifecycleInput,db:Session=Depends(get_db),user:User=Depends(get_operation_admin)):
    return admin_node(lifecycle.update(db,user,node_id,data))


def history(db,item,params):
    return [{"id":str(row.id),"kind":row.kind,"message":row.message,"created_at":row.created_at.isoformat()}
        for row in rows(db,NodeEvent,params,fields=("kind","message"),extra=(NodeEvent.node_id==item.id,NodeEvent.organization_id==item.organization_id))]


@router.get("/customer/nodes/{node_id}/events")
@router.get("/admin/nodes/{node_id}/events")
def node_events(node_id:UUID,params:ListParams=Depends(),db:Session=Depends(get_db),user:User=Depends(node_reader)):
    return history(db,details.owned_node(db,node_id,user,admin=user.system_role in ("admin","super_admin","operator")),params)


@router.get("/customer/nodes/{node_id}/metrics")
@router.get("/admin/nodes/{node_id}/metrics")
def metrics(node_id:UUID,hours:int=Query(24,ge=1,le=168),limit:int=Query(500,ge=1,le=1000),db:Session=Depends(get_db),user:User=Depends(node_reader)):
    item=details.owned_node(db,node_id,user,admin=user.system_role in ("admin","super_admin","operator"))
    samples=list(db.scalars(select(NodeAgentSample).where(NodeAgentSample.node_id==item.id,
        NodeAgentSample.organization_id==item.organization_id,NodeAgentSample.observed_at>=now()-timedelta(hours=hours))
        .order_by(NodeAgentSample.observed_at.desc()).limit(limit+1)))
    return {"hours":hours,"limit":limit,"truncated":len(samples)>limit,"source":"node_agent",
        "samples":[{"observed_at":row.observed_at.isoformat(),"metrics":row.metrics} for row in reversed(samples[:limit])]}


@router.get("/customer/nodes/{node_id}/logs")
@router.get("/admin/nodes/{node_id}/logs")
def logs(node_id:UUID,db:Session=Depends(get_db),user:User=Depends(node_reader)):
    return details.safe_logs(db,details.owned_node(db,node_id,user,admin=user.system_role in ("admin","super_admin","operator")))


@router.get("/customer/nodes/{node_id}/audit")
@router.get("/admin/nodes/{node_id}/audit")
def audits(node_id:UUID,db:Session=Depends(get_db),user:User=Depends(node_reader)):
    return details.audit_history(db,details.owned_node(db,node_id,user,admin=user.system_role in ("admin","super_admin","operator")))
