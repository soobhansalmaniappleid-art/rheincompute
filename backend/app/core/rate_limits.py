from datetime import timedelta
from fastapi import HTTPException
from sqlalchemy import func, select
from app.core.models import OperationAttempt, User, now


def limit_operation(db, user, scope, limit=30):
    db.scalar(select(User.id).where(User.id == user.id).with_for_update())
    count = db.scalar(select(func.count(OperationAttempt.id)).where(
        OperationAttempt.actor_id == user.id, OperationAttempt.scope == scope,
        OperationAttempt.created_at > now() - timedelta(minutes=1)))
    if count >= limit:
        raise HTTPException(429, "Too many sensitive operations. Try again in one minute.", headers={"Retry-After": "60"})
    db.add(OperationAttempt(actor_id=user.id, scope=scope))
    db.commit()
