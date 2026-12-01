"""Six-digit one-time codes for email verification and password reset.

Only a salted hash is stored. Codes expire after 15 minutes, allow five attempts and
are rate limited per user, so a six-digit space cannot be brute forced online.
"""
import hashlib
import hmac
import secrets
from datetime import timedelta

from fastapi import HTTPException
from sqlalchemy import func, select, update

from app.core.models import VerificationCode, now

PURPOSES = {"verify_email", "reset_password"}
LIFETIME = timedelta(minutes=15)
MAX_ATTEMPTS = 5
RESEND_INTERVAL = timedelta(seconds=60)
MAX_PER_HOUR = 5


def _digest(code_id, code):
    return hashlib.sha256(f"{code_id}:{code}".encode()).hexdigest()


def issue(db, user, purpose):
    """Creates a fresh code and retires older ones; returns the plain code for the email only."""
    if purpose not in PURPOSES:
        raise ValueError("Unknown code purpose")
    scope = (VerificationCode.user_id == user.id, VerificationCode.purpose == purpose)
    recent = db.scalar(select(func.count(VerificationCode.id)).where(
        *scope, VerificationCode.created_at > now() - timedelta(hours=1)))
    latest = db.scalar(select(func.max(VerificationCode.created_at)).where(*scope))
    if recent >= MAX_PER_HOUR or (latest and latest > now() - RESEND_INTERVAL):
        raise HTTPException(429, "Please wait before requesting another code", headers={"Retry-After": "60"})
    db.execute(update(VerificationCode).where(*scope, VerificationCode.consumed_at.is_(None)).values(consumed_at=now()))
    code = f"{secrets.randbelow(1_000_000):06d}"
    item = VerificationCode(user_id=user.id, purpose=purpose, code_hash="", expires_at=now() + LIFETIME)
    db.add(item)
    db.flush()
    item.code_hash = _digest(item.id, code)
    return code


def consume(db, user, purpose, code):
    """Accepts the newest active code once; every wrong guess counts against it."""
    item = db.scalar(select(VerificationCode).where(
        VerificationCode.user_id == user.id, VerificationCode.purpose == purpose,
        VerificationCode.consumed_at.is_(None), VerificationCode.expires_at > now())
        .order_by(VerificationCode.created_at.desc()).limit(1).with_for_update())
    if item is None:
        raise HTTPException(400, "The code is invalid or has expired")
    item.attempts += 1
    if not hmac.compare_digest(item.code_hash, _digest(item.id, code)):
        if item.attempts >= MAX_ATTEMPTS:
            item.consumed_at = now()
        db.commit()
        raise HTTPException(400, "The code is invalid or has expired")
    item.consumed_at = now()
