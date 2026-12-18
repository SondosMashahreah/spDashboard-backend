import os
import smtplib
import ssl
from email.message import EmailMessage
from urllib.parse import urlsplit

from app.core.config import FRONTEND_URL


def send_code(address: str, code: str):
    host = os.getenv("SMTP_HOST", "127.0.0.1")
    local = host in {"127.0.0.1", "localhost"}
    if local and urlsplit(FRONTEND_URL).hostname not in {"localhost", "127.0.0.1"}:
        raise OSError("Local verification inbox is restricted to development")
    message = EmailMessage()
    message["Subject"] = "Solynk | رمز تفعيل حسابك"
    sender = os.getenv("SMTP_FROM", "no-reply@solynk.local")
    message["From"] = "no-reply@solynk.local" if local and sender.endswith(".local") else sender
    message["To"] = address
    message.set_content(f"رمز التحقق الخاص بك هو {code}\nصالح لمدة 10 دقائق. لا تشاركه مع أحد.")
    with smtplib.SMTP(host, int(os.getenv("SMTP_PORT", "11025")), timeout=8) as smtp:
        if not local:
            smtp.starttls(context=ssl.create_default_context())
            smtp.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
        smtp.send_message(message)
