import os

os.environ["DATABASE_URL"] = os.getenv(
    "TEST_DATABASE_URL",
    "postgresql+psycopg2://labflow:labflow@localhost:5432/labflow_test",
)

import pytest
from fastapi.testclient import TestClient

from app import models
from app.auth import create_token, hash_password
from app.database import Base, SessionLocal, engine
from app.main import app


@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


def token_for(role):
    db = SessionLocal()
    try:
        user = models.User(
            username=f"{role}-user",
            password_hash=hash_password("pass-12345"),
            role=role,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        return create_token(user)
    finally:
        db.close()


def signed_client(role):
    c = TestClient(app)
    c.headers["Authorization"] = f"Bearer {token_for(role)}"
    return c


@pytest.fixture
def anon():
    return TestClient(app)


@pytest.fixture
def client():
    return signed_client("admin")


@pytest.fixture
def as_role():
    return signed_client