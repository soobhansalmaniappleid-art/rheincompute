"""Portal and admin routes for the hosted AI API (the proxy itself lives in app.ai_api.proxy)."""
import csv
import io
from datetime import date
from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from pydantic import BaseModel, Field, SecretStr
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai_api import service
from app.auth.security import get_key_user, get_operation_admin, get_staff, get_user, organization_ids
from app.core.config import settings
from app.core.database import get_db
from app.core.models import AiKey, AiModel, AiProject, AiProvider, Organization, User

router = APIRouter(tags=["hosted AI API"])
PERIOD = r"^\d{4}-(0[1-9]|1[0-2])$"
HTTPS = r"^https://[A-Za-z0-9.-]+(:\d{2,5})?(/[A-Za-z0-9._~/%-]*)?$"
PRICE = dict(ge=0, le=1000, max_digits=12, decimal_places=4)


class ProviderInput(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    base_url: str = Field(pattern=HTTPS, max_length=300)
    country: str = Field(pattern=r"^[A-Z]{2}$")
    region: str = Field(min_length=2, max_length=120)
    dpa_url: str | None = Field(default=None, pattern=HTTPS, max_length=500)
    privacy_url: str | None = Field(default=None, pattern=HTTPS, max_length=500)
    enabled: bool = False


class ProviderKeyInput(BaseModel):
    api_key: SecretStr = Field(min_length=8, max_length=1000)


class ModelInput(BaseModel):
    provider_id: UUID
    alias: str = Field(pattern=r"^[a-z0-9][a-z0-9._:-]{1,80}$")
    upstream_model: str = Field(min_length=1, max_length=200)
    kind: str = Field(pattern=r"^(chat|embedding)$")
    cost_input_eur_per_m: Decimal = Field(**PRICE)
    cost_output_eur_per_m: Decimal = Field(**PRICE)
    price_input_eur_per_m: Decimal = Field(**PRICE)
    price_output_eur_per_m: Decimal = Field(**PRICE)
    price_source_url: str = Field(pattern=HTTPS, max_length=500)
    price_checked_on: date
    stream_usage_verified: bool = False
    enabled: bool = False


class ProjectInput(BaseModel):
    organization_id: UUID
    name: str = Field(min_length=2, max_length=120)
    monthly_budget_eur: Decimal | None = Field(default=None, gt=0, le=100000, max_digits=12, decimal_places=2)
    rpm_limit: int = Field(default=60, ge=1, le=600)


class ProjectUpdateInput(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    monthly_budget_eur: Decimal | None = Field(default=None, gt=0, le=100000, max_digits=12, decimal_places=2)
    rpm_limit: int = Field(ge=1, le=600)


class KeyInput(BaseModel):
    label: str = Field(min_length=2, max_length=120)


def api_base_url():
    return settings.public_base_url.rstrip("/") + "/ai/v1"


def own_project(db, user, project_id) -> AiProject:
    item = db.get(AiProject, project_id)
    if item is None or item.organization_id not in organization_ids(db, user):
        raise HTTPException(404, "Project not found")
    return item


# --- Public -----------------------------------------------------------------------------------------

@router.get("/public/ai-models")
def public_models(db: Session = Depends(get_db)):
    """Customer prices of enabled models; provider costs stay internal."""
    return {"base_url": api_base_url(), "models": service.customer_models(db)}


# --- Customer ---------------------------------------------------------------------------------------

@router.get("/customer/ai/overview")
def overview(db: Session = Depends(get_db), user: User = Depends(get_user)):
    organizations = db.scalars(select(Organization).where(Organization.id.in_(organization_ids(db, user)))
                               .order_by(Organization.name))
    return {"base_url": api_base_url(), "organizations": [
        {"id": str(item.id), "name": item.name, "enabled": item.status == "active" and item.compute_enabled,
         "available_credit_eur": str(service.available_credit(db, item.id).quantize(Decimal("0.0001")))}
        for item in organizations], "models": service.customer_models(db)}


@router.get("/customer/ai/projects")
def projects(include_archived: bool = False, db: Session = Depends(get_db), user: User = Depends(get_user)):
    query = select(AiProject).where(AiProject.organization_id.in_(organization_ids(db, user)))
    if not include_archived:
        query = query.where(AiProject.archived_at.is_(None))
    return [service.project_view(db, item) for item in db.scalars(query.order_by(AiProject.name).limit(500))]


@router.post("/customer/ai/projects", status_code=201)
def create_project(data: ProjectInput, db: Session = Depends(get_db), user: User = Depends(get_key_user)):
    if data.organization_id not in organization_ids(db, user):
        raise HTTPException(404, "Organization not found")
    return service.project_view(db, service.create_project(db, user, data))


@router.get("/customer/ai/projects/{project_id}")
def project_detail(project_id: UUID, period: str = Query(pattern=PERIOD), db: Session = Depends(get_db),
                   user: User = Depends(get_user)):
    item = own_project(db, user, project_id)
    keys = db.scalars(select(AiKey).where(AiKey.project_id == item.id).order_by(AiKey.revoked_at.is_not(None),
                                                                               AiKey.created_at.desc()))
    return {**service.project_view(db, item), "base_url": api_base_url(), "keys": [service.key_view(k) for k in keys],
            "usage": service.usage_report(db, item, period)}


@router.patch("/customer/ai/projects/{project_id}")
def update_project(project_id: UUID, data: ProjectUpdateInput, db: Session = Depends(get_db),
                   user: User = Depends(get_key_user)):
    return service.project_view(db, service.update_project(db, user, own_project(db, user, project_id), data))


@router.post("/customer/ai/projects/{project_id}/archive")
def archive_project(project_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_key_user)):
    return service.project_view(db, service.archive_project(db, user, own_project(db, user, project_id)))


@router.post("/customer/ai/projects/{project_id}/keys", status_code=201)
def create_key(project_id: UUID, data: KeyInput, db: Session = Depends(get_db), user: User = Depends(get_key_user)):
    item, secret = service.create_key(db, user, own_project(db, user, project_id), data.label)
    # The secret is shown once and only its hash is kept.
    return {**service.key_view(item), "secret": secret, "base_url": api_base_url()}


@router.post("/customer/ai/keys/{key_id}/revoke")
def revoke_key(key_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_key_user)):
    item = db.get(AiKey, key_id)
    if item is None or item.organization_id not in organization_ids(db, user):
        raise HTTPException(404, "Key not found")
    return service.key_view(service.revoke_key(db, user, item))


