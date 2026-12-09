from fastapi import APIRouter, Cookie, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.auth import (
    AdminLoginRequest,
    AuthTokenResponse,
    GitHubAuthRequest,
    GoogleAuthRequest,
    MockPaymentNotificationResponse,
    UserResponse,
)
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])

REFRESH_COOKIE_NAME = "bidkit_refresh_token"


def _set_refresh_cookie(response: Response, refresh_token: str) -> None:
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=refresh_token,
        httponly=True,
        secure=settings.ENVIRONMENT == "production",
        samesite="lax",
        max_age=settings.REFRESH_TOKEN_EXPIRE_DAYS * 86400,
        path="/api/v1/auth",
    )


@router.post("/google", response_model=AuthTokenResponse)
def google_oauth_login(
    body: GoogleAuthRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthTokenResponse:
    access_token, refresh_token, user_dto = AuthService(db).login_with_google(body.id_token)
    _set_refresh_cookie(response, refresh_token)
    return AuthTokenResponse(access_token=access_token, user=user_dto)


@router.post("/github", response_model=AuthTokenResponse)
def login_with_github(
    body: GitHubAuthRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthTokenResponse:
    access_token, refresh_token, user_dto = AuthService(db).login_with_github(
        body.code, body.redirect_uri
    )
    _set_refresh_cookie(response, refresh_token)
    return AuthTokenResponse(access_token=access_token, user=user_dto)


@router.post("/admin/login", response_model=AuthTokenResponse)
def owner_admin_login(
    body: AdminLoginRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthTokenResponse:
    access_token, refresh_token, user_dto = AuthService(db).login_owner_admin(body.email, body.password)
    _set_refresh_cookie(response, refresh_token)
    return AuthTokenResponse(access_token=access_token, user=user_dto)


@router.post("/refresh", response_model=AuthTokenResponse)
def refresh_access_token(
    response: Response,
    bidkit_refresh_token: str | None = Cookie(default=None),
    db: Session = Depends(get_db),
) -> AuthTokenResponse:
    if not bidkit_refresh_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token cookie is missing.",
        )
    response.headers["Cache-Control"] = "no-store"
    access_token, user_dto = AuthService(db).refresh_session(bidkit_refresh_token)
    return AuthTokenResponse(access_token=access_token, user=user_dto)


@router.post("/logout")
def logout(response: Response) -> dict[str, str]:
    response.headers["Cache-Control"] = "no-store"
    response.delete_cookie(key=REFRESH_COOKIE_NAME, path="/api/v1/auth")
    return {"message": "Logged out successfully."}


@router.get("/me", response_model=UserResponse)
def get_me(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UserResponse:
    return AuthService(db).build_user_response(current_user)


@router.post("/mock-upgrade", response_model=MockPaymentNotificationResponse)
def mock_upgrade_to_premium(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> MockPaymentNotificationResponse:
    if settings.ENVIRONMENT == "production":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Mock premium upgrades are disabled in production.",
        )
    return AuthService(db).simulate_premium_upgrade(current_user)