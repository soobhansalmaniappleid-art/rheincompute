import os

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.models import Base
from app.main import app


@pytest.fixture
def database():
    url = os.environ.get("TEST_DATABASE_URL", "")
    if not url or not url.rsplit("/", 1)[-1].endswith("_test"):
        pytest.fail("TEST_DATABASE_URL must point to a disposable database ending in _test")
    engine = create_engine(url)
    Base.metadata.create_all(engine)
    connection = engine.connect()
    transaction = connection.begin()

    def override_db():
        with Session(bind=connection, join_transaction_mode="create_savepoint", expire_on_commit=False) as session:
            yield session

    app.dependency_overrides[get_db] = override_db
    try:
        yield connection
    finally:
        app.dependency_overrides.clear()
        transaction.rollback()
        connection.close()
        engine.dispose()

from uuid import uuid4
from fastapi.testclient import TestClient
from app.auth.security import password_hash
from app.core.models import User
from tests.helpers import post


@pytest.fixture
def administrator(database):
    email = f"admin-{uuid4().hex}@example.org"
    with Session(bind=database, join_transaction_mode="create_savepoint") as db:
        user = User(email=email, full_name="Operations Admin", system_role="admin",
                    password_hash=password_hash.hash("local-admin-password-123"))
        db.add(user); db.commit()
        user_id = user.id
    with TestClient(app, base_url="https://testserver") as client:
        assert post(client, "/auth/login", {"email": email, "password": "local-admin-password-123"}).status_code == 200
        yield client, user_id
