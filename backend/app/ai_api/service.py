"""Catalog, projects, keys, usage reports and credit settlement for the hosted AI API."""
import hashlib
import secrets
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from uuid import uuid4

import httpx
from fastapi import HTTPException
from sqlalchemy import delete, func, select, update

from app.audit.service import record
from app.compute import credits
from app.core.config import settings
from app.core.models import AiKey, AiModel, AiProject, AiProvider, AiUsage, Organization, now
from app.providers import vault

MILLION = Decimal(1_000_000)
MAX_PROJECTS_PER_ORGANIZATION = 200
MAX_ACTIVE_KEYS_PER_PROJECT = 20
USAGE_RETENTION_DAYS = 400
KEY_PREFIX = "rc-"


# --- Pricing ----------------------------------------------------------------------------------------

def amounts(model, input_tokens, output_tokens):
    """Provider cost and customer price of one request, from the per-million-token rates."""
    cost = (input_tokens * Decimal(model.cost_input_eur_per_m) + output_tokens * Decimal(model.cost_output_eur_per_m)) / MILLION
    price = (input_tokens * Decimal(model.price_input_eur_per_m) + output_tokens * Decimal(model.price_output_eur_per_m)) / MILLION
    return cost, price


def unsettled(db, organization_id) -> Decimal:
    return db.scalar(select(func.coalesce(func.sum(AiUsage.price_eur), 0)).where(
        AiUsage.organization_id == organization_id, AiUsage.settled_at.is_(None)))


def available_credit(db, organization_id) -> Decimal:
    """Prepaid balance minus usage that the worker has not booked yet."""
    return Decimal(credits.balance(db, organization_id)) - Decimal(unsettled(db, organization_id))


def month_start(today=None):
    today = today or now()
    return today.replace(day=1, hour=0, minute=0, second=0, microsecond=0)


def project_month_spend(db, project_id) -> Decimal:
    return db.scalar(select(func.coalesce(func.sum(AiUsage.price_eur), 0)).where(
        AiUsage.project_id == project_id, AiUsage.created_at >= month_start()))


# --- Provider and model catalog (operator) -----------------------------------------------------------

def provider_view(item):
    return {"id": str(item.id), "name": item.name, "base_url": item.base_url, "country": item.country,
            "region": item.region, "dpa_url": item.dpa_url, "privacy_url": item.privacy_url,
            "enabled": item.enabled, "api_key_stored": item.encrypted_api_key is not None,
            "verified_at": item.verified_at.isoformat() if item.verified_at else None,
            "updated_at": item.updated_at.isoformat()}


def model_view(item, provider=None, internal=False):
    view = {"id": str(item.id), "alias": item.alias, "kind": item.kind, "enabled": item.enabled,
            "streaming": item.stream_usage_verified,
            "price_input_eur_per_m": str(item.price_input_eur_per_m),
            "price_output_eur_per_m": str(item.price_output_eur_per_m)}
    if provider is not None:
        view.update(provider=provider.name, country=provider.country, region=provider.region)
    if internal:
        view.update(provider_id=str(item.provider_id), upstream_model=item.upstream_model,
                    cost_input_eur_per_m=str(item.cost_input_eur_per_m),
                    cost_output_eur_per_m=str(item.cost_output_eur_per_m),
                    price_source_url=item.price_source_url, price_checked_on=item.price_checked_on.isoformat())
    return view


def save_provider(db, actor, data, item=None):
    values = data.model_dump()
    values["base_url"] = values["base_url"].rstrip("/")
    creating = item is None
    item = item or AiProvider()
    if values["enabled"] and (item.encrypted_api_key is None or item.verified_at is None):
        raise HTTPException(409, "Store the API key and pass the connection test before enabling this provider")
    if not creating and values["base_url"] != item.base_url:
        item.verified_at = None
        values["enabled"] = False
    for field, value in values.items():
        setattr(item, field, value)
    if creating:
        db.add(item)
    db.flush()
    if not item.enabled:
        db.execute(update(AiModel).where(AiModel.provider_id == item.id).values(enabled=False))
    record(db, actor, "ai_provider.create" if creating else "ai_provider.update", "ai_provider", item.id)
    db.commit()
    return item


