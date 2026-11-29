from datetime import datetime, timedelta, timezone
from typing import Any

import bcrypt
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token as google_id_token
from jose import JWTError, jwt

from app.core.config import settings
from app.core.exceptions import AuthenticationError


def hash_password(plain_password: str) -> str:
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(plain_password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return bcrypt.checkpw(
        plain_password.encode("utf-8"),
        hashed_password.encode("utf-8"),
    )


def create_access_token(user_id: int, role: str, plan_tier: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {
        "sub": str(user_id),
        "role": role,
        "plan_tier": plan_tier,
        "type": "access",
        "exp": expire,
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_refresh_token(user_id: int) -> str:
    expire = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    payload = {
        "sub": str(user_id),
        "type": "refresh",
        "exp": expire,
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def decode_token(token: str, expected_type: str = "access") -> dict[str, Any]:
    try:
        payload = jwt.decode(token, settings.JWT_SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])
    except JWTError as exc:
        raise AuthenticationError("Invalid or expired session token.") from exc

    if payload.get("type") != expected_type or "sub" not in payload:
        raise AuthenticationError("Malformed token payload.")
    return payload


def verify_google_oauth_token(raw_id_token: str) -> dict[str, Any]:
    if not settings.GOOGLE_CLIENT_ID:
        raise AuthenticationError("Google OAuth Client ID is not configured on the server.")
    try:
        id_info = google_id_token.verify_oauth2_token(
            raw_id_token,
            google_requests.Request(),
            settings.GOOGLE_CLIENT_ID,
        )
    except ValueError as exc:
        raise AuthenticationError("Invalid or expired Google OAuth credential.") from exc

    if not id_info.get("email_verified"):
        raise AuthenticationError("Google account email must be verified.")

    return {
        "google_sub": id_info["sub"],
        "email": id_info["email"].lower(),
        "name": id_info.get("name") or id_info["email"].split("@")[0],
        "avatar_url": id_info.get("picture"),
    }