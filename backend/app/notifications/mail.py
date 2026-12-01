"""Transactional email through an authenticated SMTP relay, sent by the worker from an outbox."""
import logging
import smtplib
import ssl
from datetime import timedelta
from email.message import EmailMessage

from sqlalchemy import select

from app.core.config import settings
from app.core.models import EmailOutbox, now

logger = logging.getLogger("rheincompute.mail")
MAX_ATTEMPTS = 5
# Every queued message carries a 15-minute code; older ones are useless and are not sent.
MAX_AGE = timedelta(minutes=15)


def configured():
    return bool(settings.smtp_host and settings.smtp_username and settings.smtp_password and settings.mail_from)


def queue(db, recipient, subject, body):
    db.add(EmailOutbox(recipient=recipient, subject=subject, body=body))


def _send(item):
    message = EmailMessage()
    message["From"], message["To"], message["Subject"] = settings.mail_from, item.recipient, item.subject
    message.set_content(item.body)
    context = ssl.create_default_context()
    if settings.smtp_port == 465:
        with smtplib.SMTP_SSL(settings.smtp_host, 465, context=context, timeout=20) as client:
            client.login(settings.smtp_username, settings.smtp_password)
            client.send_message(message)
    else:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20) as client:
            client.starttls(context=context)
            client.login(settings.smtp_username, settings.smtp_password)
            client.send_message(message)


def send_pending(db, limit=20):
    """Worker step. Sent bodies are cleared so codes do not linger in the database."""
    if not configured():
        return 0
    sent = 0
    items = list(db.scalars(select(EmailOutbox).where(EmailOutbox.status == "queued")
                            .order_by(EmailOutbox.created_at).limit(limit).with_for_update(skip_locked=True)))
    for item in items:
        if item.created_at < now() - MAX_AGE:
            item.status, item.body = "expired", ""
            db.commit()
            continue
        item.attempts += 1
        try:
            _send(item)
        except (OSError, smtplib.SMTPException) as error:
            item.last_error = type(error).__name__
            if item.attempts >= MAX_ATTEMPTS:
                item.status, item.body = "failed", ""
            logger.warning("Email %s not sent (%s)", item.id, item.last_error)
        else:
            item.status, item.body, item.sent_at, sent = "sent", "", now(), sent + 1
        db.commit()
    return sent
