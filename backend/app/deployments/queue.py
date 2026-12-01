import re
from fastapi import HTTPException
from sqlalchemy import select

from app.audit.service import record
from app.core.models import Deployment, DeploymentEvent, DeploymentJob, GatewayKey, GpuNode, NodeActionJob, NodeActionEvent, Organization
from app.customers.lifecycle import active_organization
from app.deployments.lifecycle import transition, validate_parameters
from app.infrastructure.gateway import node_secrets


def locked_node(db, node_id, *, require_active=True):
    node = db.get(GpuNode, node_id)
    if node is None:
        raise HTTPException(404, "GPU node not found")
    if require_active:
        active_organization(db, node.organization_id, lock=True)
    else:
        db.scalar(select(Organization).where(Organization.id == node.organization_id).with_for_update())
    return db.scalar(select(GpuNode).where(GpuNode.id == node_id).with_for_update()
                     .execution_options(populate_existing=True))


def require_idle(db, node_id):
    deployment_job = db.scalar(select(DeploymentJob.id).join(Deployment).where(
        Deployment.node_id == node_id, DeploymentJob.status.in_(["queued", "running"])))
    action_job = db.scalar(select(NodeActionJob.id).where(NodeActionJob.node_id == node_id,
        NodeActionJob.status.in_(["queued", "running"])))
    if deployment_job or action_job:
        raise HTTPException(409, "Node already has an active infrastructure job")


def enqueue_deployment(db, actor, deployment_id, data, *, retry_of=None):
    if not data.confirm:
        raise HTTPException(422, "Administrator confirmation is required")
    if data.request_id:
        previous = db.scalar(select(DeploymentJob).where(DeploymentJob.idempotency_key == data.request_id))
        if previous:
            if previous.deployment_id != deployment_id or previous.requested_by != actor.id:
                raise HTTPException(409, "Request ID belongs to another operation")
            return previous
    target = db.get(Deployment, deployment_id)
    if target is None:
        raise HTTPException(404, "Deployment not found")
    node = locked_node(db, target.node_id)
    if node.lifecycle_status in ("maintenance","retired","failed"):
        raise HTTPException(409,"Node lifecycle blocks new deployment jobs")
    db.refresh(target)
    if data.request_id:
        previous = db.scalar(select(DeploymentJob).where(DeploymentJob.idempotency_key == data.request_id))
        if previous:
            return previous
    if target.status not in ("pending", "failed", "stopped", "degraded", "planned", "verification_required"):
        raise HTTPException(409, "Deployment state does not permit deployment; use restart for a running service")
    if not all((node.private_address, node.api_domain, node.ssh_user)):
        raise HTTPException(409, "Private access and API domain must be configured")
    validate_parameters(db, node, target)
    secrets = node_secrets(node.id)
    expected = {"MODEL_ID": target.model_id, "GPU_NODE_DOMAIN": node.api_domain, "WIREGUARD_IP": node.private_address}
    if any(secrets.get(key) != value for key, value in expected.items()):
        raise HTTPException(409, "Deployment identity does not match the reviewed node configuration")
    images = ["VLLM_IMAGE", "LITELLM_IMAGE", "DCGM_IMAGE", "NODE_EXPORTER_IMAGE"]
    required = ["LITELLM_MASTER_KEY", "LITELLM_SALT_KEY", "VLLM_INTERNAL_KEY", "GRAFANA_ADMIN_PASSWORD"]
    if secrets.get("ENABLE_MONITORING", "false").lower() == "true":
        images += ["DCGM_IMAGE", "NODE_EXPORTER_IMAGE"]
        required += ["GRAFANA_ADMIN_PASSWORD"]
    for name in [*images, *required]:
        if not secrets.get(name) or "replace-with" in secrets[name]:
            raise HTTPException(409, f"{name} must be configured")
    for name in images:
        if not re.search(r"@sha256:[0-9a-f]{64}$", secrets[name]):
            raise HTTPException(409, f"{name} must use a reviewed immutable image digest")
    other = db.scalar(select(Deployment.id).where(Deployment.node_id == node.id, Deployment.id != target.id,
        Deployment.status.in_(["provisioning", "preparing", "deploying", "health_check", "running", "stopping", "degraded", "queued"])))
    if other:
        raise HTTPException(409, "Another deployment occupies this dedicated node")
    old_key = db.scalar(select(GatewayKey.id).join(Deployment, GatewayKey.deployment_id == Deployment.id).where(
        Deployment.node_id == node.id, Deployment.id != target.id, GatewayKey.revoked_at.is_(None)))
    if old_key:
        raise HTTPException(409, "Revoke the previous deployment's keys before replacing its model")
    require_idle(db, node.id)
    if retry_of and (retry_of.status != "failed" or retry_of.attempt >= 3):
        raise HTTPException(409, "Only failed jobs with fewer than three attempts can be retried")
    if retry_of and db.scalar(select(DeploymentJob.id).where(DeploymentJob.retry_of_id == retry_of.id)):
        raise HTTPException(409, "This job has already been retried; use its latest attempt")
    job = DeploymentJob(deployment_id=target.id, requested_by=actor.id,
                        idempotency_key=data.request_id, retry_of_id=retry_of.id if retry_of else None,
                        attempt=retry_of.attempt + 1 if retry_of else 1)
    db.add(job)
    db.flush()
    transition(db, target, "pending", "Deployment queued by administrator", job_id=job.id)
    db.add(DeploymentEvent(job_id=job.id, phase="waiting", message="Deployment queued by administrator"))
    record(db, actor, "deployment.retry" if retry_of else "deployment.start", "deployment", target.id)
    db.commit()
    return job


