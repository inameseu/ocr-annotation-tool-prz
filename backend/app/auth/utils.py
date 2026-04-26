import secrets
import smtplib
from datetime import datetime, timezone
from email.mime.text import MIMEText

import jwt

from app.auth.exceptions import InvalidToken
from app.config import settings


def create_jwt(user_uuid: str) -> str:
    now = datetime.now(tz=timezone.utc)
    payload = {
        "sub": user_uuid,
        "iat": now.timestamp(),
        "exp": (now.timestamp() + settings.JWT_EXP_MINUTES * 60),
    }
    return jwt.encode(payload, settings.JWT_SECRET, algorithm=settings.JWT_ALG)


def decode_jwt(token: str) -> dict:
    try:
        return jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALG])
    except jwt.ExpiredSignatureError:
        raise InvalidToken()
    except jwt.PyJWTError:
        raise InvalidToken()


def generate_magic_token() -> str:
    return secrets.token_urlsafe(32)


def send_magic_link_email(to: str, token: str) -> None:
    link = f"{settings.APP_URL}/auth/verify?token={token}"
    body = f"Click the link below to log in (valid for {settings.MAGIC_LINK_EXP_MINUTES} minutes):\n\n{link}\n\nIf you didn't request this, ignore this email."

    msg = MIMEText(body)
    msg["Subject"] = "Your login link"
    msg["From"] = settings.EMAIL_FROM
    msg["To"] = to

    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
        server.starttls()
        server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
        server.sendmail(settings.EMAIL_FROM, to, msg.as_string())
