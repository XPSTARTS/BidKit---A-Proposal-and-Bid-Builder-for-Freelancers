from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.generation_log import GenerationLog


class GenerationLogRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_usage_stats(self, user_id: int) -> tuple[int, int, datetime | None]:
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

        oldest_in_hour = self.db.scalar(
            select(func.min(GenerationLog.created_at)).where(
                GenerationLog.user_id == user_id,
                GenerationLog.created_at >= one_hour_ago,
            )
        )

        return int(hourly_used), int(daily_used), oldest_in_hour

    def log_success(self, user_id: int, endpoint: str, model_used: str) -> GenerationLog:
        entry = GenerationLog(
            user_id=user_id,
            endpoint=endpoint,
            model_used=model_used,
        )
        self.db.add(entry)
        self.db.commit()
        self.db.refresh(entry)
        return entry