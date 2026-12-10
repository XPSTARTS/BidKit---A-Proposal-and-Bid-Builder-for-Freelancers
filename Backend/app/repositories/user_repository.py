from datetime import datetime, timedelta, timezone

from sqlalchemy import case, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.generation_log import GenerationLog
from app.models.user import PlanTier, User, UserRole


class UserRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, user_id: int) -> User | None:
        return self.db.scalar(select(User).where(User.id == user_id))

    def get_by_email(self, email: str) -> User | None:
        return self.db.scalar(select(User).where(User.email == email.strip().lower()))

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
        normalized_email = email.strip().lower()
        clean_name = name.strip() or normalized_email.split("@")[0]

        user = self.get_by_google_sub(google_sub) or self.get_by_email(normalized_email)
        if user:
            if user.google_sub and user.google_sub != google_sub:
                raise ValueError("Email is already linked to a different Google account.")
            user.google_sub = google_sub
            user.email = normalized_email
            user.name = clean_name
            if avatar_url:
                user.avatar_url = avatar_url
            if is_owner_email:
                user.role = UserRole.ADMIN.value
                user.plan_tier = PlanTier.PREMIUM.value
        else:
            user = User(
                google_sub=google_sub,
                email=normalized_email,
                name=clean_name,
                avatar_url=avatar_url,
                role=UserRole.ADMIN.value if is_owner_email else UserRole.FREELANCER.value,
                plan_tier=PlanTier.PREMIUM.value if is_owner_email else PlanTier.FREE.value,
            )
            self.db.add(user)

        self.db.commit()
        self.db.refresh(user)
        return user

    def create_seeded_admin(self, name: str, email: str, password_hash: str) -> User:
        normalized_email = email.strip().lower()
        existing = self.get_by_email(normalized_email)
        if existing:
            return existing

        admin = User(
            name=name.strip(),
            email=normalized_email,
            password_hash=password_hash,
            role=UserRole.ADMIN.value,
            plan_tier=PlanTier.PREMIUM.value,
            is_active=True,
        )
        self.db.add(admin)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            existing = self.get_by_email(normalized_email)
            if existing:
                return existing
            raise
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

        stmt = select(
            func.count(
                case((GenerationLog.created_at >= one_hour_ago, GenerationLog.id))
            ).label("hourly_used"),
            func.count(GenerationLog.id).label("daily_used"),
        ).where(
            GenerationLog.user_id == user_id,
            GenerationLog.created_at >= one_day_ago,
        )

        row = self.db.execute(stmt).one()
        return int(row.hourly_used or 0), int(row.daily_used or 0)