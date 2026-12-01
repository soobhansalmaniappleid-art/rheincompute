"""GPU classes offered per project, and which ones a real deployment has proven."""
import re

from sqlalchemy import func, select

from app.core.models import Deployment, DeploymentTransition, GpuNode

# Word boundaries keep "L4" from matching "L40S" in free-text node GPU models.
GPU_CLASSES = {
    "l4": re.compile(r"\bL4\b", re.I),
    "l40s": re.compile(r"\bL40S\b", re.I),
    "a100": re.compile(r"\bA100\b", re.I),
    "h100": re.compile(r"\bH100\b", re.I),
    "h200": re.compile(r"\bH200\b", re.I),
}


def class_of(gpu_model):
    return next((key for key, pattern in GPU_CLASSES.items() if pattern.search(gpu_model or "")), None)


def verified_classes(db):
    """First month a deployment job on each class passed live inference and HTTPS checks.

    Only worker-recorded deployment-job transitions to `running` count; those are written
    after the end-to-end checks succeed. Manual edits and service restarts are not evidence.
    """
    rows = db.execute(select(GpuNode.gpu_model, func.min(DeploymentTransition.created_at))
        .join(Deployment, Deployment.node_id == GpuNode.id)
        .join(DeploymentTransition, DeploymentTransition.deployment_id == Deployment.id)
        .where(DeploymentTransition.state == "running", DeploymentTransition.job_id.is_not(None))
        .group_by(GpuNode.gpu_model))
    first = {}
    for gpu_model, verified_at in rows:
        key = class_of(gpu_model)
        if key and (key not in first or verified_at < first[key]):
            first[key] = verified_at
    return [{"key": key, "verified_since": first[key].strftime("%Y-%m")} for key in GPU_CLASSES if key in first]
