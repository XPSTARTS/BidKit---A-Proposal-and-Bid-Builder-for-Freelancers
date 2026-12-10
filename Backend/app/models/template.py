from datetime import datetime, timezone
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, DateTime, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.proposal import Proposal


class Template(Base):
    __tablename__ = "templates"
    __table_args__ = (
        Index("ix_templates_active_id", "is_active", "id"),
        CheckConstraint("length(trim(slug)) > 0", name="ck_templates_slug_non_empty"),
        CheckConstraint(
            "default_accent_color LIKE '#______'",
            name="ck_templates_accent_color_hex",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    slug: Mapped[str] = mapped_column(String(60), unique=True, index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    category: Mapped[str] = mapped_column(String(80), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    layout_file: Mapped[str] = mapped_column(String(120), nullable=False)
    default_accent_color: Mapped[str] = mapped_column(String(7), default="#0F172A", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    proposals: Mapped[list["Proposal"]] = relationship("Proposal", back_populates="template")

    def __repr__(self) -> str:
        return f"<Template id={self.id} slug={self.slug!r} active={self.is_active}>"