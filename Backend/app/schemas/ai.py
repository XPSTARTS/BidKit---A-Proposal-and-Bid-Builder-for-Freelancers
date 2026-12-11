from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

from app.models.proposal import DocumentType, PricingType
from app.schemas.auth import QuotaStatus
from app.schemas.proposal import ProposalResponse

VisualMode = Literal["auto", "mermaid", "ascii", "none"]
DiagramStyle = Literal["auto", "flowchart", "sequence", "er", "gantt"]


class AISuggestedItem(BaseModel):
    description: str = Field(..., min_length=1, max_length=300)
    quantity: Decimal = Field(default=Decimal("1.00"), gt=0)
    unit_price: Decimal = Field(default=Decimal("0.00"), ge=0)
    milestone_date: str | None = None

    @field_validator("description")
    @classmethod
    def _strip_description(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Item description cannot be blank.")
        return cleaned


class GeminiSuggestedItem(BaseModel):
    description: str
    quantity: float = 1.0
    unit_price: float = 0.0
    milestone_date: str = ""

    @field_validator("quantity", mode="before")
    @classmethod
    def _clamp_quantity(cls, value: Any) -> float:
        try:
            num = float(value)
        except (TypeError, ValueError):
            return 1.0
        return num if num > 0 else 1.0

    @field_validator("unit_price", mode="before")
    @classmethod
    def _clamp_unit_price(cls, value: Any) -> float:
        try:
            num = float(value)
        except (TypeError, ValueError):
            return 0.0
        return max(0.0, num)


class AIGenerateProposalRequest(BaseModel):
    doc_type: DocumentType = DocumentType.PROPOSAL
    project_brief: str = Field(..., min_length=10, max_length=6000)
    client_id: int | None = Field(default=None, ge=1)
    template_id: int | None = Field(default=None, ge=1)
    pricing_type: PricingType = PricingType.FIXED
    budget_hint: Decimal | None = Field(default=None, gt=0)
    currency: str = Field(default="USD", min_length=3, max_length=10)
    visual_mode: VisualMode = "auto"
    diagram_style: DiagramStyle = "auto"
    metadata_json: dict[str, Any] = Field(default_factory=dict)
    save_as_draft: bool = False

    @field_validator("project_brief")
    @classmethod
    def _strip_project_brief(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 10:
            raise ValueError("project_brief must contain at least 10 non-whitespace characters.")
        return cleaned

    @field_validator("currency")
    @classmethod
    def _normalize_currency(cls, value: str) -> str:
        cleaned = value.strip().upper()
        if len(cleaned) < 3:
            raise ValueError("currency must be at least 3 characters.")
        return cleaned


class AIGenerateProposalResponse(BaseModel):
    doc_type: str = DocumentType.PROPOSAL.value
    currency: str = "USD"
    title: str
    scope: str
    deliverables: str
    timeline: str
    terms: str
    metadata_json: dict[str, Any] = Field(default_factory=dict)
    visual_necessity_score: int = Field(ge=0, le=10)
    visual_type: str
    diagram_code: str | None
    visual_reason: str
    suggested_items: list[AISuggestedItem]
    saved_proposal: ProposalResponse | None = None
    model_used: str = "gemini-3.5-flash"
    quota: QuotaStatus


class AIRegenerateVisualRequest(BaseModel):
    doc_type: DocumentType = DocumentType.PROPOSAL
    title: str = Field(..., min_length=3, max_length=200)
    scope: str = Field(..., min_length=5, max_length=4000)
    deliverables: str = Field(default="", max_length=4000)
    timeline: str = Field(default="", max_length=4000)
    visual_mode: VisualMode = "mermaid"
    diagram_style: DiagramStyle = "auto"
    current_diagram_code: str | None = Field(default=None, max_length=10000)
    instructions: str | None = Field(default=None, max_length=1000)

    @field_validator("title", "scope")
    @classmethod
    def _strip_required_text(cls, value: str) -> str:
        return value.strip()


class AIRegenerateVisualResponse(BaseModel):
    visual_necessity_score: int = Field(ge=0, le=10)
    visual_type: str
    diagram_code: str | None
    visual_reason: str
    quota: QuotaStatus


class _BaseGeminiSchema(BaseModel):
    visual_necessity_score: int = 5
    visual_type: str = "none"
    diagram_code: str = ""
    visual_reason: str = ""

    @field_validator("visual_necessity_score", mode="before")
    @classmethod
    def _clamp_score(cls, value: Any) -> int:
        try:
            score = int(round(float(value)))
        except (TypeError, ValueError):
            return 5
        return max(0, min(10, score))

    @field_validator("visual_type", mode="before")
    @classmethod
    def _normalize_visual_type(cls, value: Any) -> str:
        if value is None:
            return "none"
        cleaned = str(value).strip().lower()
        return cleaned if cleaned in {"mermaid", "ascii", "none"} else "none"

    @field_validator("diagram_code", "visual_reason", mode="before")
    @classmethod
    def _coerce_none_to_str(cls, value: Any) -> str:
        return "" if value is None else str(value)


class GeminiProposalSchema(_BaseGeminiSchema):
    title: str
    currency: str = "USD"
    scope: str
    deliverables: str
    timeline: str
    terms: str
    executive_hook: str = ""
    suggested_items: list[GeminiSuggestedItem] = Field(default_factory=list)


class GeminiAssignmentSchema(_BaseGeminiSchema):
    title: str
    abstract: str = ""
    problem_statement: str
    methodology_and_design: str
    implementation_and_analysis: str
    conclusion_and_references: str
    keywords: list[str] = Field(default_factory=list)


class GeminiCvResumeSchema(_BaseGeminiSchema):
    full_name_and_headline: str
    target_role: str = ""
    professional_summary: str
    technical_skills: str
    experience_and_projects: str
    education_and_certifications: str
    core_competencies: list[str] = Field(default_factory=list)


class GeminiReportSchema(_BaseGeminiSchema):
    title: str
    executive_summary: str
    objectives_and_findings: str
    architecture_and_analysis: str
    recommendations: str
    key_takeaways: list[str] = Field(default_factory=list)


class GeminiVisualOnlySchema(_BaseGeminiSchema):
    pass