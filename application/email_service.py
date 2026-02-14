import os
import smtplib
from email.mime.text import MIMEText


def send_reset_code_email(email: str, code: str) -> bool:
    smtp_host = os.getenv("SMTP_HOST", "").strip()
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER", "").strip()
    smtp_password = os.getenv("SMTP_PASSWORD", "").strip()
    from_email = os.getenv("SMTP_FROM_EMAIL", smtp_user).strip()

    if not smtp_host or not smtp_user or not smtp_password or not from_email:
        return False

    subject = "AI INTERVIEW ANALYZER - Password Reset Code"
    body = (
        "Your password reset verification code is:\n\n"
        f"{code}\n\n"
        "This code expires in 15 minutes.\n"
        "If you did not request a reset, ignore this email."
    )
    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = from_email
    msg["To"] = email

    try:
        with smtplib.SMTP(smtp_host, smtp_port, timeout=20) as server:
            server.starttls()
            server.login(smtp_user, smtp_password)
            server.send_message(msg)
        return True
    except Exception:
        return False

