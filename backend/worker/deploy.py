import logging
import json
import os
import subprocess
import tempfile
import time
from app.notifications.alerts import alert_staff
from datetime import timedelta
from pathlib import Path
import httpx

from sqlalchemy import select

from app.core.database import SessionLocal
from app.core.models import Deployment, DeploymentEvent, DeploymentJob, GpuNode, Organization, now
from app.infrastructure.gateway import gateway_request, node_secrets, SECRET_ROOT
from app.deployments.lifecycle import transition
from worker.events import persist_task_events

logger = logging.getLogger("rheincompute.deploy")
PLAYBOOK = Path("/infra/ansible/playbooks/deploy-gpu-node.yml")
SSH_KEY = Path(os.environ.get("ANSIBLE_SSH_PRIVATE_KEY_FILE", "/run/rheincompute/ssh/id_ed25519"))
KNOWN_HOSTS = Path(os.environ.get("ANSIBLE_SSH_KNOWN_HOSTS_FILE", "/run/rheincompute/ssh/known_hosts"))


def claim_job():
    with SessionLocal() as db:
        item = db.scalar(select(DeploymentJob).where(DeploymentJob.status == "queued")
                         .order_by(DeploymentJob.created_at).with_for_update(skip_locked=True))
        if item is None:
            return None
        item.status = "running"
        item.phase = "preflight"
        item.started_at = now()
        deployment = db.get(Deployment, item.deployment_id)
        if db.get(Organization, deployment.organization_id).status != "active":
            item.status, item.phase, item.error = "failed", "failed", "Customer is not active"
            item.finished_at = now()
            transition(db, deployment, "failed", item.error, job_id=item.id)
            db.add(DeploymentEvent(job_id=item.id, phase="failed", message=item.error))
            db.commit()
            return None
        transition(db, deployment, "preparing", "Worker claimed deployment", job_id=item.id)
        db.add(DeploymentEvent(job_id=item.id, phase="preflight", message="Worker claimed deployment job"))
        db.commit()
        return item.id


def set_phase(job_id, phase):
    with SessionLocal() as db:
        item = db.get(DeploymentJob, job_id)
        item.phase = phase
        state = {"deploying over private SSH": "deploying", "verifying model gateway": "health_check"}.get(phase)
        if state:
            transition(db, db.get(Deployment, item.deployment_id), state, phase, job_id=job_id)
        db.add(DeploymentEvent(job_id=job_id, phase=phase, message="Deployment phase started"))
        db.commit()


def finish(job_id, successful, message=None):
    with SessionLocal() as db:
        item = db.get(DeploymentJob, job_id)
        deployment = db.get(Deployment, item.deployment_id)
        node = db.get(GpuNode, deployment.node_id)
        item.status = "succeeded" if successful else "failed"
        item.phase = "complete" if successful else "failed"
        item.error = message
        item.finished_at = now()
        transition(db, deployment, "running" if successful else "failed",
                   "Live inference and HTTPS checks passed" if successful else (message or "Deployment failed"), job_id=job_id)
        db.add(DeploymentEvent(job_id=job_id, phase=item.phase,
                               message="Live inference and HTTPS checks passed" if successful else (message or "Deployment failed")))
        if not successful:
            alert_staff(db, f"Deployment failed on {node.name}", message or "Deployment failed", "/deployments")
        if successful:
            node.status = "running"
            node.last_seen_at = now()
            if node.last_usage_sync_at is None:
                node.last_usage_sync_at = now()
            node.api_base_url = f"https://{node.api_domain}/v1"
        db.commit()


