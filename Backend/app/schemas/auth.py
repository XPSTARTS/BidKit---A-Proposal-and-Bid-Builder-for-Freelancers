from datetime import datetime

from pydantic import BaseModel, EmailStr, Field


class GoogleAuthRequest(BaseModel):
    id_token: str


class AdminLoginRequest(BaseModel):
    email: EmailStr
    password: str

class GitHubAuthRequest(BaseModel):
    code: str = Field(..., min_length=4, description="Temporary OAuth code from GitHub callback")
    redirect_uri: str | None = None


class QuotaStatus(BaseModel):
    plan_tier: str
    hourly_used: int
    hourly_limit: int
    daily_used: int
    daily_limit: int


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