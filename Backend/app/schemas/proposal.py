from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.models.proposal import PricingType, ProposalStatus, VisualType


class TemplateResponse(BaseModel):
    id: int
    slug: str
    name: str
    category: str
    description: str
    layout_file: str
    default_accent_color: str
    is_active: bool

    model_config = ConfigDict(from_attributes=True)


class ProposalItemCreate(BaseModel):
    description: str = Field(..., min_length=1, max_length=255)
    quantity: Decimal = Field(..., gt=0, examples=[1])
    unit_price: Decimal = Field(..., ge=0, examples=[1200.00])
    milestone_date: str | None = Field(default=None, max_length=50, examples=["Week 2"])


class ProposalItemResponse(BaseModel):
    id: int
    description: str
    quantity: Decimal
    unit_price: Decimal
    milestone_date: str | None
    sort_order: int

    model_config = ConfigDict(from_attributes=True)


class ProposalCreate(BaseModel):
    client_id: int
    template_id: int
    title: str = Field(..., min_length=3, max_length=200)
    scope: str = Field(..., min_length=10)
    deliverables: str = Field(..., min_length=5)
    timeline: str = Field(..., min_length=3)
    terms: str = Field(default="50% upfront upon acceptance, 50% upon final delivery.")
    accent_color: str | None = Field(default=None, pattern=r"^#[0-9A-Fa-f]{6}$")
    visual_type: VisualType = VisualType.NONE
    diagram_code: str | None = None
    pricing_type: PricingType = PricingType.FIXED
    tax_rate: Decimal = Field(default=Decimal("0.00"), ge=0, le=100)
    discount: Decimal = Field(default=Decimal("0.00"), ge=0)
    items: list[ProposalItemCreate] = Field(..., min_length=1)


class ProposalUpdate(BaseModel):
    client_id: int | None = None
    template_id: int | None = None
    title: str | None = Field(default=None, min_length=3, max_length=200)
    # Aligned with ProposalCreate to prevent creating invalid states via update.
    scope: str | None = Field(default=None, min_length=10)
    deliverables: str | None = Field(default=None, min_length=5)
    timeline: str | None = Field(default=None, min_length=3)
    terms: str | None = None
    accent_color: str | None = Field(default=None, pattern=r"^#[0-9A-Fa-f]{6}$")
    visual_type: VisualType | None = None
    diagram_code: str | None = None
    pricing_type: PricingType | None = None
    tax_rate: Decimal | None = Field(default=None, ge=0, le=100)
    discount: Decimal | None = Field(default=None, ge=0)
    # `min_length=1` prevents an update from wiping out all line items.
    items: list[ProposalItemCreate] | None = Field(default=None, min_length=1)


class ClientBrief(BaseModel):
    id: int
    name: str
    email: str
    company: str | None

    model_config = ConfigDict(from_attributes=True)


class ProposalResponse(BaseModel):
    id: int
    user_id: int
    client_id: int
    template_id: int
    title: str
    scope: str
    deliverables: str
    timeline: str
    terms: str
    accent_color: str
    # Use the actual enums instead of bare `str` for proper validation/serialization.
    visual_type: VisualType
    diagram_code: str | None
    pricing_type: PricingType
    subtotal: Decimal
    tax_rate: Decimal
    discount: Decimal
    total: Decimal
    status: ProposalStatus
    created_at: datetime
    updated_at: datetime
    exported_at: datetime | None
    sent_at: datetime | None
    client: ClientBrief
    template: TemplateResponse
    items: list[ProposalItemResponse]

    model_config = ConfigDict(from_attributes=True)


class ProposalLiveTextUpdate(BaseModel):
    """Strictly restricts live PDF preview edits to text fields only."""

    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=3, max_length=200)
    scope: str | None = Field(default=None, min_length=10)
    deliverables: str | None = Field(default=None, min_length=5)
    timeline: str | None = Field(default=None, min_length=3)
    terms: str | None = None
    diagram_code: str | None = None


class ProposalStatusUpdate(BaseModel):
    status: ProposalStatus


class EmailDraftResponse(BaseModel):
    proposal_id: int
    recipient_email: str
    recipient_name: str
    subject: str
    body: str
    mailto_url: str