import re
from datetime import timedelta
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.models import EmailOutbox, User, VerificationCode, now
from app.main import app
from tests.helpers import post


def latest_code(database, email):
    with Session(bind=database, join_transaction_mode="create_savepoint") as db:
        body = db.scalars(select(EmailOutbox.body).where(EmailOutbox.recipient == email)
                          .order_by(EmailOutbox.created_at.desc())).first()
        return re.search(r"\b(\d{6})\b", body).group(1)


def age_codes(database, email):
    # Lets a test request another code without waiting for the resend interval.
    with Session(bind=database, join_transaction_mode="create_savepoint") as db:
        user_id = db.scalar(select(User.id).where(User.email == email))
        db.execute(update(VerificationCode).where(VerificationCode.user_id == user_id)
                   .values(created_at=now() - timedelta(minutes=2)))
        db.commit()


def register(client):
    email = f"{uuid4().hex}@example.org"
    response = post(client, "/auth/register", {"full_name": "Code Tester", "email": email,
                                                "password": "local-code-password-123", "company_name": "Codes " + uuid4().hex[:6],
                                                "country": "DE"})
    assert response.status_code == 201, response.text
    return email


def test_registration_requires_email_code_before_buying(database):
    with TestClient(app, base_url="https://testserver") as client:
        email = register(client)
        assert client.get("/api/v1/auth/me").json()["email_verified"] is False
        code = latest_code(database, email)
        with Session(bind=database, join_transaction_mode="create_savepoint") as db:
            stored = db.scalar(select(VerificationCode.code_hash).join(User).where(User.email == email))
            assert code not in stored
        organization_id = client.get("/api/v1/auth/me").json()["organizations"][0]["id"]
        blocked = post(client, "/customer/credits/checkout", {"organization_id": organization_id, "amount_eur": 50})
        assert blocked.status_code == 403

        wrong = "000000" if code != "000000" else "111111"
        assert post(client, "/auth/verify-email", {"code": wrong}).status_code == 400
        assert post(client, "/auth/verify-email/send", {}).status_code == 429  # within the resend interval
        assert post(client, "/auth/verify-email", {"code": code}).status_code == 200
        assert client.get("/api/v1/auth/me").json()["email_verified"] is True
        assert post(client, "/auth/verify-email", {"code": code}).status_code == 200  # idempotent once verified


def test_code_locks_after_five_wrong_attempts(database):
    with TestClient(app, base_url="https://testserver") as client:
        email = register(client)
        code = latest_code(database, email)
        wrong = "000000" if code != "000000" else "111111"
        for _ in range(5):
            assert post(client, "/auth/verify-email", {"code": wrong}).status_code == 400
        assert post(client, "/auth/verify-email", {"code": code}).status_code == 400


def test_password_reset_does_not_reveal_accounts_and_ends_sessions(database):
    with TestClient(app, base_url="https://testserver") as owner, TestClient(app, base_url="https://testserver") as visitor:
        email = register(owner)
        unknown = post(visitor, "/auth/password-reset/request", {"email": "nobody-" + email})
        known = post(visitor, "/auth/password-reset/request", {"email": email})
        assert unknown.status_code == known.status_code == 202 and unknown.json() == known.json()
        code = latest_code(database, email)
        bad = {"email": email, "code": "000000" if code != "000000" else "111111", "new_password": "a-brand-new-password-42"}
        assert post(visitor, "/auth/password-reset/confirm", bad).status_code == 400
        reset = post(visitor, "/auth/password-reset/confirm", {**bad, "code": code})
        assert reset.status_code == 200
        assert owner.get("/api/v1/auth/me").status_code == 401  # existing session revoked
        assert post(visitor, "/auth/login", {"email": email, "password": "local-code-password-123"}).status_code == 401
        assert post(visitor, "/auth/login", {"email": email, "password": "a-brand-new-password-42"}).status_code == 200
        assert visitor.get("/api/v1/auth/me").json()["email_verified"] is True
        age_codes(database, email)
        assert post(visitor, "/auth/password-reset/confirm", {**bad, "code": code}).status_code == 400  # single use


def test_outbox_sends_once_and_clears_bodies(database, monkeypatch):
    from app.core.config import settings
    from app.notifications import mail
    sent = []
    monkeypatch.setattr(mail, "_send", lambda item: sent.append((item.recipient, item.body)))
    with Session(bind=database, join_transaction_mode="create_savepoint") as db:
        mail.queue(db, "outbox@example.org", "Subject", "Body 123456")
        mail.queue(db, "stale@example.org", "Subject", "Old 654321")
        db.commit()
        db.execute(update(EmailOutbox).where(EmailOutbox.recipient == "stale@example.org")
                   .values(created_at=now() - timedelta(hours=1)))
        db.commit()
        assert mail.send_pending(db) == 0  # SMTP not configured: stays queued
        for name, value in {"smtp_host": "smtp.example.org", "smtp_username": "user", "smtp_password": "secret",
                            "mail_from": "RheinCompute <noreply@example.org>"}.items():
            monkeypatch.setattr(settings, name, value)
        assert mail.send_pending(db) >= 1 and mail.send_pending(db) == 0
        item = db.scalar(select(EmailOutbox).where(EmailOutbox.recipient == "outbox@example.org"))
        assert item.status == "sent" and item.body == "" and ("outbox@example.org", "Body 123456") in sent
        stale = db.scalar(select(EmailOutbox).where(EmailOutbox.recipient == "stale@example.org"))
        assert stale.status == "expired" and stale.body == "" and all(to != "stale@example.org" for to, _ in sent)
