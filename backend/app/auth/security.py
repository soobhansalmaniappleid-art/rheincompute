import hashlib
import secrets
from datetime import timedelta

from fastapi import Depends, HTTPException, Request, status
from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.orm import Session as DbSession

from app.core.config import settings
from app.core.database import get_db
from app.core.models import Membership, Session, User, now

password_hash = PasswordHash.recommended()
COOKIE_NAME = "rhein_session"


def token_digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create_session(db: DbSession, user: User) -> str:
    token = secrets.token_urlsafe(48)
    db.add(Session(user_id=user.id, token_hash=token_digest(token), expires_at=now() + timedelta(days=settings.session_days)))
    db.commit()
    return token


def get_user(request: Request, db: DbSession = Depends(get_db)) -> User:
    token = request.cookies.get(COOKIE_NAME)
    if not token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Authentication required")
    session = db.scalar(select(Session).where(Session.token_hash == token_digest(token), Session.expires_at > now()))
    if session is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Session expired")
    user = db.get(User, session.user_id)
    if user is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "User not found")
    return user


def get_admin(user: User = Depends(get_user)) -> User:
    if user.system_role not in {"super_admin", "admin"}:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Administrator access required")
    return user


def get_staff(user: User = Depends(get_user)) -> User:
    if user.system_role not in {"super_admin", "admin", "operator"}:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Staff access required")
    return user


def get_super_admin(user: User = Depends(get_user)) -> User:
    if user.system_role != "super_admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Super administrator access required")
    return user


def get_operation_admin(user: User = Depends(get_admin), db: DbSession = Depends(get_db)) -> User:
    from app.core.rate_limits import limit_operation
    limit_operation(db, user, "admin.mutation")
    return user


def get_key_user(user: User = Depends(get_user), db: DbSession = Depends(get_db)) -> User:
    from app.core.rate_limits import limit_operation
    limit_operation(db, user, "key.mutation")
    return user


def get_operation_super_admin(user: User = Depends(get_super_admin), db: DbSession = Depends(get_db)) -> User:
    from app.core.rate_limits import limit_operation
    limit_operation(db, user, "admin.mutation")
    return user


def organization_ids(db: DbSession, user: User):
    return list(db.scalars(select(Membership.organization_id).where(Membership.user_id == user.id)))


def require_organization(db: DbSession, user: User, organization_id):
    if user.system_role not in {"super_admin", "admin"} and organization_id not in organization_ids(db, user):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Organization not found")
