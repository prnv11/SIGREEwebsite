"""
Email sending. Uses SMTP if configured via env vars; otherwise prints to
console so the app never crashes in dev when SMTP isn't set up yet.
"""
import os
import smtplib
from email.message import EmailMessage

SMTP_HOST = os.getenv("SMTP_HOST")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USER = os.getenv("SMTP_USER")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")
FROM_EMAIL = os.getenv("FROM_EMAIL", "noreply@sigree.local")
OWNER_EMAIL = os.getenv("OWNER_EMAIL", "")
CULTURAL_SECRETARY_EMAIL = os.getenv("CULTURAL_SECRETARY_EMAIL", "")


def send_email(to: str, subject: str, body: str) -> None:
    if not to:
        return
    if not SMTP_HOST:
        print(f"[email_service:DEV MODE] To: {to} | Subject: {subject}\n{body}\n")
        return

    msg = EmailMessage()
    msg["From"] = FROM_EMAIL
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)

    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as server:
        server.starttls()
        server.login(SMTP_USER, SMTP_PASSWORD)
        server.send_message(msg)


def notify_core_and_ec(recipients: list[str], subject: str, body: str) -> None:
    for email in recipients:
        send_email(email, subject, body)
