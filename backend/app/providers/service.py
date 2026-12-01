from fastapi import HTTPException
from sqlalchemy import select

from app.audit.service import record
from app.core.models import Provider


def update(db, actor, provider_id, data):
    item = db.scalar(select(Provider).where(Provider.id == provider_id).with_for_update())
    if item is None:
        raise HTTPException(404, "Provider not found")
    duplicate = db.scalar(select(Provider.id).where(Provider.name == data.name, Provider.id != item.id))
    if duplicate:
        raise HTTPException(409, "Provider name already exists")
    item.name, item.region, item.notes = data.name.strip(), data.region.strip(), data.notes
    item.regions = list(dict.fromkeys([item.region, *data.regions]))
    item.enabled = data.enabled
    record(db, actor, "provider.update" if item.enabled else "provider.disable", "provider", item.id)
    db.commit()
    return item
