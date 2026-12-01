from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import literal, select, union_all
from sqlalchemy.orm import Session as DbSession

from app.api.pagination import ListParams, rows
from app.api.schemas import DeploymentInput, KeyRotationInput, ModelSpecInput, StartDeploymentInput
from app.api.serializers import deployment, deployment_job, node_action_job
from app.audit.service import record
from app.auth.security import get_operation_admin, get_staff
from app.core.database import get_db
from app.core.models import Deployment, DeploymentEvent, DeploymentJob, DeploymentTransition, GpuNode, ModelSpec, NodeActionEvent, NodeActionJob, User
from app.customers.lifecycle import active_organization
from app.deployments.lifecycle import transition, validate_parameters
from app.deployments.queue import enqueue_action, enqueue_deployment

router = APIRouter(tags=["deployments"])


def model_record(item):
    return {"id": str(item.id), "name": item.name, "repository_id": item.repository_id,
            "revision": item.revision, "license_reference": item.license_reference,
            "max_context_length": item.max_context_length, "enabled": item.enabled}


@router.get("/admin/models")
def models(params: ListParams = Depends(), db: DbSession = Depends(get_db), _: User = Depends(get_staff)):
    return [model_record(item) for item in rows(db, ModelSpec, params, fields=("name", "repository_id"))]


@router.post("/admin/models", status_code=201)
def register_model(data: ModelSpecInput, db: DbSession = Depends(get_db), actor: User = Depends(get_operation_admin)):
    if db.scalar(select(ModelSpec.id).where(ModelSpec.repository_id == data.repository_id, ModelSpec.revision == data.revision)):
        raise HTTPException(409, "Model repository revision is already registered")
    item = ModelSpec(**data.model_dump())
    db.add(item); db.flush()
    record(db, actor, "model.register", "model", item.id)
    db.commit()
    return model_record(item)


@router.get("/admin/deployments")
def deployments(params: ListParams = Depends(), db: DbSession = Depends(get_db), _: User = Depends(get_staff)):
    return [deployment(item) for item in rows(db, Deployment, params, fields=("model_id", "served_name"))]


@router.post("/admin/deployments", status_code=201)
def create_deployment(data: DeploymentInput, db: DbSession = Depends(get_db), actor: User = Depends(get_operation_admin)):
    active_organization(db, data.organization_id, lock=True)
    node = db.scalar(select(GpuNode).where(GpuNode.id == data.node_id).with_for_update())
    if node is None or node.organization_id != data.organization_id:
        raise HTTPException(422, "Node does not belong to customer")
    validate_parameters(db, node, data)
    item = Deployment(**data.model_dump(), status="pending")
    db.add(item); db.flush()
    transition(db, item, "pending", "Model deployment planned")
    record(db, actor, "deployment.plan", "deployment", item.id)
    db.commit()
    return deployment(item)


@router.post("/admin/deployments/{deployment_id}/deploy", status_code=202)
@router.post("/admin/deployments/{deployment_id}/start", status_code=202, include_in_schema=False)
def deploy(deployment_id: UUID, data: StartDeploymentInput, db: DbSession = Depends(get_db), actor: User = Depends(get_operation_admin)):
    return deployment_job(enqueue_deployment(db, actor, deployment_id, data))


def service_action(db, actor, deployment_id, action):
    target = db.get(Deployment, deployment_id)
    if target is None:
        raise HTTPException(404, "Deployment not found")
    return node_action_job(enqueue_action(db, actor, target.node_id, action, deployment_id=target.id))


@router.post("/admin/deployments/{deployment_id}/restart", status_code=202)
def restart(deployment_id: UUID, data: KeyRotationInput, db: DbSession = Depends(get_db), actor: User = Depends(get_operation_admin)):
    return service_action(db, actor, deployment_id, "restart_inference")


@router.post("/admin/deployments/{deployment_id}/stop", status_code=202)
def stop(deployment_id: UUID, data: KeyRotationInput, db: DbSession = Depends(get_db), actor: User = Depends(get_operation_admin)):
    return service_action(db, actor, deployment_id, "stop_inference")


@router.get("/admin/deployment-jobs")
def deployment_jobs(params: ListParams = Depends(), db: DbSession = Depends(get_db), _: User = Depends(get_staff)):
    return [deployment_job(item) for item in rows(db, DeploymentJob, params)]


@router.get("/admin/jobs")
def jobs(params: ListParams = Depends(), db: DbSession = Depends(get_db), _: User = Depends(get_staff)):
    if params.sort_by not in ("created_at", "status"):
        raise HTTPException(422, "Jobs can be sorted by creation time or status")
    combined = union_all(
        select(DeploymentJob.id, DeploymentJob.created_at, DeploymentJob.status,
               DeploymentJob.phase.label("label"), literal("deployment").label("resource")),
        select(NodeActionJob.id, NodeActionJob.created_at, NodeActionJob.status,
               NodeActionJob.action.label("label"), literal("node_action").label("resource"))).subquery()
    query = select(combined)
    if params.status_filter:
        query = query.where(combined.c.status == params.status_filter)
    if params.q:
        query = query.where(combined.c.label.contains(params.q, autoescape=True))
    order = getattr(combined.c, params.sort_by)
    result = db.execute(query.order_by(order.desc() if params.descending else order.asc(),
        combined.c.id).offset(params.offset).limit(params.limit)).mappings()
    return [{**(deployment_job(db.get(DeploymentJob, row["id"])) if row["resource"] == "deployment"
              else node_action_job(db.get(NodeActionJob, row["id"]))), "resource_type": row["resource"]} for row in result]


@router.post("/admin/jobs/{job_id}/retry", status_code=202)
def retry_job(job_id: UUID, data: StartDeploymentInput, db: DbSession = Depends(get_db), actor: User = Depends(get_operation_admin)):
    if not data.confirm:
        raise HTTPException(422, "Administrator confirmation is required")
    item = db.get(DeploymentJob, job_id)
    if item:
        return deployment_job(enqueue_deployment(db, actor, item.deployment_id, data, retry_of=item))
    action = db.get(NodeActionJob, job_id)
    if action is None:
        raise HTTPException(404, "Job not found")
    return node_action_job(enqueue_action(db, actor, action.node_id, action.action, retry_of=action))


@router.get("/admin/jobs/{job_id}/events")
@router.get("/admin/deployment-jobs/{job_id}/events", include_in_schema=False)
def job_events(job_id: UUID, db: DbSession = Depends(get_db), _: User = Depends(get_staff)):
    model = DeploymentEvent if db.get(DeploymentJob, job_id) else NodeActionEvent
    if model is NodeActionEvent and db.get(NodeActionJob, job_id) is None:
        raise HTTPException(404, "Job not found")
    return [{"id": str(item.id), "job_id": str(item.job_id), "phase": item.phase,
             "message": item.message, "created_at": item.created_at.isoformat()} for item in db.scalars(
                 select(model).where(model.job_id == job_id).order_by(model.created_at, model.id))]


@router.get("/admin/deployments/{deployment_id}/transitions")
def transitions(deployment_id: UUID, db: DbSession = Depends(get_db), _: User = Depends(get_staff)):
    if db.get(Deployment, deployment_id) is None:
        raise HTTPException(404, "Deployment not found")
    return [{"id": str(row.id), "previous_state": row.previous_state, "state": row.state,
             "detail": row.detail, "created_at": row.created_at.isoformat()} for row in db.scalars(
                 select(DeploymentTransition).where(DeploymentTransition.deployment_id == deployment_id)
                 .order_by(DeploymentTransition.created_at, DeploymentTransition.id))]
