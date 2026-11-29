from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.exceptions import InvalidStatusTransitionError

if TYPE_CHECKING:
    from app.models.client import Client
    from app.models.template import Template
    from app.models.user import User


class ProposalStatus(str, Enum):
    DRAFT = "Draft"
    EXPORTED = "Exported"
    SENT = "Sent"
    WON = "Won"
    LOST = "Lost"


class PricingType(str, Enum):
    FIXED = "fixed"
    HOURLY = "hourly"


class VisualType(str, Enum):
    NONE = "none"
    MERMAID = "mermaid"
    ASCII = "ascii"


ALLOWED_STATUS_TRANSITIONS: dict[str, set[str]] = {
    ProposalStatus.DRAFT.value: {ProposalStatus.EXPORTED.value},
    ProposalStatus.EXPORTED.value: {ProposalStatus.DRAFT.value, ProposalStatus.SENT.value},
    ProposalStatus.SENT.value: {ProposalStatus.WON.value, ProposalStatus.LOST.value},
    ProposalStatus.WON.value: set(),
    ProposalStatus.LOST.value: set(),
}


class Proposal(Base):
    __tablename__ = "proposals"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    client_id: Mapped[int] = mapped_column(ForeignKey("clients.id", ondelete="CASCADE"), index=True, nullable=False)
    template_id: Mapped[int] = mapped_column(ForeignKey("templates.id", ondelete="RESTRICT"), index=True, nullable=False)

    title: Mapped[str] = mapped_column(String(200), nullable=False)
    scope: Mapped[str] = mapped_column(Text, nullable=False)
    deliverables: Mapped[str] = mapped_column(Text, nullable=False)
    timeline: Mapped[str] = mapped_column(Text, nullable=False)
    terms: Mapped[str] = mapped_column(Text, nullable=False)

    accent_color: Mapped[str] = mapped_column(String(7), default="#0F172A", nullable=False)
    visual_type: Mapped[str] = mapped_column(String(20), default=VisualType.NONE.value, nullable=False)
    diagram_code: Mapped[str | None] = mapped_column(Text, nullable=True)

    pricing_type: Mapped[str] = mapped_column(String(20), default=PricingType.FIXED.value, nullable=False)
    subtotal: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    tax_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("0.00"), nullable=False)
    discount: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    total: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)

    status: Mapped[str] = mapped_column(String(20), default=ProposalStatus.DRAFT.value, index=True, nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    exported_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    owner: Mapped["User"] = relationship("User", back_populates="proposals")
    client: Mapped["Client"] = relationship("Client", back_populates="proposals")
    template: Mapped["Template"] = relationship("Template", back_populates="proposals")
    items: Mapped[list["ProposalItem"]] = relationship(
        "ProposalItem",
        back_populates="proposal",
        cascade="all, delete-orphan",
        order_by="ProposalItem.sort_order",
    )

    def transition_to(self, new_status: ProposalStatus) -> None:
        target = new_status.value
        if target == self.status:
            return
        allowed = ALLOWED_STATUS_TRANSITIONS.get(self.status, set())
        if target not in allowed:
            raise InvalidStatusTransitionError(
                f"Cannot transition proposal from '{self.status}' to '{target}'.",
                details={"current_status": self.status, "allowed_next": sorted(allowed)},
            )
        now = datetime.now(timezone.utc)
        self.status = target
        if target == ProposalStatus.EXPORTED.value:
            self.exported_at = now
        elif target == ProposalStatus.SENT.value:
            self.sent_at = now


class ProposalItem(Base):
    __tablename__ = "proposal_items"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    proposal_id: Mapped[int] = mapped_column(
        ForeignKey("proposals.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    milestone_date: Mapped[str | None] = mapped_column(String(50), nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    proposal: Mapped["Proposal"] = relationship("Proposal", back_populates="items")