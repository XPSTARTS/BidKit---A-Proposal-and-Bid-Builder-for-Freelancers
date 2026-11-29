from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, Field

from app.models.proposal import PricingType, VisualType


class TemplateResponse(BaseModel):
    id: int
    slug: str
    name: str
    category: str
    description: str
    layout_file: str
    default_accent_color: str
    is_active: bool

    model_config = {"from_attributes": True}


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

    model_config = {"from_attributes": True}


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


class ClientBrief(BaseModel):
    id: int
    name: str
    email: str
    company: str | None

    model_config = {"from_attributes": True}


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
    client: ClientBrief
    template: TemplateResponse
    items: list[ProposalItemResponse]

    model_config = {"from_attributes": True}