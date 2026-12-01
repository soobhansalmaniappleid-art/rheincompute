from uuid import UUID
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session as DbSession
from app.api.schemas import CustomerInput, CustomerUpdateInput, LeadActivityInput, LeadStatusInput, MemberInput, StaffAssignInput, SystemRoleInput, SuspensionInput, KeyRotationInput
from app.api.serializers import admin_node, deployment, invoice, lead, node, organization
from app.auth.security import get_operation_admin, get_staff, get_super_admin, get_operation_super_admin
from app.core.database import get_db
from app.core.models import Deployment, DeploymentJob, GpuNode, Incident, Invoice, Lead, LeadActivity, Membership, Organization, ProviderCharge, User, now
from app.audit.service import record as audit
from app.api.pagination import ListParams, rows
from app.customers.lifecycle import suspend, resume
router = APIRouter(tags=["identity"])


@router.get("/admin/overview")
def admin_overview(db: DbSession = Depends(get_db), _: User = Depends(get_staff)):
    period = now().strftime("%Y-%m")
    service_fees = db.scalar(select(func.coalesce(func.sum(Invoice.managed_service_eur), 0)).where(
        Invoice.period == period, Invoice.status == "issued"))
    provider_charges = db.scalar(select(func.coalesce(func.sum(ProviderCharge.amount_eur), 0)).where(
        ProviderCharge.period == period))
    revenue = db.scalar(select(func.coalesce(func.sum(Invoice.provider_cost_eur + Invoice.managed_service_eur +
        Invoice.storage_eur + Invoice.network_eur + Invoice.setup_eur + Invoice.additional_eur), 0)).where(
            Invoice.period == period, Invoice.status == "issued"))
    service_revenue = db.scalar(select(func.coalesce(func.sum(Invoice.managed_service_eur +
        Invoice.setup_eur + Invoice.additional_eur), 0)).where(Invoice.period == period, Invoice.status == "issued"))
    return {"customers": db.scalar(select(func.count(Organization.id))),
            "nodes": db.scalar(select(func.count(GpuNode.id))),
            "new_leads": db.scalar(select(func.count(Lead.id)).where(Lead.status == "new")),
            "pending_leads": db.scalar(select(func.count(Lead.id)).where(Lead.status.in_(["new", "reviewing"]))),
            "active_nodes": db.scalar(select(func.count(GpuNode.id)).where(GpuNode.status == "running")),
            "active_deployments": db.scalar(select(func.count(Deployment.id)).join(GpuNode).where(
                Deployment.status == "running", GpuNode.status == "running")),
            "failed_jobs": db.scalar(select(func.count(DeploymentJob.id)).where(DeploymentJob.status == "failed")),
            "open_incidents": db.scalar(select(func.count(Incident.id)).where(Incident.status == "open")),
            "period": period, "issued_service_fees_eur": str(service_fees),
            "recorded_provider_charges_eur": str(provider_charges), "issued_customer_charges_eur": str(revenue),
            "issued_service_revenue_eur": str(service_revenue)}


@router.get("/admin/staff")
def staff_accounts(db: DbSession = Depends(get_db), _: User = Depends(get_super_admin)):
    return [{"id": str(user.id), "email": user.email, "full_name": user.full_name,
             "system_role": user.system_role} for user in db.scalars(select(User).where(
                 User.system_role.in_(["super_admin", "admin", "operator"])).order_by(User.email))]


@router.post("/admin/staff", status_code=201)
def assign_staff(data: StaffAssignInput, db: DbSession = Depends(get_db), actor: User = Depends(get_operation_super_admin)):
    account = db.scalar(select(User).where(User.email == str(data.email).lower()))
    if account is None:
        raise HTTPException(422, "Account must register before staff access is assigned")
    if account.system_role != "customer":
        raise HTTPException(409, "Account already has a staff role")
    account.system_role = data.system_role
    account.is_admin = True
    audit(db, actor, "staff.role.assign", "user", account.id)
    db.commit()
    return {"id": str(account.id), "email": account.email, "system_role": account.system_role}


