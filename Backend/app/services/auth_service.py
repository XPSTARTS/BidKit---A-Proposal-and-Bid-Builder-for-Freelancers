import logging
import uuid

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AuthenticationError, PermissionDeniedError
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    exchange_github_oauth_code,
    hash_password,
    verify_google_oauth_token,
    verify_password,
)
from app.models.user import PlanTier, User, UserRole
from app.repositories.user_repository import UserRepository
from app.schemas.auth import MockPaymentNotificationResponse, QuotaStatus, UserResponse

logger = logging.getLogger("bidkit.billing")


class AuthService:
    def __init__(self, db: Session):
        self.repo = UserRepository(db)

    def seed_owner_admin(self) -> None:
        pw_hash = hash_password(settings.ADMIN_PASSWORD)
        self.repo.create_seeded_admin(
            name=settings.ADMIN_NAME,
            email=settings.ADMIN_EMAIL,
            password_hash=pw_hash,
        )

    def build_user_response(self, user: User) -> UserResponse:
        hourly_used, daily_used = self.repo.get_generation_counts(user.id)
        is_premium = user.plan_tier == PlanTier.PREMIUM.value
        quota = QuotaStatus(
            plan_tier=user.plan_tier,
            hourly_used=hourly_used,
            hourly_limit=settings.PREMIUM_HOURLY_LIMIT if is_premium else settings.FREE_HOURLY_LIMIT,
            daily_used=daily_used,
            daily_limit=settings.PREMIUM_DAILY_LIMIT if is_premium else settings.FREE_DAILY_LIMIT,
        )
        dto = UserResponse.model_validate(user)
        dto.quota = quota
        return dto

    def login_with_google(self, raw_id_token: str) -> tuple[str, str, UserResponse]:
        profile = verify_google_oauth_token(raw_id_token)
        is_owner = profile["email"] == settings.ADMIN_EMAIL.lower()

        user = self.repo.upsert_google_user(
            google_sub=profile["google_sub"],
            email=profile["email"],
            name=profile["name"],
            avatar_url=profile["avatar_url"],
            is_owner_email=is_owner,
        )
        if not user.is_active:
            raise PermissionDeniedError("This account has been deactivated by the administrator.")

        access_token = create_access_token(user.id, user.role, user.plan_tier)
        refresh_token = create_refresh_token(user.id)
        return access_token, refresh_token, self.build_user_response(user)

    def login_with_github(
        self, code: str, redirect_uri: str | None = None
        ) -> tuple[str, str, UserResponse]:
        gh_info = exchange_github_oauth_code(code, redirect_uri)
        github_id = gh_info["github_id"]
        email = gh_info["email"]
        assert github_id and email

        user = self.user_repo.get_by_github_id(github_id)
        if not user:
            user = self.user_repo.get_by_email(email)
            if user:
                user.github_id = github_id
                if not user.avatar_url and gh_info.get("avatar_url"):
                    user.avatar_url = gh_info["avatar_url"]
                self.db.commit()
                self.db.refresh(user)
            else:
                user = User(
                    github_id=github_id,
                    email=email,
                    name=gh_info["name"] or email.split("@")[0],
                    avatar_url=gh_info.get("avatar_url"),
                    role=UserRole.FREELANCER.value,
                    plan_tier=PlanTier.FREE.value,
                )
                user = self.user_repo.save(user)

        if not user.is_active:
            raise PermissionDeniedError("This account has been deactivated by the administrator.")

        access_token = create_access_token(user.id, user.role, user.plan_tier)
        refresh_token = create_refresh_token(user.id)
        return access_token, refresh_token, self.build_user_response(user)

    def login_owner_admin(self, email: str, password: str) -> tuple[str, str, UserResponse]:
        user = self.repo.get_by_email(email)
        if not user or user.role != UserRole.ADMIN.value or not user.password_hash:
            raise AuthenticationError("Invalid administrator credentials.")
        if not verify_password(password, user.password_hash):
            raise AuthenticationError("Invalid administrator credentials.")

        access_token = create_access_token(user.id, user.role, user.plan_tier)
        refresh_token = create_refresh_token(user.id)
        return access_token, refresh_token, self.build_user_response(user)

    def refresh_session(self, refresh_token: str | None) -> tuple[str, UserResponse]:
        if not refresh_token:
            raise AuthenticationError("Refresh cookie missing. Please sign in again.")
        payload = decode_token(refresh_token, expected_type="refresh")
        user = self.repo.get_by_id(int(payload["sub"]))
        if not user or not user.is_active:
            raise AuthenticationError("User session is no longer valid.")

        new_access_token = create_access_token(user.id, user.role, user.plan_tier)
        return new_access_token, self.build_user_response(user)

    def simulate_premium_upgrade(self, user: User) -> MockPaymentNotificationResponse:
        updated_user = self.repo.set_plan_tier(user, PlanTier.PREMIUM)
        invoice_id = f"INV-{uuid.uuid4().hex[:8].upper()}"

        # Simulated email receipt log (no real SMTP/OTP needed)
        logger.info(
            "[MOCK BILLING EMAIL] To: %s | Subject: BidKit Premium Receipt (%s) | Tier: premium",
            updated_user.email,
            invoice_id,
        )

        return MockPaymentNotificationResponse(
            status="succeeded",
            invoice_id=invoice_id,
            plan_tier=updated_user.plan_tier,
            notification_sent_to=updated_user.email,
            message=f"Simulated payment succeeded. Receipt {invoice_id} dispatched to {updated_user.email}.",
            user=self.build_user_response(updated_user),
        )