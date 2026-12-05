from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.models.proposal import DocumentType, PricingType, ProposalStatus, VisualType


class TemplateResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    slug: str
    name: str
    category: str
    description: str
    layout_file: str
    default_accent_color: str
    is_active: bool


class ProposalItemCreate(BaseModel):
    description: str = Field(..., min_length=1, max_length=300)
    quantity: Decimal = Field(..., gt=0)
    unit_price: Decimal = Field(..., ge=0)
    milestone_date: str | None = Field(default=None, max_length=100)
    sort_order: int = 0


class ProposalItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    description: str
    quantity: Decimal
    unit_price: Decimal
    milestone_date: str | None
    sort_order: int


class ProposalCreate(BaseModel):
    doc_type: DocumentType = DocumentType.PROPOSAL
    client_id: int | None = None
    template_id: int
    metadata_json: dict[str, Any] = Field(default_factory=dict)
    title: str = Field(..., min_length=3, max_length=200)
    scope: str = Field(..., min_length=5)
    deliverables: str = Field(..., min_length=3)
    timeline: str = Field(default="N/A", min_length=2)
    terms: str = Field(default="N/A", min_length=2)
    accent_color: str = Field(default="#0F172A", pattern=r"^#[0-9A-Fa-f]{6}$")
    visual_type: VisualType = VisualType.NONE
    diagram_code: str | None = None
    pricing_type: PricingType = PricingType.FIXED
    tax_rate: Decimal = Field(default=Decimal("0.00"), ge=0, le=100)
    discount: Decimal = Field(default=Decimal("0.00"), ge=0)
    items: list[ProposalItemCreate] = Field(default_factory=list)


class ProposalUpdate(BaseModel):
    client_id: int | None = None
    template_id: int | None = None
    metadata_json: dict[str, Any] | None = None
    title: str | None = Field(default=None, min_length=3, max_length=200)
    scope: str | None = Field(default=None, min_length=5)
    deliverables: str | None = Field(default=None, min_length=3)
    timeline: str | None = Field(default=None, min_length=2)
    terms: str | None = None
    accent_color: str | None = Field(default=None, pattern=r"^#[0-9A-Fa-f]{6}$")
    visual_type: VisualType | None = None
    diagram_code: str | None = None
    pricing_type: PricingType | None = None
    tax_rate: Decimal | None = Field(default=None, ge=0, le=100)
    discount: Decimal | None = Field(default=None, ge=0)
    items: list[ProposalItemCreate] | None = None


class ProposalClientSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    company: str | None = None


class ProposalResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    client_id: int | None
    template_id: int
    doc_type: str
    metadata_json: dict[str, Any]
    title: str
    scope: str
    deliverables: str
    timeline: str
    terms: str
    accent_color: str
    visual_type: str
    diagram_code: str | None
    pricing_type: str
    subtotal: Decimal
    tax_rate: Decimal
    discount: Decimal
    total: Decimal
    status: str
    created_at: datetime
    updated_at: datetime
    exported_at: datetime | None
    sent_at: datetime | None
    needs_followup: bool = False
    days_since_sent: int | None = None
    client: ProposalClientSummary | None = None
    template: TemplateResponse
    items: list[ProposalItemResponse]


class ProposalLiveTextUpdate(BaseModel):
    """Strictly restricts live PDF preview edits to text & metadata fields only."""

    model_config = ConfigDict(extra="forbid")

    title: str | None = Field(default=None, min_length=3, max_length=200)
    scope: str | None = Field(default=None, min_length=5)
    deliverables: str | None = Field(default=None, min_length=3)
    timeline: str | None = Field(default=None, min_length=2)
    terms: str | None = None
    diagram_code: str | None = None
    metadata_json: dict[str, Any] | None = None


class ProposalStatusUpdate(BaseModel):
    status: ProposalStatus


class ExportPdfRequest(BaseModel):
    rendered_svg: str | None = None


class EmailDraftResponse(BaseModel):
    proposal_id: int
    recipient_email: str
    recipient_name: str
    subject: str
    body: str
    mailto_url: str