@router.patch("/admin/staff/{user_id}")
def update_staff_role(user_id: UUID, data: SystemRoleInput, db: DbSession = Depends(get_db), actor: User = Depends(get_operation_super_admin)):
    list(db.scalars(select(User).where(User.system_role == "super_admin").order_by(User.id).with_for_update()))
    account = db.get(User, user_id)
    if account is None:
        raise HTTPException(404, "Account not found")
    if account.system_role == "super_admin" and data.system_role != "super_admin":
        count = db.scalar(select(func.count(User.id)).where(User.system_role == "super_admin"))
        if count <= 1:
            raise HTTPException(409, "Cannot remove the last super administrator")
    account.system_role = data.system_role
    account.is_admin = data.system_role != "customer"
    audit(db, actor, "staff.role.change", "user", account.id)
    db.commit()
    return {"id": str(account.id), "email": account.email, "system_role": account.system_role}


@router.get("/admin/customers")
def customers(params: ListParams = Depends(), db: DbSession = Depends(get_db), _: User = Depends(get_staff)):
    return [organization(x) for x in rows(db, Organization, params, fields=("name",))]


@router.post("/admin/customers/{organization_id}/suspend")
def suspend_customer(organization_id: UUID, data: SuspensionInput, db: DbSession = Depends(get_db), actor: User = Depends(get_operation_admin)):
    return organization(suspend(db, actor, organization_id, data.reason))


@router.post("/admin/customers/{organization_id}/resume")
def resume_customer(organization_id: UUID, data: KeyRotationInput, db: DbSession = Depends(get_db), actor: User = Depends(get_operation_admin)):
    return organization(resume(db, actor, organization_id))


@router.get("/admin/leads/{lead_id}")
def lead_details(lead_id: UUID, db: DbSession = Depends(get_db), _: User = Depends(get_staff)):
    item = db.get(Lead, lead_id)
    if item is None:
        raise HTTPException(404, "Request not found")
    return lead(item)


@router.get("/admin/customers/{organization_id}")
def customer_details(organization_id: UUID, db: DbSession = Depends(get_db), _: User = Depends(get_staff)):
    item = db.get(Organization, organization_id)
    if item is None:
        raise HTTPException(404, "Customer not found")
    members = db.execute(select(Membership, User.email).join(User, User.id == Membership.user_id).where(
        Membership.organization_id == organization_id).order_by(User.email)).all()
    return {**organization(item),
            "members": [{"id": str(member.id), "email": email, "role": member.role} for member, email in members],
            "nodes": [admin_node(node) for node in db.scalars(select(GpuNode).where(
                GpuNode.organization_id == organization_id).order_by(GpuNode.created_at.desc()))],
            "deployments": [deployment(row) for row in db.scalars(select(Deployment).where(
                Deployment.organization_id == organization_id).order_by(Deployment.created_at.desc()))],
            "invoices": [invoice(row) for row in db.scalars(select(Invoice).where(
                Invoice.organization_id == organization_id).order_by(Invoice.period.desc()))]}


@router.patch("/admin/customers/{organization_id}")
def update_customer(organization_id: UUID, data: CustomerUpdateInput,
                    db: DbSession = Depends(get_db), actor: User = Depends(get_operation_admin)):
    item = db.get(Organization, organization_id)
    if item is None:
        raise HTTPException(404, "Customer not found")
    item.name = data.name.strip()
    item.country = data.country
    audit(db, actor, "customer.update", "organization", item.id)
    db.commit()
    return organization(item)


@router.post("/admin/customers", status_code=201)
def create_customer(data: CustomerInput, db: DbSession = Depends(get_db), actor: User = Depends(get_operation_admin)):
    owner = db.scalar(select(User).where(User.email == str(data.owner_email).lower()))
    if owner is None:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Account owner must register before being assigned")
    item = Organization(name=data.name.strip(), country=data.country)
    db.add(item)
    db.flush()
    db.add(Membership(user_id=owner.id, organization_id=item.id, role="owner"))
    audit(db, actor, "customer.create", "organization", item.id)
    db.commit()
    return organization(item)


