"""Manual EUR billing: actual supplier costs are passed through without a markup."""
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import select

from app.core.models import Invoice, Organization, ProviderCharge, GpuNode


def lock_invoice(db, invoice_id):
    organization_id = db.scalar(select(Invoice.organization_id).where(Invoice.id == invoice_id))
    if organization_id is None:
        raise HTTPException(404, "Invoice not found")
    db.scalar(select(Organization).where(Organization.id == organization_id).with_for_update())
    # Refresh only after the organization lock; another request may have issued it.
    return db.scalar(select(Invoice).where(Invoice.id == invoice_id).with_for_update()
                     .execution_options(populate_existing=True))


def snapshot_provider_costs(db, item):
    charges = list(db.scalars(select(ProviderCharge).where(
        ProviderCharge.organization_id == item.organization_id,
        ProviderCharge.period == item.period).order_by(ProviderCharge.created_at, ProviderCharge.id)))
    node_exists = db.scalar(select(GpuNode.id).where(
        GpuNode.organization_id == item.organization_id, GpuNode.provider_id.is_not(None)).limit(1))
    if node_exists and not charges:
        raise HTTPException(409, "Record actual provider charges before drafting or issuing this invoice")
    total = sum((charge.amount_eur for charge in charges), Decimal("0.00"))
    if total > Decimal("9999999999.99"):
        raise HTTPException(422, "Provider total exceeds the supported invoice amount")
    item.provider_cost_eur = total
    item.provider_lines = [{"charge_id": str(charge.id), "category": charge.category,
        "amount_eur": str(charge.amount_eur), "external_reference": charge.external_reference,
        "description": charge.description} for charge in charges]


def provider_breakdown(lines):
    totals = {category: Decimal("0.00") for category in ("gpu", "storage", "network", "other")}
    for line in lines or []:
        totals[line["category"]] += Decimal(line["amount_eur"])
    return {category: str(amount) for category, amount in totals.items()}
