import logging
import re
from app.notifications.alerts import alert_staff
from datetime import datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation

import httpx
from sqlalchemy import select

from app.core.database import SessionLocal
from app.core.models import Deployment, GpuNode, Incident, InfrastructureMetric, UsageRecord, now
from app.infrastructure.gateway import gateway_request, hash_key, node_secrets
from app.deployments.lifecycle import transition

logger = logging.getLogger("rheincompute.telemetry")


def prometheus_value(address: str, query: str):
    response = httpx.get(f"http://{address}:9090/api/v1/query", params={"query": query}, timeout=8)
    response.raise_for_status()
    payload = response.json()
    if payload.get("status") != "success":
        raise ValueError("Prometheus query failed")
    values = payload.get("data", {}).get("result", [])
    return Decimal(str(values[0]["value"][1])) if values else None


def refresh_node(node_id):
    with SessionLocal() as db:
        node = db.scalar(select(GpuNode).where(GpuNode.id == node_id).with_for_update(skip_locked=True))
        if not node or not node.private_address or node.status not in ("running", "offline"):
            return
        from app.core.models import DeploymentJob, NodeActionJob
        if db.scalar(select(NodeActionJob.id).where(NodeActionJob.node_id == node.id, NodeActionJob.status.in_(["queued", "running"]))) or db.scalar(
                select(DeploymentJob.id).join(Deployment).where(Deployment.node_id == node.id, DeploymentJob.status.in_(["queued", "running"]))):
            return
        try:
            models = gateway_request(node, "GET", "/v1/models")
            if not isinstance(models, dict) or not models.get("data"):
                raise ValueError("Model list empty")
            answer = gateway_request(node, "POST", "/v1/chat/completions", {
                "model": "customer-model", "messages": [{"role": "user", "content": "Reply with one word: ready"}],
                "max_tokens": 1})
            if not answer.get("choices"):
                raise ValueError("Inference health probe failed")
            node.status = "running"
            node.last_seen_at = now()
            for target in db.scalars(select(Deployment).where(Deployment.node_id == node.id,
                    Deployment.status == "degraded")):
                transition(db, target, "running", "Live inference health probe recovered")
            for incident in db.scalars(select(Incident).where(Incident.node_id == node.id,
                    Incident.status == "open", Incident.title == "GPU gateway unreachable")):
                incident.status = "resolved"
        except Exception:
            if node.last_seen_at and node.last_seen_at < now() - timedelta(minutes=3):
                node.status = "offline"
                for target in db.scalars(select(Deployment).where(Deployment.node_id == node.id,
                        Deployment.status == "running")):
                    transition(db, target, "degraded", "Live inference health probe failed")
                existing = db.scalar(select(Incident).where(Incident.node_id == node.id,
                    Incident.status == "open", Incident.title == "GPU gateway unreachable"))
                if existing is None:
                    db.add(Incident(organization_id=node.organization_id, node_id=node.id,
                                    title="GPU gateway unreachable", details="Private gateway health probe failed."))
                    alert_staff(db, f"{node.name}: GPU gateway unreachable",
                                f"The live inference probe of node {node.name} failed; its deployments are degraded.",
                                "/incidents")
            db.commit()
            return
        try:
            if node_secrets(node.id).get("ENABLE_MONITORING", "false").lower() != "true":
                db.commit()
                return
            utilization = prometheus_value(node.private_address, "avg(DCGM_FI_DEV_GPU_UTIL)")
            vram = prometheus_value(node.private_address, "sum(DCGM_FI_DEV_FB_USED)")
            vllm_up = prometheus_value(node.private_address, 'up{job="vllm"}')
            dcgm_up = prometheus_value(node.private_address, 'up{job="dcgm"}')
            db.add(InfrastructureMetric(node_id=node.id, gpu_utilization_pct=utilization,
                vram_used_mib=vram, vllm_up=vllm_up == 1 if vllm_up is not None else None,
                dcgm_up=dcgm_up == 1 if dcgm_up is not None else None,
                details=collect_details(node.private_address)))
            if vllm_up is not None:
                set_service_incident(db, node, "Inference service unavailable", vllm_up != 1)
            if dcgm_up is not None:
                set_service_incident(db, node, "GPU telemetry unavailable", dcgm_up != 1)
        except Exception:
            logger.warning("Private metrics unavailable for node %s", node.id)
        db.commit()