def store_provider_key(db, actor, item, secret):
    item.encrypted_api_key = vault.encrypt(secret)
    # A new key has to pass the connection test again before customers are routed to it.
    item.verified_at = None
    item.enabled = False
    db.execute(update(AiModel).where(AiModel.provider_id == item.id).values(enabled=False))
    record(db, actor, "ai_provider.api_key", "ai_provider", item.id)
    db.commit()


def provider_secret(item):
    if item.encrypted_api_key is None:
        raise HTTPException(409, "No API key is stored for this provider")
    return vault.decrypt(item.encrypted_api_key)


def test_provider(db, actor, item):
    """Lists the provider's models with the stored key; success marks the provider as verified."""
    secret = provider_secret(item)
    try:
        from app.ai_api.proxy import upstream_client
        with upstream_client(timeout=httpx.Timeout(20, connect=5)) as client:
            response = client.get(item.base_url + "/models", headers={"Authorization": "Bearer " + secret})
    except httpx.HTTPError:
        raise HTTPException(502, "The provider could not be reached")
    if response.status_code in (401, 403):
        raise HTTPException(409, "The provider rejected the stored API key")
    if response.status_code != 200:
        raise HTTPException(502, f"The provider answered with HTTP {response.status_code}")
    try:
        names = sorted(str(entry["id"]) for entry in response.json()["data"])[:500]
    except (KeyError, TypeError, ValueError):
        raise HTTPException(502, "The provider did not return an OpenAI-compatible model list")
    item.verified_at = now()
    record(db, actor, "ai_provider.verified", "ai_provider", item.id)
    db.commit()
    return {"verified_at": item.verified_at.isoformat(), "models": names}


def save_model(db, actor, data, item=None):
    values = data.model_dump()
    provider = db.get(AiProvider, values["provider_id"])
    if provider is None:
        raise HTTPException(404, "Provider not found")
    if values["enabled"] and not provider.enabled:
        raise HTTPException(409, "Enable the provider before enabling its models")
    if values["price_checked_on"] > date.today():
        raise HTTPException(422, "The price check date cannot be in the future")
    if (values["price_input_eur_per_m"] < values["cost_input_eur_per_m"]
            or values["price_output_eur_per_m"] < values["cost_output_eur_per_m"]):
        raise HTTPException(422, "The customer price is below the provider cost")
    if values["kind"] == "embedding":
        values["stream_usage_verified"] = False
    creating = item is None
    item = item or AiModel()
    for field, value in values.items():
        setattr(item, field, value)
    if creating:
        db.add(item)
    db.flush()
    record(db, actor, "ai_model.create" if creating else "ai_model.update", "ai_model", item.id)
    db.commit()
    return item


def customer_models(db):
    rows = db.execute(select(AiModel, AiProvider).join(AiProvider, AiProvider.id == AiModel.provider_id).where(
        AiModel.enabled.is_(True), AiProvider.enabled.is_(True)).order_by(AiModel.kind, AiModel.alias))
    return [model_view(model, provider) for model, provider in rows]


# --- Projects and keys (customer) -------------------------------------------------------------------

def hash_secret(secret: str) -> str:
    return hashlib.sha256(secret.encode()).hexdigest()


def project_view(db, item):
    keys = db.scalar(select(func.count(AiKey.id)).where(AiKey.project_id == item.id, AiKey.revoked_at.is_(None)))
    return {"id": str(item.id), "organization_id": str(item.organization_id), "name": item.name,
            "monthly_budget_eur": str(item.monthly_budget_eur) if item.monthly_budget_eur is not None else None,
            "rpm_limit": item.rpm_limit, "active_keys": keys,
            "month_spend_eur": str(Decimal(project_month_spend(db, item.id)).quantize(Decimal("0.0001"))),
            "created_at": item.created_at.isoformat(),
            "archived_at": item.archived_at.isoformat() if item.archived_at else None}


def key_view(item):
    return {"id": str(item.id), "project_id": str(item.project_id), "label": item.label, "prefix": item.prefix,
            "created_at": item.created_at.isoformat(),
            "last_used_at": item.last_used_at.isoformat() if item.last_used_at else None,
            "revoked_at": item.revoked_at.isoformat() if item.revoked_at else None}


