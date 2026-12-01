from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.pagination import ListParams, rows
from app.api.schemas import ServicePackageInput, ServicePackageUpdateInput
from app.audit.service import record
from app.auth.security import get_operation_admin, get_staff
from app.core.database import get_db
from app.core.models import ServicePackage, User

router = APIRouter(tags=["service catalog"])


def package(item):
    return {"id": str(item.id), **{field: getattr(item, field) for field in
        ("name", "name_de", "summary", "summary_de", "scope", "scope_de", "status")},
        "setup_fee_eur": str(item.setup_fee_eur) if item.setup_fee_eur is not None else None,
        "monthly_fee_eur": str(item.monthly_fee_eur) if item.monthly_fee_eur is not None else None,
        "updated_at": item.updated_at.isoformat()}


@router.get("/public/service-packages")
def public_packages(db: Session = Depends(get_db)):
    return [package(item) for item in db.scalars(select(ServicePackage).where(
        ServicePackage.status == "published").order_by(ServicePackage.name, ServicePackage.id).limit(100))]


@router.get("/public/gpu-classes")
def public_gpu_classes(db: Session = Depends(get_db)):
    """Aggregate evidence only: class key and month, never customer or node identity."""
    from app.infrastructure.gpu_classes import verified_classes
    return {"verified": verified_classes(db)}


@router.get("/public/gpu-pricing")
def public_gpu_pricing(db: Session = Depends(get_db)):
    """Provider cost, our fee and the customer price for offers whose breakdown was published on purpose."""
    from decimal import Decimal
    from app.core.models import GpuOffer, Provider
    rows = db.execute(select(GpuOffer).join(Provider, Provider.id == GpuOffer.provider_id).where(
        GpuOffer.self_service.is_(True), GpuOffer.show_breakdown.is_(True),
        GpuOffer.customer_hourly_eur.is_not(None), Provider.enabled.is_(True)).order_by(GpuOffer.customer_hourly_eur))
    return [{"gpu": f"{offer.gpu_count}× {offer.gpu_model}", "vram_gb": offer.vram_gb, "region": offer.region,
             "provider_cost_eur_hour": str(offer.hourly_cost_eur),
             "rheincompute_fee_eur_hour": str(Decimal(offer.customer_hourly_eur) - Decimal(offer.hourly_cost_eur)),
             "price_eur_hour": str(offer.customer_hourly_eur)} for (offer,) in rows]


@router.get("/admin/service-packages")
def admin_packages(params: ListParams = Depends(), db: Session = Depends(get_db), _: User = Depends(get_staff)):
    return [package(item) for item in rows(db, ServicePackage, params, fields=("name", "summary"))]


@router.post("/admin/service-packages", status_code=201)
def create_package(data: ServicePackageInput, db: Session = Depends(get_db), actor: User = Depends(get_operation_admin)):
    item = ServicePackage(**data.model_dump())
    db.add(item); db.flush()
    record(db, actor, "service_package.create", "service_package", item.id)
    db.commit()
    return package(item)


@router.patch("/admin/service-packages/{package_id}")
def update_package(package_id: UUID, data: ServicePackageUpdateInput, db: Session = Depends(get_db), actor: User = Depends(get_operation_admin)):
    item = db.scalar(select(ServicePackage).where(ServicePackage.id == package_id).with_for_update())
    if item is None:
        raise HTTPException(404, "Service package not found")
    for field, value in data.model_dump(exclude={"confirm"}).items():
        setattr(item, field, value)
    record(db, actor, "service_package.update", "service_package", item.id)
    db.commit()
    return package(item)
