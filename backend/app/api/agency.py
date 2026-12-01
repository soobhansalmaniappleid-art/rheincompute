"""Endpoints agencies need to resell: per-key usage, billing details and key caps."""
import csv
import io
from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.serializers import organization as organization_view
from app.audit.service import record
from app.auth.security import get_operation_admin, get_user, organization_ids
from app.core.database import get_db
from app.core.models import GatewayKey, Membership, Organization, UsageRecord, User
from app.core.rate_limits import limit_operation

router = APIRouter(tags=["agency"])
PERIOD = r"^\d{4}-(0[1-9]|1[0-2])$"


class BillingDetailsInput(BaseModel):
    billing_street: str = Field(min_length=3, max_length=200)
    billing_postal_code: str = Field(min_length=3, max_length=20)
    billing_city: str = Field(min_length=2, max_length=120)
    vat_id: str | None = Field(default=None, pattern=r"^[A-Z]{2}[A-Z0-9]{2,18}$")


class KeyLimitInput(BaseModel):
    max_active_keys: int = Field(ge=1, le=500)


def period_bounds(period):
    year, month = map(int, period.split("-"))
    start = datetime(year, month, 1, tzinfo=timezone.utc)
    end = datetime(year + month // 12, month % 12 + 1, 1, tzinfo=timezone.utc)
    return start, end


def usage_by_key(db, ids, period):
    """Totals per gateway key for one calendar month (UTC), so agencies can bill end customers."""
    start, end = period_bounds(period)
    rows = db.execute(select(
        UsageRecord.organization_id, UsageRecord.api_key_hash, func.count(UsageRecord.id),
        func.coalesce(func.sum(UsageRecord.prompt_tokens), 0), func.coalesce(func.sum(UsageRecord.completion_tokens), 0),
        func.coalesce(func.sum(UsageRecord.estimated_spend_usd), 0),
        func.count(UsageRecord.id).filter(UsageRecord.succeeded.is_(False)), func.avg(UsageRecord.latency_ms))
        .where(UsageRecord.organization_id.in_(ids), UsageRecord.created_at >= start, UsageRecord.created_at < end)
        .group_by(UsageRecord.organization_id, UsageRecord.api_key_hash))
    keys = list(db.scalars(select(GatewayKey).where(GatewayKey.organization_id.in_(ids))))
    by_hash = {key.key_hash: key for key in keys}
    result, seen = [], set()

    def view(organization_id, key, requests, prompt, completion, spend, errors, latency):
        return {"organization_id": str(organization_id), "key_id": str(key.id) if key else None,
                "label": key.label if key else "Unattributed requests",
                "requests": requests, "prompt_tokens": prompt, "completion_tokens": completion,
                "estimated_gateway_spend_usd": str(Decimal(spend).quantize(Decimal("0.0001"))), "errors": errors,
                "avg_latency_ms": round(float(latency)) if latency is not None else None,
                "rpm_limit": key.rpm_limit if key else None, "tpm_limit": key.tpm_limit if key else None,
                "max_budget_usd": str(key.max_budget_usd) if key else None,
                "revoked": bool(key and key.revoked_at)}

    for organization_id, key_hash, requests, prompt, completion, spend, errors, latency in rows:
        seen.add(key_hash)
        result.append(view(organization_id, by_hash.get(key_hash), requests, prompt, completion, spend, errors, latency))
    # Keys that were live in the month but sent nothing still belong in the report.
    for key in keys:
        if key.key_hash not in seen and key.created_at < end and (key.revoked_at is None or key.revoked_at >= start):
            result.append(view(key.organization_id, key, 0, 0, 0, 0, 0, None))
    return sorted(result, key=lambda row: row["label"].lower())


@router.get("/customer/usage/keys")
def usage_keys(period: str = Query(pattern=PERIOD), db: Session = Depends(get_db), user: User = Depends(get_user)):
    return usage_by_key(db, organization_ids(db, user), period)


@router.get("/customer/usage/keys.csv")
def usage_keys_csv(period: str = Query(pattern=PERIOD), db: Session = Depends(get_db), user: User = Depends(get_user)):
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["period", "key", "requests", "input_tokens", "output_tokens", "estimated_gateway_spend_usd", "errors",
                     "avg_latency_ms", "revoked"])
    for row in usage_by_key(db, organization_ids(db, user), period):
        writer.writerow([period, row["label"], row["requests"], row["prompt_tokens"], row["completion_tokens"],
                         row["estimated_gateway_spend_usd"], row["errors"],
                         "" if row["avg_latency_ms"] is None else row["avg_latency_ms"], "yes" if row["revoked"] else "no"])
    return Response(buffer.getvalue(), media_type="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="rheincompute-usage-{period}.csv"'})


@router.patch("/customer/organizations/{organization_id}/billing-details")
def update_billing_details(organization_id: UUID, data: BillingDetailsInput, db: Session = Depends(get_db),
                           user: User = Depends(get_user)):
    owner = db.scalar(select(Membership.id).where(Membership.organization_id == organization_id,
                                                  Membership.user_id == user.id, Membership.role == "owner"))
    if owner is None:
        raise HTTPException(404, "Organization not found")
    limit_operation(db, user, "billing.details")
    organization = db.get(Organization, organization_id)
    for field, value in data.model_dump().items():
        setattr(organization, field, value.strip() if isinstance(value, str) else value)
    record(db, user, "organization.billing_details", "organization", organization.id)
    db.commit()
    return organization_view(organization)


@router.patch("/admin/organizations/{organization_id}/key-limit")
def set_key_limit(organization_id: UUID, data: KeyLimitInput, db: Session = Depends(get_db),
                  actor: User = Depends(get_operation_admin)):
    organization = db.get(Organization, organization_id)
    if organization is None:
        raise HTTPException(404, "Organization not found")
    organization.max_active_keys = data.max_active_keys
    record(db, actor, "organization.key_limit", "organization", organization.id)
    db.commit()
    return organization_view(organization)
