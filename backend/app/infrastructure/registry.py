from fastapi import HTTPException
from sqlalchemy import select

from app.audit.service import record
from app.core.models import Deployment, DeploymentJob, GpuNode, GpuOffer, NodeActionJob, NodeAgentCredential, NodeEnrollmentToken, Provider, ProviderCharge, UsageRecord
from app.customers.lifecycle import active_organization


def validated_values(db, data, *, existing=None):
    if existing is None or existing.organization_id != data.organization_id:
        active_organization(db, data.organization_id, lock=True)
    provider = db.get(Provider, data.provider_id) if data.provider_id else None
    if data.provider_id and provider is None:
        raise HTTPException(422, "Provider not found")
    if provider is None and data.ownership_type not in ("customer_owned","customer_provided"):
        raise HTTPException(422,"A provider is required for externally sourced infrastructure")
    if provider is None and (data.offer_id or data.provider_server_id or data.hourly_cost_eur is not None or data.provider_monthly_eur is not None):
        raise HTTPException(422,"Provider identity, offers and provider price estimates require a registered provider")
    if provider and not provider.enabled and (existing is None or existing.provider_id != provider.id):
        raise HTTPException(409, "Provider is disabled for new infrastructure")
    if provider and (existing is None or existing.region != data.region or existing.provider_id != data.provider_id) and data.region not in (provider.regions or [provider.region]):
        raise HTTPException(422, "Region is not enabled for this provider")
    values = data.model_dump(exclude={"confirm"})
    if data.offer_id:
        offer = db.get(GpuOffer, data.offer_id)
        if offer is None or offer.provider_id != data.provider_id:
            raise HTTPException(422, "Offer does not belong to the selected provider")
        if (offer.region, offer.gpu_model, offer.gpu_count, offer.vram_gb) != (
                data.region, data.gpu_model, data.gpu_count, data.vram_gb):
            raise HTTPException(422, "Node GPU specifications must match the recorded provider offer")
        for field in ("cpu_cores", "ram_gb", "storage_gb"):
            if values[field] is not None and values[field] != getattr(offer, field):
                raise HTTPException(422, f"Node {field} does not match the recorded offer")
            values[field] = getattr(offer, field)
        if values["hourly_cost_eur"] is None:
            values["hourly_cost_eur"] = offer.hourly_cost_eur
    if values["private_address"] is not None:
        values["private_address"] = str(values["private_address"])
    return values


def update(db, actor, node_id, data):
    # Always lock the organization before the node, as deployment/key mutations do.
    active_organization(db, data.organization_id, lock=True)
    item = db.scalar(select(GpuNode).where(GpuNode.id == node_id).with_for_update())
    if item is None:
        raise HTTPException(404, "GPU node not found")
    if item.lifecycle_status=="retired":
        raise HTTPException(409,"Retired inventory cannot be edited")
    busy = db.scalar(select(DeploymentJob.id).join(Deployment).where(Deployment.node_id == node_id,
        DeploymentJob.status.in_(["queued", "running"])))
    action = db.scalar(select(NodeActionJob.id).where(NodeActionJob.node_id == node_id,
        NodeActionJob.status.in_(["queued", "running"])))
    if busy or action:
        raise HTTPException(409, "Node has an active infrastructure job")
    values = validated_values(db, data, existing=item)
    changed = {key for key, value in values.items() if getattr(item, key) != value}
    identity = {"organization_id", "provider_id", "ownership_type", "provider_server_id", "private_address", "api_domain", "ssh_user"}
    historical = db.scalar(select(Deployment.id).where(Deployment.node_id == item.id).limit(1)) or (
        db.scalar(select(NodeEnrollmentToken.id).where(NodeEnrollmentToken.node_id == item.id).limit(1))) or (
        db.scalar(select(NodeAgentCredential.id).where(NodeAgentCredential.node_id == item.id).limit(1))) or (
        db.scalar(select(UsageRecord.id).where(UsageRecord.node_id == item.id).limit(1))) or (
        db.scalar(select(ProviderCharge.id).where(ProviderCharge.node_id == item.id).limit(1))) or (
        db.scalar(select(NodeActionJob.id).where(NodeActionJob.node_id == item.id).limit(1)))
    if changed & identity and historical:
        raise HTTPException(409, "A node with deployment, usage or financial history cannot change ownership or connection identity; register a new node")
    metadata = {"name", "provider_monthly_eur", "hourly_cost_eur"}
    if changed - metadata and item.status not in ("provisioning", "ready", "stopped"):
        raise HTTPException(409, "Stop and verify the node before changing infrastructure settings")
    for field, value in values.items():
        setattr(item, field, value)
    from app.infrastructure.lifecycle import event
    event(db,item,"configuration","Registered node metadata updated",actor)
    record(db, actor, "node.update", "gpu_node", item.id)
    db.commit()
    return item