def collect_details(address):
    from concurrent.futures import ThreadPoolExecutor
    queries = {
        "gpu_temperature_c": "max(DCGM_FI_DEV_GPU_TEMP)",
        "gpu_power_w": "sum(DCGM_FI_DEV_POWER_USAGE)",
        "cpu_utilization_pct": '(1 - avg(rate(node_cpu_seconds_total{mode="idle"}[5m]))) * 100',
        "ram_utilization_pct": "(1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes) * 100",
        "disk_utilization_pct": 'max((1 - node_filesystem_avail_bytes{fstype!~"tmpfs|overlay|squashfs"} / node_filesystem_size_bytes{fstype!~"tmpfs|overlay|squashfs"}) * 100)',
        "network_receive_bytes_per_sec": 'sum(rate(node_network_receive_bytes_total{device!="lo"}[5m]))',
        "network_transmit_bytes_per_sec": 'sum(rate(node_network_transmit_bytes_total{device!="lo"}[5m]))',
        "network_up": 'min(node_network_up{device!~"lo|veth.*|docker.*"})',
    }
    def sample(entry):
        name, query = entry
        try:
            value = prometheus_value(address, query)
            return name, str(value) if value is not None and value.is_finite() else None
        except Exception:
            return name, None
    with ThreadPoolExecutor(max_workers=4) as executor:
        return dict(executor.map(sample, queries.items()))


def parse_time(value):
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return (parsed if parsed.tzinfo else parsed.replace(tzinfo=timezone.utc)).astimezone(timezone.utc)
    except (ValueError, TypeError):
        return None


def request_metadata(row, timestamp):
    key = row.get("api_key")
    key_hash = None
    if isinstance(key, str):
        if re.fullmatch(r"[0-9a-f]{64}", key):
            key_hash = key
        elif key.startswith("sk-"):
            key_hash = hash_key(key)
    end = parse_time(row.get("endTime") or row.get("end_time"))
    latency = None
    if end is not None and end >= timestamp:
        latency = Decimal(str((end - timestamp).total_seconds())) * 1000
        if latency > Decimal("99999999999.999"):
            latency = None
    status = row.get("status")
    succeeded = True if status == "success" else False if status in ("failure", "failed") else None
    return {"api_key_hash": key_hash, "latency_ms": latency, "succeeded": succeeded}


def set_service_incident(db, node, title: str, unhealthy: bool):
    existing = db.scalar(select(Incident).where(Incident.node_id == node.id,
                         Incident.status == "open", Incident.title == title))
    if unhealthy and existing is None:
        db.add(Incident(organization_id=node.organization_id, node_id=node.id,
                        title=title, details="Private Prometheus service probe reported unavailable."))
        alert_staff(db, f"{node.name}: {title}", "A private service probe reported the service unavailable.", "/incidents")
    elif not unhealthy and existing is not None:
        existing.status = "resolved"


def sync_usage(node_id):
    with SessionLocal() as db:
        node = db.get(GpuNode, node_id)
        if not node or node.status != "running":
            return
        cutoff = now()
        start_point = (node.last_usage_sync_at or node.created_at) - timedelta(minutes=10)
        start = start_point.strftime("%Y-%m-%d %H:%M:%S")
        end = cutoff.strftime("%Y-%m-%d %H:%M:%S")
        page = 1
        while True:
            response = gateway_request(node, "GET", "/spend/logs/v2", params={
                "start_date": start, "end_date": end, "page": page, "page_size": 500,
                "user_id": str(node.organization_id)})
            rows = response.get("data", []) if isinstance(response, dict) else []
            if not isinstance(response, dict) or not isinstance(response.get("data"), list):
                raise ValueError("Gateway spend log response is invalid")
            if not rows:
                break
            for row in rows:
                if not isinstance(row, dict):
                    raise ValueError("Gateway spend log row is invalid")
                owner = row.get("user") or row.get("user_id")
                if owner and str(owner) != str(node.organization_id):
                    continue
                request_id = row.get("request_id")
                timestamp = parse_time(row.get("startTime") or row.get("start_time") or row.get("created_at"))
                if not isinstance(request_id, str) or not request_id or len(request_id) > 180 or timestamp is None:
                    continue
                metadata = request_metadata(row, timestamp)
                existing = db.scalar(select(UsageRecord).where(
                    UsageRecord.node_id == node.id, UsageRecord.request_id == request_id))
                if existing is not None:
                    for field, value in metadata.items():
                        if getattr(existing, field) is None and value is not None:
                            setattr(existing, field, value)
                    continue
                try:
                    spend = Decimal(str(row.get("spend") or 0))
                    prompt = int(row.get("prompt_tokens") or 0)
                    completion = int(row.get("completion_tokens") or 0)
                except (InvalidOperation, ValueError, TypeError):
                    continue
                if not spend.is_finite() or not 0 <= spend <= Decimal("99999999.999999") or not (
                        0 <= prompt <= 2147483647 and 0 <= completion <= 2147483647):
                    continue
                db.add(UsageRecord(node_id=node.id, organization_id=node.organization_id,
                    request_id=request_id, model=row.get("model"), prompt_tokens=prompt,
                    completion_tokens=completion, estimated_spend_usd=spend, created_at=timestamp,
                    **metadata))
                db.flush()
            db.commit()
            if len(rows) < 500:
                break
            page += 1
        node.last_usage_sync_at = cutoff
        node.usage_synced_at = cutoff
        db.commit()
        logger.info("Usage synchronized for node %s", node_id)