def enqueue_action(db, actor, node_id, action, *, deployment_id=None, retry_of=None):
    node = locked_node(db, node_id, require_active=action != "stop_inference")
    if node.lifecycle_status=="retired" or (action!="stop_inference" and node.lifecycle_status in ("maintenance","failed")):
        raise HTTPException(409,"Node lifecycle blocks this infrastructure action")
    allowed = {"stop_inference": ("running", "offline"), "restart_inference": ("running", "stopped", "offline"),
               "prepare_host": ("provisioning", "stopped")}
    if action not in allowed or node.status not in allowed[action] or not all((node.private_address, node.ssh_user)):
        raise HTTPException(409, "Node state or private access does not permit this action")
    if action == "prepare_host":
        from app.infrastructure.preparation import load_config
        load_config(node.id)
    else:
        node_secrets(node.id)
    require_idle(db, node.id)
    targets = list(db.scalars(select(Deployment).where(Deployment.node_id == node.id,
        Deployment.status.in_(["running", "stopped", "degraded", "failed"]))))
    if deployment_id and deployment_id not in [target.id for target in targets]:
        raise HTTPException(409, "Deployment state does not permit this control action")
    if action == "prepare_host":
        attempted = db.scalar(select(DeploymentJob.id).join(Deployment).where(Deployment.node_id == node.id).limit(1))
        if attempted or any(target.status not in ("pending", "failed") for target in targets):
            raise HTTPException(409, "Host preparation is restricted to nodes without attempted inference deployments")
        targets = list(db.scalars(select(Deployment).where(Deployment.node_id == node.id, Deployment.status.in_(["pending","failed"]))))
    if action == "restart_inference":
        for target in targets:
            validate_parameters(db, node, target)
    if retry_of and (retry_of.status != "failed" or retry_of.attempt >= 3 or db.scalar(
            select(NodeActionJob.id).where(NodeActionJob.retry_of_id == retry_of.id))):
        raise HTTPException(409, "Retry the latest failed job, with a maximum of three attempts")
    job = NodeActionJob(node_id=node.id, requested_by=actor.id, action=action,
                        retry_of_id=retry_of.id if retry_of else None, attempt=retry_of.attempt + 1 if retry_of else 1)
    db.add(job)
    db.flush()
    db.add(NodeActionEvent(job_id=job.id, phase="waiting", message="Administrator confirmed infrastructure action"))
    for target in targets:
        transition(db, target, "provisioning" if action == "prepare_host" else "stopping" if action == "stop_inference" else "preparing",
                   "Administrator confirmed service action", action_job_id=job.id)
    record(db, actor, f"node.{action}", "gpu_node", node.id)
    db.commit()
    return job
