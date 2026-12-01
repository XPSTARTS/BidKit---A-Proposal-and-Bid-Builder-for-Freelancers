from datetime import datetime

from pydantic import BaseModel, Field

from app.models.user import PlanTier


class AdminOverviewResponse(BaseModel):
    total_users: int
    freelancer_count: int
    premium_users_count: int
    free_users_count: int
    total_clients: int
    total_proposals: int
    ai_generations_last_24h: int


class AdminUserSummary(BaseModel):
    id: int
    name: str
    email: str
    avatar_url: str | None
    role: str
    plan_tier: str
    is_active: bool
    client_count: int
    proposal_count: int
    hourly_ai_used: int
    daily_ai_used: int
    created_at: datetime


class AdminUserPlanUpdate(BaseModel):
    plan_tier: PlanTier | None = None
    is_active: bool | None = None


class AdminClientDetail(BaseModel):
    id: int
    name: str
    email: str
    company: str | None
    phone: str | None
    notes: str | None
    proposal_count: int
    freelancer_id: int
    freelancer_name: str
    freelancer_email: str
    created_at: datetime
    updated_at: datetime


class AdminTemplateCreate(BaseModel):
    slug: str = Field(..., min_length=3, max_length=60, pattern=r"^[a-z0-9-]+$")
    name: str = Field(..., min_length=3, max_length=100)
    category: str = Field(..., min_length=3, max_length=80)
    description: str = Field(..., min_length=5, max_length=500)
    layout_file: str = Field(
        default="executive_slate.html",
        description="Must match an existing A4 HTML layout file in templates_html/.",
    )
    default_accent_color: str = Field(default="#0F172A", pattern=r"^#[0-9A-Fa-f]{6}$")
    is_active: bool = True


class AdminTemplateUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=3, max_length=100)
    category: str | None = Field(default=None, min_length=3, max_length=80)
    description: str | None = Field(default=None, min_length=5, max_length=500)
    default_accent_color: str | None = Field(default=None, pattern=r"^#[0-9A-Fa-f]{6}$")
    is_active: bool | None = None