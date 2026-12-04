from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.generation_log import GenerationLog
from app.models.user import PlanTier, User, UserRole


class UserRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, user_id: int) -> User | None:
        return self.db.scalar(select(User).where(User.id == user_id))

    def get_by_email(self, email: str) -> User | None:
        return self.db.scalar(select(User).where(User.email == email.lower()))

    def get_by_google_sub(self, google_sub: str) -> User | None:
        return self.db.scalar(select(User).where(User.google_sub == google_sub))

    def get_by_github_id(self, github_id: str) -> User | None:
        return self.db.scalar(select(User).where(User.github_id == github_id))

    def upsert_google_user(
        self,
        google_sub: str,
        email: str,
        name: str,
        avatar_url: str | None,
        is_owner_email: bool = False,
    ) -> User:
        user = self.get_by_google_sub(google_sub) or self.get_by_email(email)
        if user:
            user.google_sub = google_sub
            user.name = name
            if avatar_url:
                user.avatar_url = avatar_url
            if is_owner_email:
                user.role = UserRole.ADMIN.value
                user.plan_tier = PlanTier.PREMIUM.value
        else:
            user = User(
                google_sub=google_sub,
                email=email.lower(),
                name=name,
                avatar_url=avatar_url,
                role=UserRole.ADMIN.value if is_owner_email else UserRole.FREELANCER.value,
                plan_tier=PlanTier.PREMIUM.value if is_owner_email else PlanTier.FREE.value,
            )
            self.db.add(user)

        self.db.commit()
        self.db.refresh(user)
        return user

    def create_seeded_admin(self, name: str, email: str, password_hash: str) -> User:
        existing = self.get_by_email(email)
        if existing:
            return existing
        admin = User(
            name=name,
            email=email.lower(),
            password_hash=password_hash,
            role=UserRole.ADMIN.value,
            plan_tier=PlanTier.PREMIUM.value,
            is_active=True,
        )
        self.db.add(admin)
        self.db.commit()
        self.db.refresh(admin)
        return admin

    def set_plan_tier(self, user: User, tier: PlanTier) -> User:
        user.plan_tier = tier.value
        self.db.commit()
        self.db.refresh(user)
        return user

    def get_generation_counts(self, user_id: int) -> tuple[int, int]:
        now = datetime.now(timezone.utc)
        one_hour_ago = now - timedelta(hours=1)
        one_day_ago = now - timedelta(days=1)

        hourly_used = self.db.scalar(
            select(func.count(GenerationLog.id)).where(
                GenerationLog.user_id == user_id,
                GenerationLog.created_at >= one_hour_ago,
            )
        ) or 0

        daily_used = self.db.scalar(
            select(func.count(GenerationLog.id)).where(
                GenerationLog.user_id == user_id,
                GenerationLog.created_at >= one_day_ago,
            )
        ) or 0

        return int(hourly_used), int(daily_used)