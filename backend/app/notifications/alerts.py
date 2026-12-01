"""Operator alerts: everything that needs a human is emailed to administrators."""
from sqlalchemy import select

from app.core.models import User
from app.notifications import mail

ADMIN_URL = "https://rheincompute.de/admin"


def alert_staff(db, subject, body, path=""):
    """Queues one email per administrator; the caller commits."""
    for email in db.scalars(select(User.email).where(User.system_role.in_(("super_admin", "admin")))):
        mail.queue(db, email, f"[RheinCompute alert] {subject}", f"{body}\n\n{ADMIN_URL}{path}")