def create_project(db, actor, data):
    organization = db.scalar(select(Organization).where(Organization.id == data.organization_id).with_for_update())
    if organization is None or organization.status != "active":
        raise HTTPException(409, "This organization cannot create projects")
    active = db.scalar(select(func.count(AiProject.id)).where(
        AiProject.organization_id == organization.id, AiProject.archived_at.is_(None)))
    if active >= MAX_PROJECTS_PER_ORGANIZATION:
        raise HTTPException(409, f"At most {MAX_PROJECTS_PER_ORGANIZATION} active projects per organization")
    item = AiProject(organization_id=organization.id, name=data.name.strip(),
                     monthly_budget_eur=data.monthly_budget_eur, rpm_limit=data.rpm_limit)
    db.add(item)
    db.flush()
    record(db, actor, "ai_project.create", "ai_project", item.id)
    db.commit()
    return item


def update_project(db, actor, item, data):
    if item.archived_at:
        raise HTTPException(409, "Archived projects cannot be changed")
    item.name, item.monthly_budget_eur, item.rpm_limit = data.name.strip(), data.monthly_budget_eur, data.rpm_limit
    record(db, actor, "ai_project.update", "ai_project", item.id)
    db.commit()
    return item


def archive_project(db, actor, item):
    if item.archived_at is None:
        item.archived_at = now()
        db.execute(update(AiKey).where(AiKey.project_id == item.id, AiKey.revoked_at.is_(None)).values(revoked_at=now()))
        record(db, actor, "ai_project.archive", "ai_project", item.id)
        db.commit()
    return item


def create_key(db, actor, project, label):
    if project.archived_at:
        raise HTTPException(409, "Archived projects cannot get new keys")
    active = db.scalar(select(func.count(AiKey.id)).where(AiKey.project_id == project.id, AiKey.revoked_at.is_(None)))
    if active >= MAX_ACTIVE_KEYS_PER_PROJECT:
        raise HTTPException(409, f"At most {MAX_ACTIVE_KEYS_PER_PROJECT} active keys per project")
    secret = KEY_PREFIX + secrets.token_urlsafe(32)
    item = AiKey(project_id=project.id, organization_id=project.organization_id, label=label.strip(),
                 prefix=secret[:10], key_hash=hash_secret(secret), created_by=actor.id)
    db.add(item)
    db.flush()
    record(db, actor, "ai_key.create", "ai_key", item.id)
    db.commit()
    return item, secret


def revoke_key(db, actor, item):
    if item.revoked_at is None:
        item.revoked_at = now()
        record(db, actor, "ai_key.revoke", "ai_key", item.id)
        db.commit()
    return item


# --- Usage reports ----------------------------------------------------------------------------------

def period_bounds(period):
    from app.api.agency import period_bounds as bounds
    return bounds(period)


def usage_report(db, project, period):
    """Totals per model and per key for one calendar month (UTC)."""
    start, end = period_bounds(period)
    where = (AiUsage.project_id == project.id, AiUsage.created_at >= start, AiUsage.created_at < end)
    totals = (func.count(AiUsage.id), func.coalesce(func.sum(AiUsage.input_tokens), 0),
              func.coalesce(func.sum(AiUsage.output_tokens), 0), func.coalesce(func.sum(AiUsage.price_eur), 0),
              func.count(AiUsage.id).filter(AiUsage.status_code >= 400))

    def row(label, requests, input_tokens, output_tokens, price, errors):
        return {"label": label, "requests": requests, "input_tokens": input_tokens, "output_tokens": output_tokens,
                "price_eur": str(Decimal(price).quantize(Decimal("0.0001"))), "errors": errors}

    by_model = [row(alias, *values) for alias, *values in db.execute(
        select(AiModel.alias, *totals).join(AiModel, AiModel.id == AiUsage.model_id).where(*where)
        .group_by(AiModel.alias).order_by(AiModel.alias))]
    by_key = [row(f"{label} ({prefix}…)", *values) for label, prefix, *values in db.execute(
        select(AiKey.label, AiKey.prefix, *totals).join(AiKey, AiKey.id == AiUsage.key_id).where(*where)
        .group_by(AiKey.id, AiKey.label, AiKey.prefix).order_by(AiKey.label))]
    total = db.execute(select(*totals).where(*where)).one()
    return {"period": period, "total": row("Total", *total), "by_model": by_model, "by_key": by_key}