def run_job(job_id):
    with SessionLocal() as db:
        job = db.get(DeploymentJob, job_id)
        deployment = db.get(Deployment, job.deployment_id)
        node = db.get(GpuNode, deployment.node_id)
        private_address, ssh_user, domain, node_id = node.private_address, node.ssh_user, node.api_domain, node.id

    if not PLAYBOOK.is_file() or not SSH_KEY.is_file() or not KNOWN_HOSTS.is_file():
        finish(job_id, False, "Deployment playbook or SSH credentials are missing")
        return
    secrets = node_secrets(node_id)
    if secrets.get("MODEL_ID") != deployment.model_id or secrets.get("GPU_NODE_DOMAIN") != domain or secrets.get("WIREGUARD_IP") != private_address:
        finish(job_id, False, "Node secrets no longer match the deployment")
        return
    inventory = f"[gpu_nodes]\ncustomer_node ansible_host={private_address} ansible_user={ssh_user}\n"
    with tempfile.TemporaryDirectory(prefix="rhein-deploy-") as temporary:
        path = Path(temporary) / "inventory.ini"
        path.write_text(inventory)
        path.chmod(0o600)
        variables = Path(temporary) / "deployment.json"
        variables.write_text(json.dumps({
            "gpu_node_env_file": str(SECRET_ROOT / (str(node_id) + ".env")), "wireguard_ip": private_address,
            "monitoring_enabled": secrets.get("ENABLE_MONITORING", "false").lower() == "true",
            "deployment_env_overrides": {
                "MAX_MODEL_LEN": str(deployment.max_model_len),
                "TENSOR_PARALLEL_SIZE": str(deployment.tensor_parallel_size),
                "GPU_MEMORY_UTILIZATION": str(deployment.gpu_memory_utilization),
                "GPU_DEVICE_COUNT": str(deployment.gpu_device_count),
                "MODEL_REVISION": deployment.model_revision or "",
            }}))
        variables.chmod(0o600)
        set_phase(job_id, "deploying over private SSH")
        events = Path(temporary) / "events.jsonl"
        events.touch(mode=0o600)
        command = ["ansible-playbook", "-i", str(path), str(PLAYBOOK), "--private-key", str(SSH_KEY),
                   "--ssh-common-args", f"-o StrictHostKeyChecking=yes -o UserKnownHostsFile={KNOWN_HOSTS}",
                   "--extra-vars", "@" + str(variables)]
        try:
            result = subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3600, check=False,
                                    env={**os.environ, "ANSIBLE_HOST_KEY_CHECKING": "True", "ANSIBLE_CONFIG": str(PLAYBOOK.parent.parent / "ansible.cfg"),
                                         "RHEINCOMPUTE_JOB_EVENTS_FILE": str(events)})
        except subprocess.TimeoutExpired:
            finish(job_id, False, "Deployment exceeded the one-hour operation window; inspect the GPU node")
            return
        finally:
            persist_task_events(events, job_id, session_factory=SessionLocal)
        if result.returncode != 0:
            logger.error("Deployment job %s failed with Ansible exit code %s", job_id, result.returncode)
            finish(job_id, False, "Ansible deployment failed; inspect the worker and GPU node")
            return
    set_phase(job_id, "verifying model gateway")
    deadline = time.monotonic() + 1800
    while time.monotonic() < deadline:
        try:
            with SessionLocal() as db:
                node = db.get(GpuNode, node_id)
                response = gateway_request(node, "GET", "/v1/models")
            model_names = [model.get("id") for model in response.get("data", [])]
            if deployment.served_name in model_names:
                answer = gateway_request(node, "POST", "/v1/chat/completions", {
                    "model": deployment.served_name,
                    "messages": [{"role": "user", "content": "Reply with one word: ready"}],
                    "max_tokens": 4})
                if answer.get("choices"):
                    public = httpx.get(f"https://{domain}/v1/models", timeout=10, follow_redirects=False)
                    if public.status_code in (401, 403):
                        finish(job_id, True)
                        return
        except Exception:
            pass
        time.sleep(20)
    finish(job_id, False, "Private inference or public HTTPS endpoint did not pass readiness checks")


def recover_interrupted_jobs():
    with SessionLocal() as db:
        jobs = list(db.scalars(select(DeploymentJob).where(DeploymentJob.status == "running",
            DeploymentJob.started_at < now() - timedelta(hours=2))))
        for job in jobs:
            job.status = "verification_required"
            job.phase = "worker interrupted"
            job.error = "Worker stopped before verifying the remote deployment"
            deployment = db.get(Deployment, job.deployment_id)
            transition(db, deployment, "degraded", job.error, job_id=job.id)
            db.add(DeploymentEvent(job_id=job.id, phase="worker interrupted",
                                   message="Worker stopped before remote deployment could be verified"))
        db.commit()
