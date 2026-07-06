import os
import random
import hashlib
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy.orm import Session
from app import models
from app.email_service import send_email


def generate_otp(length: int = 6) -> str:
    return f"{random.randint(10 ** (length - 1), (10 ** length) - 1):0{length}d}"


def hash_otp(otp: str) -> str:
    return hashlib.sha256(otp.encode("utf-8")).hexdigest()


def verify_otp_hash(candidate: str, stored_hash: str) -> bool:
    return hash_otp(candidate) == stored_hash


def _ensure_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _invalidate_existing_otps(db: Session, email: str, purpose: str) -> None:
    active_otps = (
        db.query(models.OTPVerification)
        .filter(models.OTPVerification.email == email)
        .filter(models.OTPVerification.purpose == purpose)
        .filter(models.OTPVerification.consumed_at.is_(None))
        .all()
    )
    for otp_record in active_otps:
        otp_record.consumed_at = datetime.now(timezone.utc)
    db.commit()


def create_and_send_otp(email: str, purpose: str, db: Session | None = None) -> dict:
    if db is None:
        from app.database import SessionLocal
        db = SessionLocal()

    email = email.strip().lower()
    purpose = purpose.strip().lower()

    if purpose not in {"email_verification", "password_reset"}:
        raise ValueError("Unsupported OTP purpose")

    _invalidate_existing_otps(db, email, purpose)

    expiry_minutes = int(os.getenv("OTP_EXPIRY_MINUTES", "10"))
    otp = generate_otp()
    otp_record = models.OTPVerification(
        email=email,
        purpose=purpose,
        otp_hash=hash_otp(otp),
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=expiry_minutes),
        attempts=0,
        max_attempts=5,
        resend_count=0,
        last_sent_at=datetime.now(timezone.utc),
    )
    db.add(otp_record)
    db.commit()
    db.refresh(otp_record)

    subject = "Your MedResearchOps verification code"
    if purpose == "password_reset":
        subject = "Your MedResearchOps password reset code"
    body = f"Your OTP is: {otp}\nIt expires in {expiry_minutes} minutes."
    send_email(subject=subject, body=body, to_email=email)

    return {
        "id": otp_record.id,
        "email": otp_record.email,
        "purpose": otp_record.purpose,
        "expires_at": otp_record.expires_at,
        "attempts": otp_record.attempts,
        "max_attempts": otp_record.max_attempts,
    }


def verify_otp(email: str, purpose: str, otp: str, db: Session | None = None) -> bool:
    if db is None:
        from app.database import SessionLocal
        db = SessionLocal()

    email = email.strip().lower()
    purpose = purpose.strip().lower()

    otp_record = (
        db.query(models.OTPVerification)
        .filter(models.OTPVerification.email == email)
        .filter(models.OTPVerification.purpose == purpose)
        .filter(models.OTPVerification.consumed_at.is_(None))
        .order_by(models.OTPVerification.created_at.desc())
        .first()
    )

    if not otp_record:
        return False

    expires_at = _ensure_utc(otp_record.expires_at)
    current_time = datetime.now(timezone.utc)

    if otp_record.attempts >= otp_record.max_attempts:
        otp_record.consumed_at = current_time
        db.commit()
        return False

    if expires_at < current_time:
        otp_record.consumed_at = current_time
        db.commit()
        return False

    otp_record.attempts += 1
    if verify_otp_hash(otp, otp_record.otp_hash):
        otp_record.consumed_at = current_time
        db.commit()
        return True

    db.commit()
    return False