@router.get("/customer/ai/projects/{project_id}/usage.csv")
def usage_csv(project_id: UUID, period: str = Query(pattern=PERIOD), db: Session = Depends(get_db),
              user: User = Depends(get_user)):
    item = own_project(db, user, project_id)
    report = service.usage_report(db, item, period)
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["period", "project", "group", "name", "requests", "input_tokens", "output_tokens", "price_eur", "errors"])
    for group in ("by_model", "by_key"):
        for row in report[group]:
            writer.writerow([period, item.name, group.removeprefix("by_"), row["label"], row["requests"],
                             row["input_tokens"], row["output_tokens"], row["price_eur"], row["errors"]])
    total = report["total"]
    writer.writerow([period, item.name, "total", "", total["requests"], total["input_tokens"], total["output_tokens"],
                     total["price_eur"], total["errors"]])
    # Header values must be ASCII; "Müller GmbH" becomes "M-ller-GmbH".
    safe = "".join(char if (char.isascii() and char.isalnum()) or char in "-_" else "-" for char in item.name)[:60]
    return Response(buffer.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="rheincompute-ai-{safe}-{period}.csv"'})


@router.get("/customer/ai/projects/{project_id}/data-processing")
def data_processing(project_id: UUID, db: Session = Depends(get_db), user: User = Depends(get_user)):
    return service.data_processing(db, own_project(db, user, project_id))


# --- Admin ------------------------------------------------------------------------------------------

@router.get("/admin/ai/providers")
def admin_providers(db: Session = Depends(get_db), _: User = Depends(get_staff)):
    return [service.provider_view(item) for item in db.scalars(select(AiProvider).order_by(AiProvider.name))]


@router.post("/admin/ai/providers", status_code=201)
def create_provider(data: ProviderInput, db: Session = Depends(get_db), actor: User = Depends(get_operation_admin)):
    return service.provider_view(service.save_provider(db, actor, data))


def admin_provider(db, provider_id):
    item = db.get(AiProvider, provider_id)
    if item is None:
        raise HTTPException(404, "Provider not found")
    return item


@router.patch("/admin/ai/providers/{provider_id}")
def update_provider(provider_id: UUID, data: ProviderInput, db: Session = Depends(get_db),
                    actor: User = Depends(get_operation_admin)):
    return service.provider_view(service.save_provider(db, actor, data, admin_provider(db, provider_id)))


@router.post("/admin/ai/providers/{provider_id}/api-key")
def store_provider_key(provider_id: UUID, data: ProviderKeyInput, db: Session = Depends(get_db),
                       actor: User = Depends(get_operation_admin)):
    item = admin_provider(db, provider_id)
    service.store_provider_key(db, actor, item, data.api_key.get_secret_value().strip())
    return service.provider_view(item)


@router.post("/admin/ai/providers/{provider_id}/test")
def test_provider(provider_id: UUID, db: Session = Depends(get_db), actor: User = Depends(get_operation_admin)):
    return service.test_provider(db, actor, admin_provider(db, provider_id))


@router.get("/admin/ai/models")
def admin_models(db: Session = Depends(get_db), _: User = Depends(get_staff)):
    rows = db.execute(select(AiModel, AiProvider).join(AiProvider, AiProvider.id == AiModel.provider_id)
                      .order_by(AiModel.alias))
    return [service.model_view(model, provider, internal=True) for model, provider in rows]


@router.post("/admin/ai/models", status_code=201)
def create_model(data: ModelInput, db: Session = Depends(get_db), actor: User = Depends(get_operation_admin)):
    item = service.save_model(db, actor, data)
    return service.model_view(item, db.get(AiProvider, item.provider_id), internal=True)


@router.patch("/admin/ai/models/{model_id}")
def update_model(model_id: UUID, data: ModelInput, db: Session = Depends(get_db),
                 actor: User = Depends(get_operation_admin)):
    item = db.get(AiModel, model_id)
    if item is None:
        raise HTTPException(404, "Model not found")
    item = service.save_model(db, actor, data, item)
    return service.model_view(item, db.get(AiProvider, item.provider_id), internal=True)


@router.get("/admin/ai/usage")
def admin_usage(period: str = Query(pattern=PERIOD), db: Session = Depends(get_db), _: User = Depends(get_staff)):
    return service.admin_usage(db, period)
