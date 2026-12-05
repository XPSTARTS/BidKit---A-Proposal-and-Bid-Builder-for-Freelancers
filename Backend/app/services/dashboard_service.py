from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.models.client import Client
from app.models.proposal import Proposal, ProposalStatus
from app.models.user import User
from app.schemas.dashboard import (
    DashboardStatsResponse,
    FollowUpProposalItem,
    RecentProposalItem,
)
from app.services.ai_service import AIService


class DashboardService:
    FOLLOWUP_THRESHOLD_DAYS = 5

    def __init__(self, db: Session):
        self.db = db

    def get_freelancer_dashboard(self, current_user: User) -> DashboardStatsResponse:
        proposals = list(
            self.db.scalars(
                select(Proposal)
                .options(selectinload(Proposal.client))
                .where(Proposal.user_id == current_user.id)
                .order_by(Proposal.updated_at.desc())
            ).all()
        )

        total_clients = (
            self.db.scalar(select(func.count(Client.id)).where(Client.user_id == current_user.id))
            or 0
        )

        counts = {
            ProposalStatus.DRAFT.value: 0,
            ProposalStatus.EXPORTED.value: 0,
            ProposalStatus.SENT.value: 0,
            ProposalStatus.WON.value: 0,
            ProposalStatus.LOST.value: 0,
        }
        pipeline_value = Decimal("0.00")
        won_revenue = Decimal("0.00")
        followup_items: list[FollowUpProposalItem] = []
        recent_items: list[RecentProposalItem] = []
        now = datetime.now(timezone.utc)

        for prop in proposals:
            counts[prop.status] = counts.get(prop.status, 0) + 1
            amount = Decimal(prop.total)
            client_label = prop.client.name if prop.client else prop.doc_type.replace("_", " ").title()

            if prop.status == ProposalStatus.SENT.value:
                pipeline_value += amount
            elif prop.status == ProposalStatus.WON.value:
                won_revenue += amount

            needs_followup = False
            if (
                prop.status == ProposalStatus.SENT.value
                and prop.sent_at is not None
                and prop.client is not None
            ):
                sent_dt = (
                    prop.sent_at.replace(tzinfo=timezone.utc)
                    if prop.sent_at.tzinfo is None
                    else prop.sent_at
                )
                elapsed = now - sent_dt
                if elapsed > timedelta(days=self.FOLLOWUP_THRESHOLD_DAYS):
                    needs_followup = True
                    followup_items.append(
                        FollowUpProposalItem(
                            id=prop.id,
                            title=prop.title,
                            client_name=prop.client.name,
                            client_email=prop.client.email,
                            company=prop.client.company,
                            total=amount,
                            sent_at=sent_dt,
                            days_since_sent=elapsed.days,
                        )
                    )

            if len(recent_items) < 6:
                recent_items.append(
                    RecentProposalItem(
                        id=prop.id,
                        title=prop.title,
                        client_name=client_label,
                        status=prop.status,
                        total=amount,
                        updated_at=prop.updated_at,
                        needs_followup=needs_followup,
                    )
                )

        decided = counts[ProposalStatus.WON.value] + counts[ProposalStatus.LOST.value]
        win_rate = round((counts[ProposalStatus.WON.value] / decided) * 100, 1) if decided > 0 else 0.0

        return DashboardStatsResponse(
            total_proposals=len(proposals),
            draft_count=counts[ProposalStatus.DRAFT.value],
            exported_count=counts[ProposalStatus.EXPORTED.value],
            sent_count=counts[ProposalStatus.SENT.value],
            won_count=counts[ProposalStatus.WON.value],
            lost_count=counts[ProposalStatus.LOST.value],
            followup_required_count=len(followup_items),
            total_clients=int(total_clients),
            pipeline_value=pipeline_value,
            won_revenue=won_revenue,
            win_rate_percent=win_rate,
            followup_proposals=followup_items,
            recent_proposals=recent_items,
            quota=AIService(self.db).get_quota_status(current_user),
        )