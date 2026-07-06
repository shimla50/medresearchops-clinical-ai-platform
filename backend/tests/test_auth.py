import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

os.environ["DATABASE_URL"] = "sqlite:///./test_medops.db"
os.environ["AUTO_CREATE_TABLES"] = "true"
os.environ["SEED_DEMO_USERS"] = "false"
os.environ["JWT_SECRET"] = "test-jwt-secret-for-pytest"

from app.main import app, get_db
from app.database import Base
from app import models
from app.auth import hash_password, decode_access_token, verify_password
from tests.helpers import get_auth_headers

SQLALCHEMY_DATABASE_URL = "sqlite:///./test_medops.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
client = TestClient(app)


@pytest.fixture(autouse=True)
def setup_db():
    app.dependency_overrides[get_db] = override_get_db
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    user = models.User(
        id="u1",
        email="researcher@medops.ai",
        password_hash=hash_password("Password123!"),
        full_name="Sarah Chen",
        role="researcher",
        email_verified=True,
        verified_at=None,
    )
    db.add(user)
    db.commit()
    db.close()
    yield
    Base.metadata.drop_all(bind=engine)


def test_start_registration_sends_otp(monkeypatch):
    monkeypatch.setattr("app.otp_service.generate_otp", lambda length=6: "123456")

    response = client.post(
        "/api/v1/auth/start-registration",
        json={"email": "new@medops.ai"},
    )

    assert response.status_code == 200
    assert response.json()["message"] == "Verification code sent."

    db = TestingSessionLocal()
    user = db.query(models.User).filter(models.User.email == "new@medops.ai").first()
    assert user is not None
    assert user.email_verified is False
    db.close()


def test_verify_registration_otp_returns_registration_token(monkeypatch):
    monkeypatch.setattr("app.otp_service.generate_otp", lambda length=6: "123456")

    client.post(
        "/api/v1/auth/start-registration",
        json={"email": "new@medops.ai"},
    )
    response = client.post(
        "/api/v1/auth/verify-registration-otp",
        json={"email": "new@medops.ai", "otp": "123456"},
    )

    assert response.status_code == 200
    assert "registration_token" in response.json()


def test_complete_registration_creates_verified_user(monkeypatch):
    monkeypatch.setattr("app.otp_service.generate_otp", lambda length=6: "111111")

    client.post(
        "/api/v1/auth/start-registration",
        json={"email": "new@medops.ai"},
    )
    verify_response = client.post(
        "/api/v1/auth/verify-registration-otp",
        json={"email": "new@medops.ai", "otp": "111111"},
    )
    registration_token = verify_response.json()["registration_token"]

    complete_response = client.post(
        "/api/v1/auth/complete-registration",
        json={
            "registration_token": registration_token,
            "full_name": "New Researcher",
            "password": "StrongPass123!",
            "confirm_password": "StrongPass123!",
        },
    )

    assert complete_response.status_code == 200
    db = TestingSessionLocal()
    user = db.query(models.User).filter(models.User.email == "new@medops.ai").first()
    assert user is not None
    assert user.email_verified is True
    assert verify_password("StrongPass123!", user.password_hash) is True
    db.close()


def test_weak_password_is_rejected(monkeypatch):
    monkeypatch.setattr("app.otp_service.generate_otp", lambda length=6: "222222")

    client.post(
        "/api/v1/auth/start-registration",
        json={"email": "new@medops.ai"},
    )
    verify_response = client.post(
        "/api/v1/auth/verify-registration-otp",
        json={"email": "new@medops.ai", "otp": "222222"},
    )
    registration_token = verify_response.json()["registration_token"]

    response = client.post(
        "/api/v1/auth/complete-registration",
        json={
            "registration_token": registration_token,
            "full_name": "New Researcher",
            "password": "weakpass",
            "confirm_password": "weakpass",
        },
    )

    assert response.status_code == 400


def test_login_before_completion_is_rejected(monkeypatch):
    monkeypatch.setattr("app.otp_service.generate_otp", lambda length=6: "333333")

    client.post(
        "/api/v1/auth/start-registration",
        json={"email": "new@medops.ai"},
    )

    response = client.post(
        "/api/v1/auth/token",
        data={"username": "new@medops.ai", "password": "StrongPass123!"},
    )
    assert response.status_code == 403


def test_login_after_completion_works(monkeypatch):
    monkeypatch.setattr("app.otp_service.generate_otp", lambda length=6: "444444")

    client.post(
        "/api/v1/auth/start-registration",
        json={"email": "new@medops.ai"},
    )
    verify_response = client.post(
        "/api/v1/auth/verify-registration-otp",
        json={"email": "new@medops.ai", "otp": "444444"},
    )
    registration_token = verify_response.json()["registration_token"]
    client.post(
        "/api/v1/auth/complete-registration",
        json={
            "registration_token": registration_token,
            "full_name": "New Researcher",
            "password": "StrongPass123!",
            "confirm_password": "StrongPass123!",
        },
    )

    response = client.post(
        "/api/v1/auth/token",
        data={"username": "new@medops.ai", "password": "StrongPass123!"},
    )
    assert response.status_code == 200
    assert decode_access_token(response.json()["access_token"]) is not None


def test_wrong_registration_otp_fails(monkeypatch):
    monkeypatch.setattr("app.otp_service.generate_otp", lambda length=6: "555555")

    client.post(
        "/api/v1/auth/start-registration",
        json={"email": "new@medops.ai"},
    )
    response = client.post(
        "/api/v1/auth/verify-registration-otp",
        json={"email": "new@medops.ai", "otp": "000000"},
    )
    assert response.status_code == 400


def test_password_reset_works_with_verified_otp(monkeypatch):
    monkeypatch.setattr("app.otp_service.generate_otp", lambda length=6: "654321")

    client.post(
        "/api/v1/auth/otp/request",
        json={"email": "researcher@medops.ai", "purpose": "password_reset"},
    )
    response = client.post(
        "/api/v1/auth/password-reset",
        json={"email": "researcher@medops.ai", "otp": "654321", "new_password": "NewPass123!"},
    )

    assert response.status_code == 200
    db = TestingSessionLocal()
    user = db.query(models.User).filter(models.User.email == "researcher@medops.ai").first()
    db.close()
    assert verify_password("NewPass123!", user.password_hash) is True
