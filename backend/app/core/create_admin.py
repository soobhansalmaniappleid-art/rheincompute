import sys

from sqlalchemy import select

from app.auth.security import password_hash
from app.core.config import settings
from app.core.database import SessionLocal
from app.core.models import User


def main():
    if not settings.admin_email or not settings.admin_password or len(settings.admin_password) < 16:
        sys.exit("Set ADMIN_EMAIL and a unique ADMIN_PASSWORD of at least 16 characters")
    with SessionLocal() as db:
        email = settings.admin_email.lower()
        user = db.scalar(select(User).where(User.email == email))
        if user:
            sys.exit("Admin email already exists; refusing to change an existing account")
        db.add(User(email=email, full_name="RheinCompute Administrator", password_hash=password_hash.hash(settings.admin_password), is_admin=True, system_role="super_admin"))
        db.commit()
    print("Administrator created")


if __name__ == "__main__":
    main()
