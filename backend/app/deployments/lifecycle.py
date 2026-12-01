from fastapi import HTTPException

from app.core.models import DeploymentTransition

STATES = {"pending", "provisioning", "preparing", "deploying", "health_check", "running",
          "stopping", "stopped", "failed", "degraded"}


def transition(db, deployment, state, detail, *, job_id=None, action_job_id=None):
    if state not in STATES:
        raise ValueError("Unknown deployment state")
    previous = deployment.status
    deployment.status = state
    db.add(DeploymentTransition(organization_id=deployment.organization_id, deployment_id=deployment.id,
        previous_state=previous, state=state, detail=detail[:500],
        job_id=job_id, action_job_id=action_job_id))


def validate_parameters(db, node, data):
    if data.tensor_parallel_size > data.gpu_device_count or data.gpu_device_count > node.gpu_count:
        raise HTTPException(422, "Tensor parallelism and GPU allocation exceed registered capacity")
    if data.served_name != "customer-model":
        raise HTTPException(422, "This dedicated gateway currently requires the customer-model alias")
    if data.model_spec_id:
        from app.core.models import ModelSpec
        model = db.get(ModelSpec, data.model_spec_id)
        if model is None or not model.enabled or model.repository_id != data.model_id:
            raise HTTPException(422, "Selected model does not match an enabled reviewed model")
        if data.max_model_len > model.max_context_length or data.model_revision != model.revision:
            raise HTTPException(422, "Model revision or context exceeds the reviewed model configuration")
