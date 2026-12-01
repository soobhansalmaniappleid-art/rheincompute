import logging
import json
import os
import subprocess
import tempfile
import time
from datetime import timedelta
from pathlib import Path

from sqlalchemy import select

from app.core.database import SessionLocal
from app.core.models import Deployment, DeploymentTransition, GpuNode, NodeActionJob, NodeActionEvent, Organization, now
from app.deployments.lifecycle import transition
from app.infrastructure.health import verify_inference
from app.infrastructure.preparation import load_config
from app.infrastructure.gateway import gateway_request
from worker.events import persist_task_events

logger = logging.getLogger("rheincompute.actions")
PLAYBOOK = Path("/infra/ansible/playbooks/node-action.yml")
SSH_KEY = Path(os.environ.get("ANSIBLE_SSH_PRIVATE_KEY_FILE", "/run/rheincompute/ssh/id_ed25519"))
KNOWN_HOSTS = Path(os.environ.get("ANSIBLE_SSH_KNOWN_HOSTS_FILE", "/run/rheincompute/ssh/known_hosts"))


def claim_action():
    with SessionLocal() as db:
        job = db.scalar(select(NodeActionJob).where(NodeActionJob.status == "queued")
                        .order_by(NodeActionJob.created_at).with_for_update(skip_locked=True))
        if job is None:
            return None
        job.status = "running"
        job.started_at = now()
        node = db.get(GpuNode, job.node_id)
        if job.action != "stop_inference" and db.get(Organization, node.organization_id).status != "active":
            job.status, job.error, job.finished_at = "failed", "Customer is not active", now()
            db.add(NodeActionEvent(job_id=job.id, phase="failed", message=job.error))
            for target in db.scalars(select(Deployment).join(DeploymentTransition,
                    DeploymentTransition.deployment_id == Deployment.id).where(
                        DeploymentTransition.action_job_id == job.id).distinct()):
                transition(db, target, "failed" if job.action == "prepare_host" else "degraded", job.error, action_job_id=job.id)
            db.commit()
            return None
        if job.action == "prepare_host":
            for target in db.scalars(select(Deployment).join(DeploymentTransition,
                    DeploymentTransition.deployment_id == Deployment.id).where(
                        DeploymentTransition.action_job_id == job.id).distinct()):
                transition(db, target, "preparing", "Worker started reviewed host preparation", action_job_id=job.id)
        db.add(NodeActionEvent(job_id=job.id, phase="preparing" if job.action == "prepare_host" else job.action, message="Worker claimed infrastructure action"))
        db.commit()
        return job.id


def finish_action(job_id, status, error=None):
    with SessionLocal() as db:
        job = db.get(NodeActionJob, job_id)
        node = db.get(GpuNode, job.node_id)
        job.status = status
        job.error = error
        job.finished_at = now()
        db.add(NodeActionEvent(job_id=job.id, phase=status, message=error or "Verified infrastructure action completed"))
        targets = list(db.scalars(select(Deployment).join(DeploymentTransition,
            DeploymentTransition.deployment_id == Deployment.id).where(
                DeploymentTransition.action_job_id == job.id).distinct()))
        if status == "succeeded":
            node.status = "ready" if job.action == "prepare_host" else "stopped" if job.action == "stop_inference" else "running"
            if job.action == "restart_inference": node.last_seen_at = now()
            for target in targets:
                transition(db, target, "pending" if job.action == "prepare_host" else "stopped" if job.action == "stop_inference" else "running",
                           "Service action verified", action_job_id=job.id)
        else:
            for target in targets:
                transition(db, target, "failed" if job.action == "prepare_host" else "degraded",
                           error or "Service action could not be verified", action_job_id=job.id)
        db.commit()


def run_action(job_id):
    with SessionLocal() as db:
        job = db.get(NodeActionJob, job_id)
        node = db.get(GpuNode, job.node_id)
        private_address, ssh_user, node_id, action = node.private_address, node.ssh_user, node.id, job.action
    playbook = PLAYBOOK.parent / "prepare-server.yml" if action == "prepare_host" else PLAYBOOK
    if not playbook.is_file() or not SSH_KEY.is_file() or not KNOWN_HOSTS.is_file():
        finish_action(job_id, "failed", "Playbook or SSH credentials missing")
        return
    with tempfile.TemporaryDirectory(prefix="rhein-action-") as temporary:
        inventory = Path(temporary) / "inventory.ini"
        inventory.write_text(f"[gpu_nodes]\ncustomer_node ansible_host={private_address} ansible_user={ssh_user}\n")
        inventory.chmod(0o600)
        command = ["ansible-playbook", "-i", str(inventory), str(playbook), "--private-key", str(SSH_KEY),
                   "--ssh-common-args", f"-o StrictHostKeyChecking=yes -o UserKnownHostsFile={KNOWN_HOSTS}",
                   "-e", f"node_action={action}"]
        if action == "prepare_host":
            config_file = Path(temporary) / "host.json"
            configuration = load_config(node_id)
            configuration["wireguard_ip"] = private_address
            config_file.write_text(json.dumps(configuration))
            config_file.chmod(0o600)
            command += ["--extra-vars", "@" + str(config_file)]
        events = Path(temporary) / "events.jsonl"
        events.touch(mode=0o600)
        try:
            result = subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                    timeout=3600 if action == "prepare_host" else 300, check=False,
                                    env={**os.environ, "ANSIBLE_HOST_KEY_CHECKING": "True", "ANSIBLE_CONFIG": str(PLAYBOOK.parent.parent / "ansible.cfg"),
                                         "RHEINCOMPUTE_JOB_EVENTS_FILE": str(events)})
        except subprocess.TimeoutExpired:
            finish_action(job_id, "failed", "Node action timed out")
            return
        finally:
            persist_task_events(events, job_id, session_factory=SessionLocal, action=True)
        if result.returncode != 0:
            logger.error("Node action %s failed with exit code %s", job_id, result.returncode)
            finish_action(job_id, "failed", "Private node action failed")
            return
    if action == "restart_inference":
        deadline = time.monotonic() + 900
        while time.monotonic() < deadline:
            try:
                with SessionLocal() as db:
                    node = db.get(GpuNode, node_id)
                if verify_inference(node):
                    finish_action(job_id, "succeeded")
                    return
            except Exception:
                pass
            time.sleep(15)
        finish_action(job_id, "failed", "Inference did not recover after restart")
        return
    finish_action(job_id, "succeeded")


def recover_interrupted_actions():
    with SessionLocal() as db:
        for job in db.scalars(select(NodeActionJob).where(NodeActionJob.status == "running",
                NodeActionJob.started_at < now() - timedelta(hours=2))):
            job.status = "verification_required"
            job.error = "Worker stopped before confirming the node action"
            db.add(NodeActionEvent(job_id=job.id, phase="verification_required", message=job.error))
            for target in db.scalars(select(Deployment).join(DeploymentTransition,
                    DeploymentTransition.deployment_id == Deployment.id).where(
                        DeploymentTransition.action_job_id == job.id).distinct()):
                transition(db, target, "degraded", job.error, action_job_id=job.id)
        db.commit()
