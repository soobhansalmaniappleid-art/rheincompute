from uuid import UUID
from datetime import date
from calendar import monthrange
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession
from app.api.schemas import ContractInput, InvoiceInput, InvoiceDraftInput, InvoiceStatusInput, ProviderChargeInput
from app.api.serializers import contract, invoice, provider_charge
from app.auth.security import get_operation_admin, get_staff
from app.core.database import get_db
from app.core.models import Contract, GpuNode, Invoice, Organization, ProviderCharge, User
from app.api.pagination import ListParams, rows
from app.audit.service import record as audit
from app.billing.service import lock_invoice, snapshot_provider_costs
router = APIRouter(tags=["billing"])


@router.get("/admin/billing")
def admin_billing(params: ListParams = Depends(), db: DbSession = Depends(get_db), _: User = Depends(get_staff)):
    return [invoice(x) for x in rows(db, Invoice, params, fields=("period",))]


@router.get("/admin/contracts")
def admin_contracts(params: ListParams = Depends(), db: DbSession = Depends(get_db), _: User = Depends(get_staff)):
    return [contract(x) for x in rows(db, Contract, params, fields=("support_scope",))]


@router.post("/admin/contracts", status_code=201)
def create_contract(data: ContractInput, db: DbSession = Depends(get_db), actor: User = Depends(get_operation_admin)):
    customer = db.scalar(select(Organization).where(Organization.id == data.organization_id).with_for_update())
    if customer is None:
        raise HTTPException(422, "Customer not found")
    if data.ends_on is not None and data.ends_on < data.starts_on:
        raise HTTPException(422, "Contract end precedes start")
    conditions = [Contract.organization_id == data.organization_id, Contract.status == "active",
                  Contract.ends_on.is_(None) | (Contract.ends_on >= data.starts_on)]
    if data.ends_on is not None:
        conditions.append(Contract.starts_on <= data.ends_on)
    overlap = db.scalar(select(Contract.id).where(*conditions))
    if overlap:
        raise HTTPException(409, "An active contract overlaps these dates")
    item = Contract(**data.model_dump())
    db.add(item)
    db.flush()
    audit(db, actor, "contract.create", "contract", item.id)
    db.commit()
    return contract(item)


@router.get("/admin/provider-charges")
def provider_charges(params: ListParams = Depends(), db: DbSession = Depends(get_db), _: User = Depends(get_staff)):
    return [provider_charge(x) for x in rows(db, ProviderCharge, params, fields=("external_reference", "description", "period"))]


@router.post("/admin/provider-charges", status_code=201)
def create_provider_charge(data: ProviderChargeInput, db: DbSession = Depends(get_db), actor: User = Depends(get_operation_admin)):
    organization_id = db.scalar(select(GpuNode.organization_id).where(GpuNode.id == data.node_id))
    if organization_id is None:
        raise HTTPException(422, "GPU node not found")
    db.scalar(select(Organization).where(Organization.id == organization_id).with_for_update())
    target = db.scalar(select(GpuNode).where(GpuNode.id == data.node_id).with_for_update())
    if target is None or target.organization_id != organization_id:
        raise HTTPException(409, "Node assignment changed; refresh before recording a charge")
    if target.provider_id is None:
        raise HTTPException(422,"Customer-owned hardware without a provider cannot have a provider invoice line")
    if db.scalar(select(ProviderCharge).where(ProviderCharge.provider_id == target.provider_id,
                ProviderCharge.external_reference == data.external_reference)):
        raise HTTPException(409, "Provider reference already recorded")
    existing_invoice = db.scalar(select(Invoice).where(Invoice.organization_id == target.organization_id,
                            Invoice.period == data.period, Invoice.status == "issued"))
    if existing_invoice:
        raise HTTPException(409, "Period already invoiced; issue an adjustment separately")
    item = ProviderCharge(**data.model_dump(), organization_id=target.organization_id,
                          provider_id=target.provider_id)
    db.add(item)
    db.flush()
    audit(db, actor, "provider_charge.create", "provider_charge", item.id)
    db.commit()
    return provider_charge(item)


@router.post("/admin/billing", status_code=201)
def create_invoice(data: InvoiceInput, db: DbSession = Depends(get_db), actor: User = Depends(get_operation_admin)):
    customer = db.scalar(select(Organization).where(Organization.id == data.organization_id).with_for_update())
    if customer is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Customer not found")
    if db.scalar(select(Invoice).where(Invoice.organization_id == data.organization_id, Invoice.period == data.period)):
        raise HTTPException(409, "Invoice already exists for this period")
    year, month = map(int, data.period.split("-"))
    period_start = date(year, month, 1)
    period_end = date(year, month, monthrange(year, month)[1])
    agreement = db.scalar(select(Contract).where(
        Contract.organization_id == data.organization_id, Contract.status == "active",
        Contract.starts_on <= period_start,
        (Contract.ends_on.is_(None) | (Contract.ends_on >= period_end))))
    if agreement is None:
        raise HTTPException(409, "A contract covering the full billing period is required")
    item = Invoice(**data.model_dump(), contract_id=agreement.id,
                   managed_service_eur=agreement.managed_monthly_eur)
    snapshot_provider_costs(db, item)
    db.add(item)
    db.flush()
    audit(db, actor, "invoice.create", "invoice", item.id)
    db.commit()
    return invoice(item)


@router.patch("/admin/billing/{invoice_id}/draft")
def update_draft(invoice_id: UUID, data: InvoiceDraftInput, db: DbSession = Depends(get_db), actor: User = Depends(get_operation_admin)):
    item = lock_invoice(db, invoice_id)
    if item.status != "draft":
        raise HTTPException(409, "Only draft invoices can be edited")
    for field, value in data.model_dump(exclude={"confirm"}).items():
        setattr(item, field, value)
    snapshot_provider_costs(db, item)
    audit(db, actor, "invoice.draft_update", "invoice", item.id)
    db.commit()
    return invoice(item)


@router.patch("/admin/billing/{invoice_id}")
def update_invoice(invoice_id: UUID, data: InvoiceStatusInput, db: DbSession = Depends(get_db), actor: User = Depends(get_operation_admin)):
    item = lock_invoice(db, invoice_id)
    allowed = {"draft": {"issued", "void"}, "issued": {"void"}, "void": set()}
    if data.status not in allowed.get(item.status, set()):
        raise HTTPException(409, "Invalid invoice status transition")
    if data.status == "issued":
        snapshot_provider_costs(db, item)
        from app.billing.invoices import issue
        issue(db, item)
    item.status = data.status
    audit(db, actor, "invoice.status", "invoice", item.id)
    db.commit()
    return invoice(item)
