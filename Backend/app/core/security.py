import requests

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

def exchange_github_oauth_code(
    code: str, redirect_uri: str | None = None
) -> dict[str, str | None]:
    """Exchanges a GitHub OAuth authorization code for verified user profile details."""
    if not settings.GITHUB_CLIENT_ID or not settings.GITHUB_CLIENT_SECRET:
        raise AuthenticationError("GitHub OAuth is not configured on the server.")

    try:
        token_res = requests.post(
            "https://github.com/login/oauth/access_token",
            headers={"Accept": "application/json"},
            json={
                "client_id": settings.GITHUB_CLIENT_ID,
                "client_secret": settings.GITHUB_CLIENT_SECRET,
                "code": code,
                "redirect_uri": redirect_uri or settings.GITHUB_REDIRECT_URI,
            },
            timeout=10,
        )
        token_data = token_res.json()
    except Exception as exc:
        raise AuthenticationError(
            "Failed to communicate with GitHub OAuth.",
            details={"reason": str(exc)},
        ) from exc

    gh_token = token_data.get("access_token")
    if not gh_token:
        raise AuthenticationError(
            token_data.get("error_description") or "Invalid or expired GitHub authorization code."
        )

    api_headers = {
        "Authorization": f"Bearer {gh_token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    try:
        user_res = requests.get("https://api.github.com/user", headers=api_headers, timeout=10)
        if user_res.status_code != 200:
            raise AuthenticationError("Could not retrieve GitHub user profile.")
        user_data = user_res.json()

        email: str | None = user_data.get("email")
        if not email:
            emails_res = requests.get(
                "https://api.github.com/user/emails", headers=api_headers, timeout=10
            )
            if emails_res.status_code == 200:
                emails = emails_res.json()
                primary_verified = next(
                    (e["email"] for e in emails if e.get("primary") and e.get("verified")),
                    None,
                )
                any_verified = next(
                    (e["email"] for e in emails if e.get("verified")),
                    None,
                )
                email = primary_verified or any_verified
    except AuthenticationError:
        raise
    except Exception as exc:
        raise AuthenticationError(
            "Failed to fetch GitHub user profile.",
            details={"reason": str(exc)},
        ) from exc

    if not email:
        raise AuthenticationError(
            "Your GitHub account does not have a verified email address."
        )

    github_id = str(user_data.get("id", "")).strip()
    if not github_id:
        raise AuthenticationError("GitHub profile did not return a valid user ID.")

    display_name = (
        user_data.get("name") or user_data.get("login") or email.split("@")[0]
    ).strip()

    return {
        "github_id": github_id,
        "email": email.lower(),
        "name": display_name,
        "avatar_url": user_data.get("avatar_url"),
    }