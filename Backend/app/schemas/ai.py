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


class GeminiSuggestedItem(BaseModel):
    description: str
    quantity: float = 1.0
    unit_price: float = 0.0
    milestone_date: str = ""


class AIGenerateProposalRequest(BaseModel):
    doc_type: DocumentType = DocumentType.PROPOSAL
    reference_text: str | None = Field(default=None, max_length=16000)
    reference_filename: str | None = Field(default=None, max_length=255)
    project_brief: str = Field(..., min_length=10, max_length=6000)
    client_id: int | None = None
    template_id: int | None = None
    pricing_type: PricingType = PricingType.FIXED
    budget_hint: Decimal | None = Field(default=None, gt=0)
    currency: str = Field(default="USD", min_length=3, max_length=10)
    visual_mode: VisualMode = "auto"
    diagram_style: DiagramStyle = "auto"
    metadata_json: dict[str, Any] = Field(default_factory=dict)
    save_as_draft: bool = False


class AIGenerateProposalResponse(BaseModel):
    doc_type: str = DocumentType.PROPOSAL.value
    currency: str = "USD"
    title: str
    scope: str
    deliverables: str
    timeline: str
    terms: str
    metadata_json: dict[str, Any] = Field(default_factory=dict)
    visual_necessity_score: int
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
    current_diagram_code: str | None = None
    instructions: str | None = Field(default=None, max_length=1000)


class AIRegenerateVisualResponse(BaseModel):
    visual_necessity_score: int
    visual_type: str
    diagram_code: str | None
    visual_reason: str
    quota: QuotaStatus


class _BaseGeminiSchema(BaseModel):
    visual_necessity_score: int = 5
    visual_type: str = "none"
    diagram_code: str = ""
    visual_reason: str = ""

    @field_validator("diagram_code", "visual_reason", "visual_type", mode="before")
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

class GeminiCvProfileExtractSchema(BaseModel):
    candidate_name: str = ""
    target_role: str = ""
    location: str = ""
    phone: str = ""
    github_url: str = ""
    linkedin_url: str = ""
    extracted_summary: str = ""


class AIParseReferenceResponse(BaseModel):
    filename: str
    doc_type: str
    char_count: int
    extracted_text: str
    cv_profile: GeminiCvProfileExtractSchema | None = None

class GeminiCvExperienceEntry(BaseModel):
    title_or_role: str
    organization_or_stack: str = ""
    date_range: str = ""
    bullets: list[str] = Field(default_factory=list)


class GeminiCvEducationEntry(BaseModel):
    degree_or_cert: str
    institution: str = ""
    year_or_status: str = ""
    details: list[str] = Field(default_factory=list)


class GeminiCvResumeSchema(_BaseGeminiSchema):
    full_name_and_headline: str
    target_role: str = ""
    professional_summary: str
    technical_skills: str
    experience_entries: list[GeminiCvExperienceEntry] = Field(default_factory=list)
    education_entries: list[GeminiCvEducationEntry] = Field(default_factory=list)
    experience_and_projects: str = ""
    education_and_certifications: str = ""
    core_competencies: list[str] = Field(default_factory=list)