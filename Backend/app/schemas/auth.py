from datetime import datetime

from pydantic import BaseModel, EmailStr, Field, field_validator


class GoogleAuthRequest(BaseModel):
    id_token: str = Field(..., min_length=10, description="Google OAuth ID token")

    @field_validator("id_token")
    @classmethod
    def _strip_id_token(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 10:
            raise ValueError("id_token must not be blank.")
        return cleaned


class AdminLoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=256)

    @field_validator("email")
    @classmethod
    def _normalize_email(cls, value: EmailStr) -> str:
        return str(value).strip().lower()


class GitHubAuthRequest(BaseModel):
    code: str = Field(..., min_length=4, max_length=256, description="Temporary OAuth code from GitHub callback")
    redirect_uri: str | None = Field(default=None, max_length=512)

    @field_validator("code")
    @classmethod
    def _strip_code(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 4:
            raise ValueError("OAuth code must be at least 4 characters.")
        return cleaned


class QuotaStatus(BaseModel):
    plan_tier: str
    hourly_used: int = Field(ge=0)
    hourly_limit: int = Field(ge=0)
    daily_used: int = Field(ge=0)
    daily_limit: int = Field(ge=0)


class UserResponse(BaseModel):
    id: int
    email: str
    name: str
    avatar_url: str | None
    role: str
    plan_tier: str
    is_active: bool
    created_at: datetime
    quota: QuotaStatus | None = None

    model_config = {"from_attributes": True}


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class MockPaymentNotificationResponse(BaseModel):
    status: str
    invoice_id: str
    plan_tier: str
    notification_sent_to: str
    message: str
    user: UserResponse