def admin_usage(db, period):
    """Per organization: requests, tokens, provider cost, customer price and margin for a month."""
    start, end = period_bounds(period)
    rows = db.execute(select(Organization.id, Organization.name, func.count(AiUsage.id),
                             func.coalesce(func.sum(AiUsage.input_tokens), 0), func.coalesce(func.sum(AiUsage.output_tokens), 0),
                             func.coalesce(func.sum(AiUsage.cost_eur), 0), func.coalesce(func.sum(AiUsage.price_eur), 0),
                             func.count(AiUsage.id).filter(AiUsage.usage_missing.is_(True)))
                      .join(Organization, Organization.id == AiUsage.organization_id)
                      .where(AiUsage.created_at >= start, AiUsage.created_at < end)
                      .group_by(Organization.id, Organization.name).order_by(Organization.name))
    quantize = lambda value: str(Decimal(value).quantize(Decimal("0.0001")))
    return [{"organization_id": str(organization_id), "organization": name, "requests": requests,
             "input_tokens": input_tokens, "output_tokens": output_tokens, "cost_eur": quantize(cost),
             "price_eur": quantize(price), "margin_eur": quantize(Decimal(price) - Decimal(cost)),
             "usage_missing": missing}
            for organization_id, name, requests, input_tokens, output_tokens, cost, price, missing in rows]


def data_processing(db, project):
    """Facts for the customer's records of processing; generated from configuration, never written by hand."""
    since = now() - timedelta(days=90)
    used = set(db.scalars(select(AiUsage.provider_id).where(AiUsage.project_id == project.id,
                                                             AiUsage.created_at >= since).distinct()))
    providers = db.scalars(select(AiProvider).where(AiProvider.enabled.is_(True) | AiProvider.id.in_(used))
                           .order_by(AiProvider.name))
    return {
        "project": project.name,
        "generated_at": now().isoformat(),
        "control_plane": {"location": settings.control_plane_location, "country": settings.control_plane_country},
        "providers": [{"name": item.name, "country": item.country, "region": item.region, "dpa_url": item.dpa_url,
                       "privacy_url": item.privacy_url, "used_last_90_days": item.id in used} for item in providers],
        "stored": ["Time of each request", "API key and project", "Model", "Input and output token counts",
                   "HTTP status and duration", "Calculated price"],
        "not_stored": ["Prompts and messages", "Model outputs", "Embedding inputs and vectors"],
        "retention_days": USAGE_RETENTION_DAYS,
    }


# --- Settlement (worker) ----------------------------------------------------------------------------

def settle(db, batch_size=5000):
    """Books unsettled usage into the prepaid ledger, one debit per organization and run."""
    booked = []
    organizations = list(db.scalars(select(AiUsage.organization_id).where(AiUsage.settled_at.is_(None)).distinct()))
    for organization_id in organizations:
        rows = list(db.scalars(select(AiUsage).where(AiUsage.organization_id == organization_id,
                                                     AiUsage.settled_at.is_(None))
                               .order_by(AiUsage.created_at).limit(batch_size).with_for_update(skip_locked=True)))
        if not rows:
            continue
        total = sum((Decimal(item.price_eur) for item in rows), Decimal(0)).quantize(Decimal("0.0001"), ROUND_HALF_UP)
        stamp = now()
        for item in rows:
            item.settled_at = stamp
        if total > 0:
            credits.post(db, organization_id, -total, "usage", f"ai-usage:{uuid4()}",
                         f"AI API usage: {len(rows)} requests")
        db.commit()
        booked.append((organization_id, total))
    return booked


def purge_old_usage(db):
    db.execute(delete(AiUsage).where(AiUsage.settled_at.is_not(None),
                                     AiUsage.created_at < now() - timedelta(days=USAGE_RETENTION_DAYS)))
    db.commit()
