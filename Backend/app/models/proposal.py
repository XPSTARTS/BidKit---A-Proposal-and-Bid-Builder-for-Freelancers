from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal
from enum import Enum

from sqlalchemy import (
    JSON,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.core.exceptions import ConflictError


class DocumentType(str, Enum):
    PROPOSAL = "proposal"
    ASSIGNMENT = "assignment"
    CV_RESUME = "cv_resume"
    REPORT = "report"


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


ALLOWED_TRANSITIONS: dict[ProposalStatus, set[ProposalStatus]] = {
    ProposalStatus.DRAFT: {ProposalStatus.EXPORTED},
    ProposalStatus.EXPORTED: {ProposalStatus.DRAFT, ProposalStatus.SENT},
    ProposalStatus.SENT: {ProposalStatus.WON, ProposalStatus.LOST},
    ProposalStatus.WON: set(),
    ProposalStatus.LOST: set(),
}


class Proposal(Base):
    __tablename__ = "proposals"
    __table_args__ = (
        Index("ix_proposals_user_updated", "user_id", "updated_at"),
        CheckConstraint("subtotal >= 0", name="ck_proposals_subtotal_non_negative"),
        CheckConstraint("discount >= 0", name="ck_proposals_discount_non_negative"),
        CheckConstraint("tax_rate >= 0 AND tax_rate <= 100", name="ck_proposals_tax_rate_range"),
        CheckConstraint("total >= 0", name="ck_proposals_total_non_negative"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    client_id: Mapped[int | None] = mapped_column(
        ForeignKey("clients.id", ondelete="CASCADE"), nullable=True, index=True
    )
    template_id: Mapped[int] = mapped_column(
        ForeignKey("templates.id", ondelete="RESTRICT"), nullable=False, index=True
    )

    doc_type: Mapped[str] = mapped_column(
        String(30), default=DocumentType.PROPOSAL.value, nullable=False, index=True
    )
    metadata_json: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)

    title: Mapped[str] = mapped_column(String(200), nullable=False)
    scope: Mapped[str] = mapped_column(Text, nullable=False)
    deliverables: Mapped[str] = mapped_column(Text, nullable=False)
    timeline: Mapped[str] = mapped_column(Text, nullable=False)
    terms: Mapped[str] = mapped_column(Text, nullable=False)

    accent_color: Mapped[str] = mapped_column(String(20), default="#0F172A", nullable=False)
    visual_type: Mapped[str] = mapped_column(
        String(20), default=VisualType.NONE.value, nullable=False
    )
    diagram_code: Mapped[str | None] = mapped_column(Text, nullable=True)

    pricing_type: Mapped[str] = mapped_column(
        String(20), default=PricingType.FIXED.value, nullable=False
    )
    subtotal: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    tax_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2), default=Decimal("0.00"), nullable=False)
    discount: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)
    total: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"), nullable=False)

    status: Mapped[str] = mapped_column(
        String(20), default=ProposalStatus.DRAFT.value, nullable=False, index=True
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    exported_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    owner = relationship("User", back_populates="proposals")
    client = relationship("Client", back_populates="proposals")
    template = relationship("Template", back_populates="proposals")
    items: Mapped[list["ProposalItem"]] = relationship(
        "ProposalItem",
        back_populates="proposal",
        cascade="all, delete-orphan",
        order_by="ProposalItem.sort_order",
    )

    def recalculate_totals(self) -> None:
        raw_subtotal = sum((item.line_total for item in self.items), Decimal("0.00"))
        self.subtotal = raw_subtotal.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        taxable = max(Decimal("0.00"), self.subtotal - (self.discount or Decimal("0.00")))
        tax_amount = taxable * ((self.tax_rate or Decimal("0.00")) / Decimal("100"))
        self.total = (taxable + tax_amount).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def transition_to(self, next_status: ProposalStatus) -> None:
        current = ProposalStatus(self.status)
        if next_status == current:
            return
        if next_status not in ALLOWED_TRANSITIONS[current]:
            raise ConflictError(
                f"Invalid status transition from '{current.value}' to '{next_status.value}'.",
                details={
                    "current_status": current.value,
                    "requested_status": next_status.value,
                    "allowed_next": [s.value for s in ALLOWED_TRANSITIONS[current]],
                },
            )
        now = datetime.now(timezone.utc)
        self.status = next_status.value
        if next_status == ProposalStatus.EXPORTED and self.exported_at is None:
            self.exported_at = now
        elif next_status == ProposalStatus.SENT and self.sent_at is None:
            self.sent_at = now

    def __repr__(self) -> str:
        return f"<Proposal id={self.id} user_id={self.user_id} status={self.status!r}>"


class ProposalItem(Base):
    __tablename__ = "proposal_items"
    __table_args__ = (
        CheckConstraint("quantity >= 0", name="ck_proposal_items_quantity_non_negative"),
        CheckConstraint("unit_price >= 0", name="ck_proposal_items_unit_price_non_negative"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    proposal_id: Mapped[int] = mapped_column(
        ForeignKey("proposals.id", ondelete="CASCADE"), nullable=False, index=True
    )
    description: Mapped[str] = mapped_column(String(300), nullable=False)
    quantity: Mapped[Decimal] = mapped_column(Numeric(10, 2), default=Decimal("1.00"), nullable=False)
    unit_price: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), default=Decimal("0.00"), nullable=False
    )
    milestone_date: Mapped[str | None] = mapped_column(String(100), nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    proposal = relationship("Proposal", back_populates="items")

    @property
    def line_total(self) -> Decimal:
        qty = self.quantity or Decimal("0.00")
        price = self.unit_price or Decimal("0.00")
        return (qty * price).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def __repr__(self) -> str:
        return f"<ProposalItem id={self.id} proposal_id={self.proposal_id} total={self.line_total}>"