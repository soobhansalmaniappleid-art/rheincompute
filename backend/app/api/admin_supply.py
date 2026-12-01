from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession
from app.api.schemas import ProviderUpdateInput, NodeUpdateInput, KeyRotationInput, GpuOfferInput, NodeActionInput, NodeInput, ProviderCredentialInput, ProviderInput
from app.api.serializers import admin_node, gpu_offer, node_action_job, provider
from app.auth.security import get_operation_admin, get_staff
from app.core.database import get_db
from app.core.models import Deployment, DeploymentJob, GpuNode, GpuOffer, NodeActionJob, Organization, Provider, ProviderCredential, User
from app.infrastructure.gateway import node_secrets
from app.providers.vault import encrypt
from app.audit.service import record as audit
from app.api.pagination import ListParams, rows
from app.providers.service import update as update_provider_record
from app.infrastructure.registry import update as update_node_record, validated_values
from app.deployments.queue import enqueue_action

router = APIRouter(tags=["supply"])


@router.get("/admin/providers")
def providers(params: ListParams = Depends(), db: DbSession = Depends(get_db), _: User = Depends(get_staff)):
    return [provider(x) for x in rows(db, Provider, params, fields=("name", "region"))]


@router.post("/admin/providers", status_code=201)
def create_provider(data: ProviderInput, db: DbSession = Depends(get_db), actor: User = Depends(get_operation_admin)):
    if db.scalar(select(Provider).where(Provider.name == data.name)):
        raise HTTPException(status.HTTP_409_CONFLICT, "Provider already exists")
    values = data.model_dump()
    values["regions"] = list(dict.fromkeys([data.region, *data.regions]))
    item = Provider(**values)
    db.add(item)
    db.flush()
    audit(db, actor, "provider.create", "provider", item.id)
    db.commit()
    return provider(item)


@router.get("/admin/offers")
def gpu_offers(params: ListParams = Depends(), db: DbSession = Depends(get_db), _: User = Depends(get_staff)):
    return [gpu_offer(item) for item in rows(db, GpuOffer, params, fields=("name", "region", "gpu_model"))]


@router.post("/admin/providers/{provider_id}/offers", status_code=201)
def create_gpu_offer(provider_id: UUID, data: GpuOfferInput, db: DbSession = Depends(get_db), actor: User = Depends(get_operation_admin)):
    supplier = db.get(Provider, provider_id)
    if supplier is None:
        raise HTTPException(404, "Provider not found")
    if not supplier.enabled:
        raise HTTPException(409, "Provider is disabled")
    if data.region not in (supplier.regions or [supplier.region]):
        raise HTTPException(422, "Add this region to the provider before recording an offer")
    item = GpuOffer(provider_id=provider_id, **data.model_dump())
    db.add(item)
    db.flush()
    audit(db, actor, "gpu_offer.record", "gpu_offer", item.id)
    db.commit()
    return gpu_offer(item)


@router.get("/admin/providers/{provider_id}/credentials")
def provider_credentials(provider_id: UUID, db: DbSession = Depends(get_db), _: User = Depends(get_staff)):
    if not db.get(Provider, provider_id):
        raise HTTPException(404, "Provider not found")
    return [{"id": str(item.id), "name": item.name, "created_at": item.created_at.isoformat()}
            for item in db.scalars(select(ProviderCredential).where(ProviderCredential.provider_id == provider_id))]


@router.post("/admin/providers/{provider_id}/credentials", status_code=201)
def store_provider_credential(provider_id: UUID, data: ProviderCredentialInput,
                              db: DbSession = Depends(get_db), actor: User = Depends(get_operation_admin)):
    if not db.get(Provider, provider_id):
        raise HTTPException(404, "Provider not found")
    if db.scalar(select(ProviderCredential).where(ProviderCredential.provider_id == provider_id,
                 ProviderCredential.name == data.name)):
        raise HTTPException(409, "Credential name already exists for provider")
    item = ProviderCredential(provider_id=provider_id, name=data.name, encrypted_value=encrypt(data.secret))
    db.add(item)
    db.flush()
    audit(db, actor, "provider_credential.create", "provider_credential", item.id)
    db.commit()
    return {"id": str(item.id), "name": item.name}


@router.get("/admin/nodes")
def nodes(params: ListParams = Depends(), db: DbSession = Depends(get_db), _: User = Depends(get_staff)):
    return [admin_node(x) for x in rows(db, GpuNode, params, fields=("name", "gpu_model", "region"))]


@router.post("/admin/nodes", status_code=201)
def create_node(data: NodeInput, db: DbSession = Depends(get_db), actor: User = Depends(get_operation_admin)):
    item = GpuNode(**validated_values(db, data))
    db.add(item)
    db.flush()
    audit(db, actor, "node.create", "gpu_node", item.id)
    from app.infrastructure.lifecycle import event
    event(db,item,"registered","Node registered; hardware compatibility is not yet verified",actor)
    db.commit()
    return admin_node(item)


@router.post("/admin/nodes/{node_id}/actions", status_code=202)
def request_node_action(node_id: UUID, data: NodeActionInput, db: DbSession = Depends(get_db), actor: User = Depends(get_operation_admin)):
    if not data.confirm:
        raise HTTPException(422, "Administrator confirmation is required")
    return node_action_job(enqueue_action(db, actor, node_id, data.action))


@router.get("/admin/node-actions")
def node_actions(params: ListParams = Depends(), db: DbSession = Depends(get_db), _: User = Depends(get_staff)):
    return [node_action_job(x) for x in rows(db, NodeActionJob, params, fields=("action",))]


@router.patch("/admin/providers/{provider_id}")
def update_provider(provider_id: UUID, data: ProviderUpdateInput, db: DbSession = Depends(get_db), actor: User = Depends(get_operation_admin)):
    return provider(update_provider_record(db, actor, provider_id, data))


@router.patch("/admin/nodes/{node_id}")
def update_node(node_id: UUID, data: NodeUpdateInput, db: DbSession = Depends(get_db), actor: User = Depends(get_operation_admin)):
    return admin_node(update_node_record(db, actor, node_id, data))


@router.post("/admin/nodes/{node_id}/prepare", status_code=202)
def prepare_node(node_id: UUID, data: KeyRotationInput, db: DbSession = Depends(get_db), actor: User = Depends(get_operation_admin)):
    return node_action_job(enqueue_action(db, actor, node_id, "prepare_host"))
