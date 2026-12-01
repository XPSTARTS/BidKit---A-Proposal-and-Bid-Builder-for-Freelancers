from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel

from app.schemas.auth import QuotaStatus


class FollowUpProposalItem(BaseModel):
    id: int
    title: str
    client_name: str
    client_email: str
    company: str | None
    total: Decimal
    sent_at: datetime
    days_since_sent: int


class RecentProposalItem(BaseModel):
    id: int
    title: str
    client_name: str
    status: str
    total: Decimal
    updated_at: datetime
    needs_followup: bool


class DashboardStatsResponse(BaseModel):
    total_proposals: int
    draft_count: int
    exported_count: int
    sent_count: int
    won_count: int
    lost_count: int
    followup_required_count: int
    total_clients: int
    pipeline_value: Decimal
    won_revenue: Decimal
    win_rate_percent: float
    followup_proposals: list[FollowUpProposalItem]
    recent_proposals: list[RecentProposalItem]
    quota: QuotaStatus