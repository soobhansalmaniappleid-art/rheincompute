import logging
import time
from datetime import timedelta

from sqlalchemy import delete, select

from app.core.database import SessionLocal
from app.core.models import NodeAgentSample, AuthAttempt, OperationAttempt, Deployment, DeploymentJob, NodeActionJob, GpuNode, InfrastructureMetric, Session, now
from worker.deploy import claim_job, recover_interrupted_jobs, run_job
from worker.actions import claim_action, finish_action, recover_interrupted_actions, run_action
from worker.telemetry import refresh_node, sync_usage
from app.compute.instances import meter, route_requests
from app.notifications.mail import send_pending
from app.ai_api.service import purge_old_usage, settle as settle_ai_usage

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("rheincompute.worker")


def cleanup():
    with SessionLocal() as db:
        db.execute(delete(Session).where(Session.expires_at < now()))
        db.execute(delete(AuthAttempt).where(AuthAttempt.attempted_at < now() - timedelta(days=1)))
        db.execute(delete(OperationAttempt).where(OperationAttempt.created_at < now() - timedelta(days=1)))
        db.execute(delete(InfrastructureMetric).where(InfrastructureMetric.recorded_at < now() - timedelta(days=90)))
        db.execute(delete(NodeAgentSample).where(NodeAgentSample.observed_at < now() - timedelta(days=7)))
        db.commit()
        purge_old_usage(db)


def node_ids():
    with SessionLocal() as db:
        busy_deployments = select(Deployment.node_id).join(DeploymentJob).where(DeploymentJob.status.in_(["queued","running"]))
        busy_actions = select(NodeActionJob.node_id).where(NodeActionJob.status.in_(["queued","running"]))
        return list(db.scalars(select(GpuNode.id).where(GpuNode.status.in_(["running", "offline"]),
            GpuNode.id.not_in(busy_deployments), GpuNode.id.not_in(busy_actions))))


def monitoring_loop():
    next_health = next_usage = next_cleanup = next_compute = 0.0
    while True:
        try:
            current = time.monotonic()
            if current >= next_health:
                for node_id in node_ids():
                    try:
                        refresh_node(node_id)
                    except Exception:
                        logger.error("Node health update failed for %s", node_id)
                next_health = current + 60
            if current >= next_usage:
                for node_id in node_ids():
                    try:
                        sync_usage(node_id)
                    except Exception:
                        logger.error("Usage sync failed for %s", node_id)
                next_usage = current + 300
            if current >= next_compute:
                with SessionLocal() as db:
                    route_requests(db)
                    for instance_id in meter(db):
                        logger.info("Stopped compute instance %s: prepaid credit exhausted", instance_id)
                next_compute = current + 60
                with SessionLocal() as db:
                    settle_ai_usage(db)
            with SessionLocal() as db:
                send_pending(db)
            if current >= next_cleanup:
                cleanup()
                next_cleanup = current + 3600
        except Exception:
            logger.error("Monitoring iteration failed")
        time.sleep(10)


if __name__ == "__main__":
    from threading import Thread
    Thread(target=monitoring_loop, name="node-monitoring", daemon=True).start()
    while True:
        try:
            recover_interrupted_jobs()
            recover_interrupted_actions()
            job_id = claim_job()
            if job_id:
                try:
                    run_job(job_id)
                except Exception:
                    logger.exception("Deployment job %s failed unexpectedly", job_id)
                    from worker.deploy import finish
                    finish(job_id, False, "Unexpected worker failure; inspect the GPU node")
                continue
            action_id = claim_action()
            if action_id:
                try:
                    run_action(action_id)
                except Exception:
                    logger.exception("Node action %s failed unexpectedly", action_id)
                    finish_action(action_id, "failed", "Unexpected worker failure")
                continue
        except Exception:
            logger.exception("Worker loop failed")
        time.sleep(10)