@router.post("/admin/customers/{organization_id}/members", status_code=201)
def add_customer_member(organization_id: UUID, data: MemberInput, db: DbSession = Depends(get_db), actor: User = Depends(get_operation_admin)):
    customer = db.get(Organization, organization_id)
    if customer is None:
        raise HTTPException(404, "Customer not found")
    account = db.scalar(select(User).where(User.email == str(data.email).lower()))
    if account is None:
        raise HTTPException(422, "The account must register before it can be assigned")
    existing = db.scalar(select(Membership).where(Membership.organization_id == organization_id,
                         Membership.user_id == account.id))
    if existing:
        raise HTTPException(409, "Account already belongs to this customer")
    membership = Membership(user_id=account.id, organization_id=organization_id, role=data.role)
    db.add(membership)
    db.flush()
    audit(db, actor, "customer.member.add", "membership", membership.id)
    db.commit()
    return {"id": str(membership.id), "organization_id": str(organization_id), "email": account.email,
            "role": membership.role}


@router.get("/admin/leads")
def leads(params: ListParams = Depends(), db: DbSession = Depends(get_db), _: User = Depends(get_staff)):
    return [lead(x) for x in rows(db, Lead, params, fields=("company_name", "business_email", "model_name"))]


@router.get("/admin/leads/{lead_id}/activity")
def lead_activity(lead_id: UUID, db: DbSession = Depends(get_db), _: User = Depends(get_staff)):
    if db.get(Lead, lead_id) is None:
        raise HTTPException(404, "Request not found")
    rows = db.execute(select(LeadActivity, User.email).join(User, User.id == LeadActivity.actor_id).where(
        LeadActivity.lead_id == lead_id).order_by(LeadActivity.created_at.desc())).all()
    return [{"id": str(item.id), "lead_id": str(item.lead_id), "kind": item.kind,
             "body": item.body, "actor_email": email, "created_at": item.created_at.isoformat()}
            for item, email in rows]


@router.post("/admin/leads/{lead_id}/activity", status_code=201)
def record_lead_activity(lead_id: UUID, data: LeadActivityInput,
                         db: DbSession = Depends(get_db), actor: User = Depends(get_operation_admin)):
    if db.get(Lead, lead_id) is None:
        raise HTTPException(404, "Request not found")
    item = LeadActivity(lead_id=lead_id, actor_id=actor.id, **data.model_dump())
    db.add(item)
    db.flush()
    audit(db, actor, "lead.activity.record", "lead_activity", item.id)
    db.commit()
    return {"id": str(item.id), "lead_id": str(lead_id), "kind": item.kind,
            "body": item.body, "actor_email": actor.email, "created_at": item.created_at.isoformat()}


@router.patch("/admin/leads/{lead_id}")
def update_lead(lead_id: UUID, data: LeadStatusInput, db: DbSession = Depends(get_db), actor: User = Depends(get_operation_admin)):
    item = db.get(Lead, lead_id)
    if item is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Request not found")
    item.status = data.status
    audit(db, actor, "lead.status", "lead", item.id)
    db.commit()
    return lead(item)


@router.post("/admin/leads/{lead_id}/convert", status_code=201)
def convert_lead(lead_id: UUID, db: DbSession = Depends(get_db), actor: User = Depends(get_operation_admin)):
    item = db.scalar(select(Lead).where(Lead.id == lead_id).with_for_update())
    if item is None:
        raise HTTPException(404, "Request not found")
    if item.organization_id is not None:
        raise HTTPException(409, "Request has already been converted")
    customer = Organization(name=item.company_name, country=item.country)
    db.add(customer)
    db.flush()
    account = db.scalar(select(User).where(User.email == item.business_email.lower()))
    if account:
        db.add(Membership(user_id=account.id, organization_id=customer.id, role="owner"))
    item.organization_id = customer.id
    item.status = "proposal"
    audit(db, actor, "lead.convert", "organization", customer.id)
    db.commit()
    return {"organization": organization(customer), "owner_account_linked": account is not None}
