import os
import smtplib
from email.message import EmailMessage
from typing import Optional


def send_email(subject: str, body: str, to_email: str, from_email: Optional[str] = None) -> None:
    provider = os.getenv("EMAIL_PROVIDER", "console").strip().lower()
    from_email = from_email or os.getenv("SMTP_FROM_EMAIL", "no-reply@medresearchops.local")

    if provider == "console":
        print("[EMAIL][console]")
        print(f"To: {to_email}")
        print(f"Subject: {subject}")
        print(body)
        return

    if provider == "smtp":
        host = os.getenv("SMTP_HOST", "").strip()
        port = int(os.getenv("SMTP_PORT", "587"))
        username = os.getenv("SMTP_USERNAME", "").strip()
        password = os.getenv("SMTP_PASSWORD", "").strip()

        if not host:
            raise RuntimeError("SMTP_HOST is not configured")

        message = EmailMessage()
        message["Subject"] = subject
        message["From"] = from_email
        message["To"] = to_email
        message.set_content(body)

        with smtplib.SMTP(host, port) as smtp:
            if username and password:
                smtp.starttls()
                smtp.login(username, password)
            smtp.send_message(message)
        return

    raise RuntimeError(f"Unsupported email provider: {provider}")
