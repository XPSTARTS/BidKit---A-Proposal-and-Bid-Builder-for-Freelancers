import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.exceptions import NotFoundError, PermissionDeniedError, ValidationError
from app.models.client import Client
from app.models.generation_log import GenerationLog
from app.models.proposal import Proposal
from app.models.template import Template
from app.models.user import PlanTier, User, UserRole
from app.repositories.generation_log_repository import GenerationLogRepository
from app.repositories.template_repository import TemplateRepository
from app.schemas.admin import (
    AdminClientDetail,
    AdminOverviewResponse,
    AdminTemplateCreate,
    AdminTemplateUpdate,
    AdminUserPlanUpdate,
    AdminUserSummary,
)
from app.schemas.proposal import TemplateResponse

logger = logging.getLogger("bidkit.admin")
TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates_html"


class AdminService:
    def __init__(self, db: Session):
        self.db = db
        self.log_repo = GenerationLogRepository(db)
        self.template_repo = TemplateRepository(db)

    def get_platform_overview(self) -> AdminOverviewResponse:
        total_users = self.db.scalar(select(func.count(User.id))) or 0
        freelancer_count = (
            self.db.scalar(select(func.count(User.id)).where(User.role == UserRole.FREELANCER.value))
            or 0
        )
        premium_count = (
            self.db.scalar(
                select(func.count(User.id)).where(User.plan_tier == PlanTier.PREMIUM.value)
            )
            or 0
        )
        free_count = (
            self.db.scalar(select(func.count(User.id)).where(User.plan_tier == PlanTier.FREE.value))
            or 0
        )
        total_clients = self.db.scalar(select(func.count(Client.id))) or 0
        total_proposals = self.db.scalar(select(func.count(Proposal.id))) or 0

        one_day_ago = datetime.now(timezone.utc) - timedelta(days=1)
        ai_last_24h = (
            self.db.scalar(
                select(func.count(GenerationLog.id)).where(GenerationLog.created_at >= one_day_ago)
            )
            or 0
        )

        return AdminOverviewResponse(
            total_users=int(total_users),
            freelancer_count=int(freelancer_count),
            premium_users_count=int(premium_count),
            free_users_count=int(free_count),
            total_clients=int(total_clients),
            total_proposals=int(total_proposals),
            ai_generations_last_24h=int(ai_last_24h),
        )

    def _build_user_summary(self, user: User) -> AdminUserSummary:
        client_count = (
            self.db.scalar(select(func.count(Client.id)).where(Client.user_id == user.id)) or 0
        )
        proposal_count = (
            self.db.scalar(select(func.count(Proposal.id)).where(Proposal.user_id == user.id)) or 0
        )
        hourly_used, daily_used, _ = self.log_repo.get_usage_stats(user.id)

        return AdminUserSummary(
            id=user.id,
            name=user.name,
            email=user.email,
            avatar_url=user.avatar_url,
            role=user.role,
            plan_tier=user.plan_tier,
            is_active=user.is_active,
            client_count=int(client_count),
            proposal_count=int(proposal_count),
            hourly_ai_used=hourly_used,
            daily_ai_used=daily_used,
            created_at=user.created_at,
        )

    def list_all_users(self, search: str | None = None) -> list[AdminUserSummary]:
        stmt = select(User).order_by(User.created_at.desc())
        if search and search.strip():
            term = f"%{search.strip()}%"
            stmt = stmt.where((User.name.ilike(term)) | (User.email.ilike(term)))
        users = list(self.db.scalars(stmt).all())
        return [self._build_user_summary(u) for u in users]

    def update_user_plan_or_status(
        self,
        admin_user: User,
        target_user_id: int,
        payload: AdminUserPlanUpdate,
    ) -> AdminUserSummary:
        target = self.db.scalar(select(User).where(User.id == target_user_id))
        if not target:
            raise NotFoundError(f"User with ID {target_user_id} was not found.")
        if target.id == admin_user.id and payload.is_active is False:
            raise PermissionDeniedError("Owner/Admin cannot deactivate their own account.")

        if payload.plan_tier is not None:
            previous_tier = target.plan_tier
            target.plan_tier = payload.plan_tier.value
            if previous_tier != PlanTier.PREMIUM.value and target.plan_tier == PlanTier.PREMIUM.value:
                logger.info(
                    "[MOCK BILLING EMAIL] To: %s | Subject: BidKit Premium Activated by Owner",
                    target.email,
                )

        if payload.is_active is not None:
            target.is_active = payload.is_active

        self.db.commit()
        self.db.refresh(target)
        return self._build_user_summary(target)

    def _to_admin_client_detail(self, client: Client) -> AdminClientDetail:
        proposal_count = (
            self.db.scalar(select(func.count(Proposal.id)).where(Proposal.client_id == client.id))
            or 0
        )
        return AdminClientDetail(
            id=client.id,
            name=client.name,
            email=client.email,
            company=client.company,
            phone=client.phone,
            notes=client.notes,
            proposal_count=int(proposal_count),
            freelancer_id=client.owner.id,
            freelancer_name=client.owner.name,
            freelancer_email=client.owner.email,
            created_at=client.created_at,
            updated_at=client.updated_at,
        )

    def list_all_clients(
        self,
        freelancer_id: int | None = None,
        search: str | None = None,
    ) -> list[AdminClientDetail]:
        stmt = (
            select(Client)
            .options(selectinload(Client.owner))
            .order_by(Client.created_at.desc())
        )
        if freelancer_id is not None:
            stmt = stmt.where(Client.user_id == freelancer_id)
        if search and search.strip():
            term = f"%{search.strip()}%"
            stmt = stmt.where(
                (Client.name.ilike(term))
                | (Client.email.ilike(term))
                | (Client.company.ilike(term))
            )
        clients = list(self.db.scalars(stmt).all())
        return [self._to_admin_client_detail(c) for c in clients]

    def list_all_templates(self) -> list[TemplateResponse]:
        templates = self.template_repo.list_templates(active_only=False)
        return [TemplateResponse.model_validate(t) for t in templates]

    def create_template(self, payload: AdminTemplateCreate) -> TemplateResponse:
        if self.template_repo.get_by_slug(payload.slug):
            raise ValidationError(f"Template slug '{payload.slug}' already exists.")

        layout_path = TEMPLATES_DIR / payload.layout_file
        if not layout_path.is_file() or payload.layout_file == "base_a4.html":
            raise ValidationError(
                f"Layout file '{payload.layout_file}' does not exist in templates_html/."
            )

        tmpl = Template(
            slug=payload.slug.strip().lower(),
            name=payload.name.strip(),
            category=payload.category.strip(),
            description=payload.description.strip(),
            layout_file=payload.layout_file,
            default_accent_color=payload.default_accent_color.upper(),
            is_active=payload.is_active,
        )
        self.db.add(tmpl)
        self.db.commit()
        self.db.refresh(tmpl)
        return TemplateResponse.model_validate(tmpl)

    def update_template(
        self,
        template_id: int,
        payload: AdminTemplateUpdate,
    ) -> TemplateResponse:
        tmpl = self.template_repo.get_by_id(template_id)
        if not tmpl:
            raise NotFoundError(f"Template with ID {template_id} was not found.")

        updates = payload.model_dump(exclude_unset=True)
        for field in ("name", "category", "description"):
            if field in updates and updates[field] is not None:
                setattr(tmpl, field, updates[field].strip())
        if "default_accent_color" in updates and updates["default_accent_color"]:
            tmpl.default_accent_color = updates["default_accent_color"].upper()
        if "is_active" in updates and updates["is_active"] is not None:
            tmpl.is_active = updates["is_active"]

        self.db.commit()
        self.db.refresh(tmpl)
        return TemplateResponse.model_validate(tmpl)