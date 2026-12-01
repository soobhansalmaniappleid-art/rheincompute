import hashlib
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session as DbSession

from app.auth import codes
from app.auth.security import COOKIE_NAME, create_session, get_user, password_hash, token_digest
from app.core.config import settings
from app.core.database import get_db
from app.core.models import AuthAttempt, Membership, Organization, Session, User, now
from app.notifications import mail

router = APIRouter(prefix="/auth", tags=["auth"])

EMAIL_TEXT = {
    "verify_email": ("Your RheinCompute verification code / Ihr Bestätigungscode",
                     "Your code to confirm this email address is {code}. It is valid for 15 minutes.\n\n"
                     "Ihr Code zur Bestätigung dieser E-Mail-Adresse lautet {code}. Er ist 15 Minuten gültig."),
    "reset_password": ("Your RheinCompute password reset code / Ihr Code zum Zurücksetzen",
                       "Your code to set a new password is {code}. It is valid for 15 minutes. "
                       "If you did not request it, ignore this email.\n\n"
                       "Ihr Code zum Festlegen eines neuen Passworts lautet {code}. Er ist 15 Minuten gültig. "
                       "Falls Sie ihn nicht angefordert haben, ignorieren Sie diese E-Mail."),
}


def send_code(db, user, purpose):
    code = codes.issue(db, user, purpose)
    subject, body = EMAIL_TEXT[purpose]
    mail.queue(db, user.email, subject, body.format(code=code))
    db.commit()


class CodeInput(BaseModel):
    code: str = Field(pattern=r"^[0-9]{6}$")


class ResetRequestInput(BaseModel):
    email: EmailStr


class ResetConfirmInput(BaseModel):
    email: EmailStr
    code: str = Field(pattern=r"^[0-9]{6}$")
    new_password: str = Field(min_length=12, max_length=128)


class RegisterInput(BaseModel):
    full_name: str = Field(min_length=2, max_length=160)
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)
    company_name: str = Field(min_length=2, max_length=180)
    country: str = Field(pattern=r"^[A-Z]{2}$")


class LoginInput(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


def set_cookie(response: Response, token: str):
    response.set_cookie(COOKIE_NAME, token, max_age=settings.session_days * 86400, httponly=True,
                        secure=settings.session_cookie_secure, samesite="lax", path="/")


@router.post("/register", status_code=201)
def register(data: RegisterInput, response: Response, db: DbSession = Depends(get_db)):
    email = str(data.email).lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already registered")
    user = User(email=email, full_name=data.full_name.strip(), password_hash=password_hash.hash(data.password))
    organization = Organization(name=data.company_name.strip(), country=data.country)
    db.add_all([user, organization])
    db.flush()
    db.add(Membership(user_id=user.id, organization_id=organization.id, role="owner"))
    db.commit()
    send_code(db, user, "verify_email")
    set_cookie(response, create_session(db, user))
    return {"id": str(user.id), "email": user.email, "is_admin": False, "system_role": user.system_role}


@router.post("/login")
def login(data: LoginInput, response: Response, db: DbSession = Depends(get_db)):
    email = str(data.email).lower()
    email_hash = hashlib.sha256(email.encode()).hexdigest()
    recent = db.scalar(select(func.count(AuthAttempt.id)).where(AuthAttempt.email_hash == email_hash,
                      AuthAttempt.attempted_at > now() - timedelta(minutes=15)))
    if recent >= 10:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many sign-in attempts. Try again later.")
    user = db.scalar(select(User).where(User.email == email))
    if user is None or not password_hash.verify(data.password, user.password_hash):
        db.add(AuthAttempt(email_hash=email_hash))
        db.commit()
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid email or password")
    db.execute(delete(AuthAttempt).where(AuthAttempt.email_hash == email_hash))
    db.commit()
    set_cookie(response, create_session(db, user))
    return {"id": str(user.id), "email": user.email,
            "is_admin": user.system_role != "customer", "system_role": user.system_role}


@router.post("/logout")
def logout(request: Request, response: Response, db: DbSession = Depends(get_db)):
    token = request.cookies.get(COOKIE_NAME)
    if token:
        session = db.scalar(select(Session).where(Session.token_hash == token_digest(token)))
        if session:
            db.delete(session)
            db.commit()
    response.delete_cookie(COOKIE_NAME, path="/")
    return {"ok": True}


@router.get("/me")
def me(user: User = Depends(get_user), db: DbSession = Depends(get_db)):
    organizations = db.scalars(select(Organization).join(Membership).where(Membership.user_id == user.id))
    return {"id": str(user.id), "email": user.email, "full_name": user.full_name,
            "email_verified": user.email_verified_at is not None,
            "is_admin": user.system_role != "customer", "system_role": user.system_role,
            "organizations": [{"id": str(row.id), "name": row.name, "country": row.country,
                               "status": row.status, "suspension_reason": row.suspension_reason,
                               "billing_street": row.billing_street, "billing_postal_code": row.billing_postal_code,
                               "billing_city": row.billing_city, "vat_id": row.vat_id} for row in organizations]}


@router.post("/verify-email/send", status_code=202)
def resend_verification(user: User = Depends(get_user), db: DbSession = Depends(get_db)):
    if user.email_verified_at:
        raise HTTPException(409, "Email already verified")
    send_code(db, user, "verify_email")
    return {"queued": True}


@router.post("/verify-email")
def verify_email(data: CodeInput, user: User = Depends(get_user), db: DbSession = Depends(get_db)):
    if user.email_verified_at:
        return {"email_verified": True}
    codes.consume(db, user, "verify_email", data.code)
    user.email_verified_at = now()
    db.commit()
    return {"email_verified": True}


@router.post("/password-reset/request", status_code=202)
def request_password_reset(data: ResetRequestInput, db: DbSession = Depends(get_db)):
    """Always answers the same way so the response does not reveal whether an account exists."""
    user = db.scalar(select(User).where(User.email == str(data.email).lower()))
    if user is not None:
        try:
            send_code(db, user, "reset_password")
        except HTTPException:
            db.rollback()
    return {"queued": True}


@router.post("/password-reset/confirm")
def confirm_password_reset(data: ResetConfirmInput, db: DbSession = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == str(data.email).lower()))
    if user is None:
        raise HTTPException(400, "The code is invalid or has expired")
    codes.consume(db, user, "reset_password", data.code)
    user.password_hash = password_hash.hash(data.new_password)
    # Receiving the code proves control of the mailbox, so the address counts as verified.
    user.email_verified_at = user.email_verified_at or now()
    db.execute(delete(Session).where(Session.user_id == user.id))
    db.commit()
    return {"password_reset": True}

