from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app import models
from app.otp_service import create_and_send_otp, verify_otp, hash_otp


@pytest.fixture()
def db_session():
    engine = create_engine("sqlite:///:memory:")
    models.Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    session = Session()
    try:
        yield session
    finally:
        session.close()


def test_otp_is_hashed(db_session):
    result = create_and_send_otp("user@example.com", "email_verification", db=db_session)
    otp_record = db_session.query(models.OTPVerification).filter(models.OTPVerification.id == result["id"]).first()

    assert otp_record is not None
    assert otp_record.otp_hash != ""
    assert otp_record.otp_hash != "123456"
    assert len(otp_record.otp_hash) == 64


def test_otp_expires(db_session):
    result = create_and_send_otp("user@example.com", "email_verification", db=db_session)
    otp_record = db_session.query(models.OTPVerification).filter(models.OTPVerification.id == result["id"]).first()
    otp_record.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
    db_session.commit()

    assert verify_otp("user@example.com", "email_verification", "000000", db=db_session) is False


def test_wrong_otp_increases_attempts(db_session):
    create_and_send_otp("user@example.com", "password_reset", db=db_session)

    assert verify_otp("user@example.com", "password_reset", "000000", db=db_session) is False

    otp_record = db_session.query(models.OTPVerification).filter(models.OTPVerification.email == "user@example.com").first()
    assert otp_record.attempts == 1


def test_correct_otp_consumes_otp(db_session):
    result = create_and_send_otp("user@example.com", "email_verification", db=db_session)
    otp_record = db_session.query(models.OTPVerification).filter(models.OTPVerification.id == result["id"]).first()
    otp_value = "123456"
    otp_record.otp_hash = hash_otp(otp_value)
    db_session.commit()

    assert verify_otp("user@example.com", "email_verification", otp_value, db=db_session) is True
    otp_record = db_session.query(models.OTPVerification).filter(models.OTPVerification.id == result["id"]).first()
    assert otp_record.consumed_at is not None


def test_console_provider_does_not_crash(monkeypatch):
    from app import email_service

    monkeypatch.setenv("EMAIL_PROVIDER", "console")
    email_service.send_email("Subject", "Body", "user@example.com")
