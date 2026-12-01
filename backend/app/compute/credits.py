"""Prepaid credit ledger. Entries are append-only and idempotent by (kind, reference)."""
from decimal import Decimal
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert

from app.audit.service import record
from app.core.models import CreditEntry, Organization

KINDS = {"topup", "usage", "adjustment", "refund"}


def balance(db, organization_id) -> Decimal:
    return db.scalar(select(func.coalesce(func.sum(CreditEntry.amount_eur), 0))
                     .where(CreditEntry.organization_id == organization_id))


def post(db, organization_id, amount, kind, reference, description="", actor_id=None) -> bool:
    """Adds an entry once; returns False when (kind, reference) was already recorded."""
    if kind not in KINDS:
        raise ValueError("Unknown credit entry kind")
    inserted = db.execute(insert(CreditEntry).values(
        id=uuid4(), organization_id=organization_id, amount_eur=amount, kind=kind, reference=reference,
        description=description[:300], created_by=actor_id).on_conflict_do_nothing(
        constraint="uq_credit_entries_kind_reference").returning(CreditEntry.id))
    return inserted.scalar() is not None


def record_manual(db, actor, organization_id, amount, kind, description, reference=None):
    """Operator entry: a received bank payment (`topup`) or a correction (`adjustment`).

    A top-up must cite the payment reference, which also prevents booking it twice.
    """
    if db.get(Organization, organization_id) is None:
        raise HTTPException(404, "Organization not found")
    if kind not in ("topup", "adjustment"):
        raise HTTPException(422, "Only top-ups and adjustments can be recorded manually")
    if amount == 0 or (kind == "topup" and amount < 0):
        raise HTTPException(422, "Top-ups must be positive and adjustments non-zero")
    if kind == "topup" and not reference:
        raise HTTPException(422, "A top-up needs the payment reference")
    if not post(db, organization_id, amount, kind, reference or str(uuid4()), description, actor.id):
        raise HTTPException(409, "This payment reference was already recorded")
    record(db, actor, f"credit.{kind}", "organization", organization_id)
    if kind == "topup":
        from app.compute import notices
        notices.topup_confirmed(db, organization_id, amount)
    db.commit()


def entry(item):
    return {"id": str(item.id), "amount_eur": str(item.amount_eur), "kind": item.kind,
            "description": item.description, "created_at": item.created_at.isoformat()}
