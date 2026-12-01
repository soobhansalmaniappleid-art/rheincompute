"""Legally numbered invoices: gap-free yearly numbers, frozen recipient and VAT rate (§14 UStG)."""
from decimal import Decimal

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.core.config import settings
from app.core.models import InvoiceCounter, Organization, now

PREFIX = "RC"


def next_number(db, year):
    db.execute(insert(InvoiceCounter).values(year=year, last=0).on_conflict_do_nothing(index_elements=["year"]))
    counter = db.scalar(select(InvoiceCounter).where(InvoiceCounter.year == year).with_for_update())
    counter.last += 1
    return f"{PREFIX}-{year}-{counter.last:04d}"


def recipient(organization):
    missing = [name for name, value in (("street", organization.billing_street),
               ("postal code", organization.billing_postal_code), ("city", organization.billing_city)) if not value]
    if missing:
        raise HTTPException(409, "The customer's billing address is incomplete: " + ", ".join(missing))
    return {"name": organization.name, "street": organization.billing_street,
            "postal_code": organization.billing_postal_code, "city": organization.billing_city,
            "country": organization.country, "vat_id": organization.vat_id}


def issue(db, item):
    """Freezes number, date, recipient and tax rate; called once when a draft is issued."""
    organization = db.get(Organization, item.organization_id)
    item.recipient = recipient(organization)
    item.issued_at = now()
    rate = Decimal("0") if settings.small_business else Decimal(settings.invoice_vat_rate)
    item.vat_rate = rate.quantize(Decimal("0.01"))
    item.invoice_number = next_number(db, item.issued_at.year)


def totals(item):
    net = (item.provider_cost_eur + item.managed_service_eur + item.storage_eur + item.network_eur
           + item.setup_eur + item.additional_eur)
    rate = item.vat_rate if item.vat_rate is not None else Decimal("0")
    vat = (net * rate / 100).quantize(Decimal("0.01"))
    return net, vat, net + vat
