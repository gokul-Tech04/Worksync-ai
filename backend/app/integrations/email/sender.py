"""Async email sender using aiosmtplib."""
import aiosmtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from app.core.config import settings


async def send_email(
    to_email: str,
    to_name: str,
    subject: str,
    body: str,
    html_body: str = None,
) -> bool:
    """Send an email via SMTP. Returns True on success, False on failure."""
    if not settings.SMTP_USERNAME:
        print(f"[EMAIL SKIP] No SMTP configured. Would send to {to_email}: {subject}")
        return False

    try:
        message = MIMEMultipart("alternative")
        message["From"] = f"{settings.SMTP_FROM_NAME} <{settings.SMTP_FROM_EMAIL}>"
        message["To"] = f"{to_name} <{to_email}>"
        message["Subject"] = subject

        message.attach(MIMEText(body, "plain"))
        if html_body:
            message.attach(MIMEText(html_body, "html"))

        await aiosmtplib.send(
            message,
            hostname=settings.SMTP_HOST,
            port=settings.SMTP_PORT,
            username=settings.SMTP_USERNAME,
            password=settings.SMTP_PASSWORD,
            use_tls=settings.SMTP_TLS,
        )
        return True
    except Exception as e:
        print(f"[EMAIL ERROR] Failed to send to {to_email}: {e}")
        return False
