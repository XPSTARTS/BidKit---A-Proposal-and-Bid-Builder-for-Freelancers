from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field

from app.models.proposal import PricingType
from app.schemas.auth import QuotaStatus
from app.schemas.proposal import ProposalItemCreate, ProposalResponse


class VisualMode(str, Enum):
    AUTO = "auto"
    NONE = "none"
    MERMAID = "mermaid"
    ASCII = "ascii"


# --- Structured Output DTOs sent to Gemini response_schema ---

class GeminiLineItemSchema(BaseModel):
    description: str
    quantity: float
    unit_price: float
    milestone_date: str | None = None


class GeminiProposalSchema(BaseModel):
    title: str
    scope: str
    deliverables: str
    timeline: str
    terms: str
    suggested_items: list[GeminiLineItemSchema]
    visual_necessity_score: int = Field(..., ge=1, le=10)
    visual_type: Literal["none", "mermaid", "ascii"]
    diagram_code: str | None = None
    visual_reason: str


class GeminiVisualOnlySchema(BaseModel):
    visual_necessity_score: int = Field(..., ge=1, le=10)
    visual_type: Literal["none", "mermaid", "ascii"]
    diagram_code: str | None = None
    visual_reason: str


# --- API Request / Response DTOs ---

class AIGenerateProposalRequest(BaseModel):
    project_brief: str = Field(
        ...,
        min_length=15,
        max_length=4000,
        examples=[
            "Build a multi-vendor e-commerce web app with React, FastAPI, PostgreSQL, Stripe checkout, and an admin inventory dashboard in 5 weeks."
        ],
    )
    pricing_type: PricingType = PricingType.FIXED
    budget_hint: str | None = Field(
        default=None,
        max_length=120,
        examples=["Target budget around $2,500 fixed or $45/hr"],
    )
    visual_mode: VisualMode = VisualMode.AUTO
    save_as_draft: bool = Field(
        default=False,
        description="If true, immediately persists the generated proposal as a Draft (requires client_id and template_id).",
    )
    client_id: int | None = None
    template_id: int | None = None


class AIGenerateProposalResponse(BaseModel):
    title: str
    scope: str
    deliverables: str
    timeline: str
    terms: str
    pricing_type: str
    suggested_items: list[ProposalItemCreate]
    visual_necessity_score: int
    visual_type: str
    diagram_code: str | None
    visual_reason: str
    model_used: str
    quota: QuotaStatus
    saved_proposal: ProposalResponse | None = None


class AIRegenerateVisualRequest(BaseModel):
    title: str = Field(..., min_length=3, max_length=200)
    scope: str = Field(..., min_length=10)
    deliverables: str = Field(..., min_length=5)
    preferred_type: Literal["auto", "mermaid", "ascii"] = "auto"
    proposal_id: int | None = Field(
        default=None,
        description="Optional existing proposal ID to update directly in the database.",
    )


class AIRegenerateVisualResponse(BaseModel):
    visual_necessity_score: int
    visual_type: str
    diagram_code: str | None
    visual_reason: str
    model_used: str
    quota: QuotaStatus