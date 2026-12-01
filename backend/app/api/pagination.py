from fastapi import HTTPException, Query
from sqlalchemy import or_


class ListParams:
    def __init__(self, limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0, le=1000000),
                 sort_by: str = Query("created_at", max_length=40), descending: bool = True,
                 q: str = Query("", max_length=180), status_filter: str | None = Query(None, max_length=24)):
        self.limit, self.offset, self.sort_by, self.descending = limit, offset, sort_by, descending
        self.q, self.status_filter = q, status_filter


def rows(db, model, params, *, fields=(), extra=()):
    from sqlalchemy import select
    sortable = {name: getattr(model, name) for name in ("created_at", "updated_at", "name", "status", "region", "period", "recorded_at")
                if hasattr(model, name)}
    sort = sortable.get(params.sort_by)
    if sort is None:
        if params.sort_by == "created_at":
            sort = getattr(model, "recorded_at", getattr(model, "updated_at", model.id))
        else:
            raise HTTPException(422, "Unsupported sort field for this resource")
    query = select(model).where(*extra)
    if params.q and fields:
        query = query.where(or_(*(getattr(model, field).icontains(params.q, autoescape=True) for field in fields)))
    if params.status_filter:
        if not hasattr(model, "status"):
            raise HTTPException(422, "This resource does not support status filtering")
        query = query.where(model.status == params.status_filter)
    query = query.order_by(sort.desc() if params.descending else sort.asc(), model.id).limit(params.limit).offset(params.offset)
    return list(db.scalars(query))
