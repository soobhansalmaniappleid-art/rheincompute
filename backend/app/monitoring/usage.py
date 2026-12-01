"""Summaries of observed records; unknown telemetry remains nullable."""
from datetime import timedelta
from decimal import Decimal

from sqlalchemy import func, select

from app.core.models import Deployment, DeploymentTransition, GpuNode, UsageRecord, now

# A model holds its allocated GPUs while serving, including when degraded.
SERVING_STATES = {"running", "degraded"}


def month_start(moment):
    return moment.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


def gpu_hours(db, organization_ids, start, end):
    """GPU-hours spent in recorded serving states; None until a deployment has ever served."""
    deployments = {row.id: row for row in db.scalars(
        select(Deployment).where(Deployment.organization_id.in_(organization_ids)))}
    if not deployments:
        return None
    transitions = db.scalars(select(DeploymentTransition)
        .where(DeploymentTransition.deployment_id.in_(deployments), DeploymentTransition.created_at < end)
        .order_by(DeploymentTransition.deployment_id, DeploymentTransition.created_at))
    by_deployment = {}
    for row in transitions:
        by_deployment.setdefault(row.deployment_id, []).append(row)
    served, seconds = False, Decimal(0)
    for deployment_id, rows in by_deployment.items():
        devices = deployments[deployment_id].gpu_device_count
        for index, row in enumerate(rows):
            if row.state not in SERVING_STATES:
                continue
            served = True
            until = rows[index + 1].created_at if index + 1 < len(rows) else end
            overlap = (min(until, end) - max(row.created_at, start)).total_seconds()
            if overlap > 0:
                seconds += Decimal(str(overlap)) * devices
    return str((seconds / 3600).quantize(Decimal("0.01"))) if served else None


def summary(db, organization_ids):
    scope = UsageRecord.organization_id.in_(organization_ids)
    records = list(db.scalars(select(UsageRecord).where(scope)
                             .order_by(UsageRecord.created_at.desc()).limit(100)))
    nodes = list(db.scalars(select(GpuNode).where(GpuNode.organization_id.in_(organization_ids))))
    synced = [node.usage_synced_at for node in nodes if node.usage_synced_at]
    available = bool(records or synced)
    totals = db.execute(select(
        func.count(UsageRecord.id),
        func.coalesce(func.sum(UsageRecord.prompt_tokens), 0),
        func.coalesce(func.sum(UsageRecord.completion_tokens), 0),
        func.coalesce(func.sum(UsageRecord.estimated_spend_usd), 0),
        func.avg(UsageRecord.latency_ms),
        func.count(UsageRecord.id).filter(UsageRecord.succeeded.is_(False)),
        func.count(UsageRecord.succeeded),
        func.count(UsageRecord.latency_ms),
    ).where(scope)).one()
    return {
        "available": available,
        "requests": totals[0] if available else None,
        "prompt_tokens": totals[1] if available else None,
        "completion_tokens": totals[2] if available else None,
        "estimated_gateway_spend_usd": str(totals[3]) if available else None,
        "average_latency_ms": str(totals[4]) if totals[4] is not None else None,
        "error_count": totals[5] if totals[6] else None,
        "status_sample_count": totals[6], "latency_sample_count": totals[7],
        "gpu_hours": gpu_hours(db, organization_ids, month_start(now()), now()),
        "gpu_hours_since": month_start(now()).isoformat(),
        "last_synced_at": max(synced).isoformat() if synced else None,
        "synced_nodes": len(synced), "total_nodes": len(nodes),
        "stale": bool(nodes) and any(node.usage_synced_at is None or
            node.usage_synced_at < now() - timedelta(minutes=15) for node in nodes),
        "recent": [{"request_id": row.request_id, "model": row.model,
                    "prompt_tokens": row.prompt_tokens, "completion_tokens": row.completion_tokens,
                    "latency_ms": str(row.latency_ms) if row.latency_ms is not None else None,
                    "succeeded": row.succeeded, "created_at": row.created_at.isoformat()} for row in records],
    }
