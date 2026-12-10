from datetime import datetime, timedelta, timezone

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models.generation_log import GenerationLog


class GenerationLogRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_usage_stats(self, user_id: int) -> tuple[int, int, datetime | None]:
        now = datetime.now(timezone.utc)
        one_hour_ago = now - timedelta(hours=1)
        one_day_ago = now - timedelta(days=1)

        stmt = select(
            func.count(
                case((GenerationLog.created_at >= one_hour_ago, GenerationLog.id))
            ).label("hourly_used"),
            func.count(GenerationLog.id).label("daily_used"),
            func.min(
                case((GenerationLog.created_at >= one_hour_ago, GenerationLog.created_at))
            ).label("oldest_in_hour"),
        ).where(
            GenerationLog.user_id == user_id,
            GenerationLog.created_at >= one_day_ago,
        )

        row = self.db.execute(stmt).one()
        hourly_used = int(row.hourly_used or 0)
        daily_used = int(row.daily_used or 0)
        oldest_in_hour: datetime | None = row.oldest_in_hour

        if oldest_in_hour is not None and oldest_in_hour.tzinfo is None:
            oldest_in_hour = oldest_in_hour.replace(tzinfo=timezone.utc)

        return hourly_used, daily_used, oldest_in_hour

    def log_success(self, user_id: int, endpoint: str, model_used: str) -> GenerationLog:
        entry = GenerationLog(
            user_id=user_id,
            endpoint=endpoint.strip(),
            model_used=model_used.strip(),
        )
        self.db.add(entry)
        self.db.commit()
        self.db.refresh(entry)
        return entry