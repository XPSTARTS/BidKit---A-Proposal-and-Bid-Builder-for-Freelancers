from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, Field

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


class AIGenerateProposalRequest(BaseModel):
    doc_type: DocumentType = DocumentType.PROPOSAL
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
    model_used: str = "gemini-2.5-flash"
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


class GeminiProposalSchema(BaseModel):
    title: str
    currency: str = "USD"
    scope: str
    deliverables: str
    timeline: str
    terms: str
    executive_hook: str = ""
    suggested_items: list[AISuggestedItem] = Field(default_factory=list)
    visual_necessity_score: int = Field(default=5, ge=1, le=10)
    visual_type: str = "none"
    diagram_code: str | None = None
    visual_reason: str = ""


class GeminiAssignmentSchema(BaseModel):
    title: str
    abstract: str = ""
    problem_statement: str
    methodology_and_design: str
    implementation_and_analysis: str
    conclusion_and_references: str
    keywords: list[str] = Field(default_factory=list)
    visual_necessity_score: int = Field(default=7, ge=1, le=10)
    visual_type: str = "mermaid"
    diagram_code: str | None = None
    visual_reason: str = ""


class GeminiCvResumeSchema(BaseModel):
    full_name_and_headline: str
    target_role: str = ""
    professional_summary: str
    technical_skills: str
    experience_and_projects: str
    education_and_certifications: str
    core_competencies: list[str] = Field(default_factory=list)
    visual_necessity_score: int = Field(default=2, ge=1, le=10)
    visual_type: str = "none"
    diagram_code: str | None = None
    visual_reason: str = ""


class GeminiReportSchema(BaseModel):
    title: str
    executive_summary: str
    objectives_and_findings: str
    architecture_and_analysis: str
    recommendations: str
    key_takeaways: list[str] = Field(default_factory=list)
    visual_necessity_score: int = Field(default=7, ge=1, le=10)
    visual_type: str = "mermaid"
    diagram_code: str | None = None
    visual_reason: str = ""


class GeminiVisualOnlySchema(BaseModel):
    visual_necessity_score: int = Field(default=8, ge=1, le=10)
    visual_type: str = "mermaid"
    diagram_code: str | None = None
    visual_reason: str = ""