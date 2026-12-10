import json
import logging
import re
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

from google import genai
from google.genai import types
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import (
    AIServiceError,
    QuotaExceededError,
    ValidationError,
)
from app.models.generation_log import GenerationLog
from app.models.proposal import DocumentType, VisualType
from app.models.user import PlanTier, User, UserRole
from app.repositories.template_repository import TemplateRepository
from app.schemas.ai import (
    AIGenerateProposalRequest,
    AIGenerateProposalResponse,
    AIParseReferenceResponse,
    AIRegenerateVisualRequest,
    AIRegenerateVisualResponse,
    AISuggestedItem,
    GeminiAssignmentSchema,
    GeminiCvProfileExtractSchema,
    GeminiCvResumeSchema,
    GeminiProposalSchema,
    GeminiReportSchema,
    GeminiVisualOnlySchema,
)
from app.schemas.auth import QuotaStatus
from app.schemas.proposal import ProposalCreate, ProposalItemCreate
from app.services.document_parser import extract_reference_text
from app.services.proposal_service import ProposalService

logger = logging.getLogger(__name__)

VALID_MERMAID_PREFIXES = (
    "flowchart",
    "graph",
    "sequenceDiagram",
    "erDiagram",
    "gantt",
    "classDiagram",
    "stateDiagram",
    "stateDiagram-v2",
    "journey",
    "mindmap",
    "timeline",
    "quadrantChart",
    "pie",
    "gitGraph",
    "C4Context",
)


class AIService:
    VISUAL_NECESSITY_THRESHOLD = 6

    def __init__(self, db: Session):
        self.db = db
        self.template_repo = TemplateRepository(db)

    # ------------------------------------------------------------------ #
    # Client / quota helpers
    # ------------------------------------------------------------------ #
    def _get_client(self) -> genai.Client:
        api_key = (settings.GEMINI_API_KEY or "").strip().strip('"').strip("'")
        if not api_key:
            raise AIServiceError("GEMINI_API_KEY is not configured on the server.")
        return genai.Client(api_key=api_key)

    @staticmethod
    def _format_reference_block(req: AIGenerateProposalRequest) -> str:
        ref = (req.reference_text or "").strip()
        if not ref:
            return ""
        label_map = {
            DocumentType.CV_RESUME: (
                "Existing Candidate Resume / Profile Document "
                "(preserve accurate roles, dates, degrees, and metrics unless the user asks to revise them):"
            ),
            DocumentType.ASSIGNMENT: (
                "Uploaded Lab Manual / Assignment Specification / Reference Notes "
                "(follow all tasks, rubric items, and constraints described below):"
            ),
            DocumentType.REPORT: (
                "Uploaded Technical Logs / Benchmarks / Reference Report "
                "(ground all architecture details, metrics, and findings in this source):"
            ),
            DocumentType.PROPOSAL: (
                "Uploaded Job Description / Client RFP Document "
                "(align scope, deliverables, timeline, and pricing line items to these requirements):"
            ),
        }
        header = label_map.get(req.doc_type, "Uploaded Reference Document:")
        fname = f" [{req.reference_filename}]" if req.reference_filename else ""
        return f"\n\n{header}{fname}\n\"\"\"\n{ref}\n\"\"\"\n"

    def parse_reference_document(
        self,
        file_bytes: bytes,
        filename: str,
        doc_type: DocumentType,
    ) -> AIParseReferenceResponse:
        extracted_text = extract_reference_text(file_bytes, filename)
        cv_profile: GeminiCvProfileExtractSchema | None = None

        if doc_type == DocumentType.CV_RESUME:
            prompt = (
                "Extract structured candidate contact and profile details from this existing CV/Resume text. "
                "Leave any missing field as an empty string.\n\n"
                f"{extracted_text[:8000]}"
            )
            try:
                cv_profile, _ = self._call_gemini_structured(
                    prompt, GeminiCvProfileExtractSchema
                )
            except Exception:
                logger.warning("CV profile auto-fill extraction fell back to raw text only.")
                cv_profile = None

        return AIParseReferenceResponse(
            filename=filename,
            doc_type=doc_type.value,
            char_count=len(extracted_text),
            extracted_text=extracted_text,
            cv_profile=cv_profile,
        )

    def _get_hourly_limit(self, user: User) -> int:
        free_limit = int(getattr(settings, "FREE_TIER_HOURLY_LIMIT", 4))
        premium_limit = int(getattr(settings, "PREMIUM_TIER_HOURLY_LIMIT", 20))
        if user.role == UserRole.ADMIN.value or user.plan_tier == PlanTier.PREMIUM.value:
            return premium_limit
        return free_limit

    def _count_generations_last_hour(self, user_id: int) -> int:
        cutoff = datetime.now(timezone.utc) - timedelta(hours=1)
        count = self.db.scalar(
            select(func.count(GenerationLog.id)).where(
                GenerationLog.user_id == user_id,
                GenerationLog.created_at >= cutoff,
            )
        )
        return int(count or 0)

    def get_quota_status(self, user: User) -> QuotaStatus:
        hourly_limit = self._get_hourly_limit(user)
        hourly_used = self._count_generations_last_hour(user.id)
        hourly_remaining = max(0, hourly_limit - hourly_used)

        if hasattr(self, "_get_daily_limit"):
            daily_limit = self._get_daily_limit(user)
        elif user.role == "admin":
            daily_limit = 9999
        elif user.plan_tier == "premium":
            daily_limit = getattr(settings, "PREMIUM_DAILY_AI_LIMIT", 100)
        else:
            daily_limit = getattr(settings, "FREE_DAILY_AI_LIMIT", 20)

        if hasattr(self, "_count_generations_last_day"):
            daily_used = self._count_generations_last_day(user.id)
        else:
            daily_used = hourly_used
        daily_remaining = max(0, daily_limit - daily_used)

        payload: dict[str, Any] = {}
        for field_name, field_info in QuotaStatus.model_fields.items():
            if field_name == "plan_tier":
                payload[field_name] = user.plan_tier
            elif field_name in {"hourly_limit", "limit"}:
                payload[field_name] = hourly_limit
            elif field_name in {"used", "used_this_hour", "hourly_used"}:
                payload[field_name] = hourly_used
            elif field_name in {"remaining", "remaining_this_hour", "hourly_remaining"}:
                payload[field_name] = hourly_remaining
            elif field_name == "daily_limit":
                payload[field_name] = daily_limit
            elif field_name == "daily_used":
                payload[field_name] = daily_used
            elif field_name == "daily_remaining":
                payload[field_name] = daily_remaining
            elif field_name in {"reset_after_seconds", "reset_seconds"}:
                payload[field_name] = 60
            elif not field_info.is_required():
                payload[field_name] = field_info.default

        return QuotaStatus(**payload)

    def _enforce_and_record_quota(self, user: User, action: str, model_used: str) -> None:
        limit = self._get_hourly_limit(user)
        used = self._count_generations_last_hour(user.id)
        if used >= limit:
            raise QuotaExceededError(
                f"Hourly AI generation limit ({limit}/hour on {user.plan_tier} plan) reached.",
                details={"plan_tier": user.plan_tier, "hourly_limit": limit, "used": used},
            )

        log_kwargs: dict[str, Any] = {"user_id": user.id}
        cols = set(GenerationLog.__table__.columns.keys())
        if "action" in cols:
            log_kwargs["action"] = action
        if "endpoint" in cols:
            log_kwargs["endpoint"] = action
        if "model_used" in cols:
            log_kwargs["model_used"] = model_used
        if "model_name" in cols:
            log_kwargs["model_name"] = model_used

        self.db.add(GenerationLog(**log_kwargs))
        self.db.commit()

    # ------------------------------------------------------------------ #
    # Mermaid / visual helpers
    # ------------------------------------------------------------------ #
    @staticmethod
    def _sanitize_mermaid_code(raw_code: str | None) -> str | None:
        if not raw_code:
            return None
        cleaned = raw_code.strip()
        cleaned = re.sub(r"^```(?:mermaid)?\s*", "", cleaned, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s*```$", "", cleaned).strip()
        if not cleaned:
            return None

        lines = [line for line in cleaned.splitlines() if line.strip()]
        if not lines:
            return None

        first_line = lines[0].strip()
        if not any(first_line.startswith(prefix) for prefix in VALID_MERMAID_PREFIXES):
            return None

        return "\n".join(lines)

    def _apply_visual_gatekeeper(
        self,
        visual_mode: str,
        score: int,
        raw_visual_type: str,
        raw_diagram_code: str | None,
        reason: str,
    ) -> tuple[str, str | None, str]:
        if visual_mode == "none":
            return VisualType.NONE.value, None, "Visual diagrams disabled for this document."

        if visual_mode == "auto" and score < self.VISUAL_NECESSITY_THRESHOLD:
            return (
                VisualType.NONE.value,
                None,
                reason or f"Visual necessity score ({score}/10) below threshold; kept clean text layout.",
            )

        if visual_mode == "ascii":
            code = (raw_diagram_code or "").strip()
            if not code:
                return VisualType.NONE.value, None, "No ASCII diagram returned."
            return VisualType.ASCII.value, code, reason

        normalized_type = (raw_visual_type or "").strip().lower()
        if normalized_type == VisualType.ASCII.value and visual_mode == "auto":
            code = (raw_diagram_code or "").strip()
            return (VisualType.ASCII.value, code, reason) if code else (VisualType.NONE.value, None, reason)

        sanitized_mermaid = self._sanitize_mermaid_code(raw_diagram_code)
        if not sanitized_mermaid:
            return (
                VisualType.NONE.value,
                None,
                "Diagram omitted because syntax could not be verified.",
            )
        return VisualType.MERMAID.value, sanitized_mermaid, reason

    @staticmethod
    def _build_diagram_instructions(visual_mode: str, diagram_style: str) -> str:
        if visual_mode == "none":
            return (
                "Set visual_necessity_score=1, visual_type='none', diagram_code='' "
                "because diagrams are disabled."
            )

        style_guidance = {
            "flowchart": (
                "Generate a rich Mermaid flowchart ('flowchart TD' or 'flowchart LR') using semantic node shapes: "
                "([Stadium]) for start/end actors, [(Cylinder)] for databases/caches, {Diamond} for decisions/checks, "
                "[[Subroutine]] for services/modules, and {{Hexagon}} for workers/auth gates. "
                "Group related tiers inside 'subgraph TierName [Tier Label] ... end' blocks. "
                "At the bottom of the flowchart, define tasteful pastel architectural classes and assign them to nodes: "
                "classDef client fill:#e0f2fe,stroke:#0284c7,color:#0f172a; "
                "classDef service fill:#dcfce7,stroke:#16a34a,color:#0f172a; "
                "classDef queue fill:#fef3c7,stroke:#d97706,color:#0f172a; "
                "classDef storage fill:#ede9fe,stroke:#7c3aed,color:#0f172a;"
            ),
            "sequence": (
                "Generate a Mermaid 'sequenceDiagram' with 'autonumber', clear participants/actors, "
                "synchronous (->>) and response (-->>) arrows, and 'alt'/'else' blocks where appropriate."
            ),
            "er": (
                "Generate a Mermaid 'erDiagram' showing entities, primary/foreign keys, and crow's-foot "
                "cardinality relationships (||--o{, ||--||, }o--o{)."
            ),
            "gantt": (
                "Generate a Mermaid 'gantt' chart with 'dateFormat YYYY-MM-DD', logical 'section' phases, "
                "and sequential task durations (e.g., 4d, 5d)."
            ),
            "auto": (
                "Choose the highest-value Mermaid diagram type for this document: "
                "'flowchart TD' (with semantic shapes: ([Stadium]) actors, [(Cylinder)] databases, "
                "{Diamond} decisions, [[Subroutine]] microservices, {{Hexagon}} auth/workers, and subgraphs), "
                "'sequenceDiagram' for API/protocol interactions, 'erDiagram' for data models, or 'gantt' for timelines."
            ),
        }[diagram_style]

        return (
            f"Visual Blueprint Rules:\n"
            f"- Rate visual_necessity_score from 1 to 10 (1-5 = simple text/copy task where a diagram adds clutter; "
            f"6-10 = system architecture, multi-step workflow, protocol sequence, database schema, or phased roadmap).\n"
            f"- If visual_necessity_score < 6 and visual_mode='{visual_mode}', set visual_type='none' and diagram_code=''.\n"
            f"- Otherwise set visual_type='mermaid' and write valid Mermaid syntax with simple alphanumeric node IDs "
            f"(e.g., N1, DB1, AUTH) and double-quoted labels so special characters never break parsing.\n"
            f"- {style_guidance}"
        )

    # ------------------------------------------------------------------ #
    # Prompt builders
    # ------------------------------------------------------------------ #
    def _build_document_prompt(self, req: AIGenerateProposalRequest) -> tuple[str, type]:
        doc_type = req.doc_type
        meta = req.metadata_json or {}
        diagram_rules = self._build_diagram_instructions(req.visual_mode, req.diagram_style)
        ref_block = self._format_reference_block(req)

        if doc_type == DocumentType.ASSIGNMENT:
            context_lines = [
                f"- Course: {meta.get('course_code', '')} {meta.get('course_title', '')}".strip(),
                f"- Author(s): {meta.get('student_name', '')} ({meta.get('enrollment_id', '')})".strip(),
                f"- Partner: {meta.get('partner_name', '')} ({meta.get('partner_id', '')})".strip(),
                f"- Instructor: {meta.get('instructor_name', '')}".strip(),
            ]
            context_block = "\n".join(line for line in context_lines if len(line) > 12)
            prompt = (
                "You are an academic computer science and engineering writing assistant. "
                "Draft a rigorous, well-structured university assignment or lab report.\n\n"
                f"Assignment / Lab Brief:\n{req.project_brief}\n{ref_block}\n"
                f"Course Metadata:\n{context_block or 'Standard undergraduate submission'}\n\n"
                "Section Requirements:\n"
                "- title: Formal academic title\n"
                "- abstract: Concise 3-4 sentence abstract\n"
                "- problem_statement: Clear Problem Statement, Background & Objectives\n"
                "- methodology_and_design: Detailed Methodology, Algorithms & System Architecture\n"
                "- implementation_and_analysis: Implementation Walkthrough, Test Cases & Complexity/Results Analysis\n"
                "- conclusion_and_references: Concise Conclusion followed by 3-5 formal IEEE/APA references\n"
                "- keywords: 4-6 academic keywords\n\n"
                f"{diagram_rules}"
            )
            return prompt, GeminiAssignmentSchema

        if doc_type == DocumentType.CV_RESUME:
            context_lines = [
                f"- Candidate Name: {meta.get('candidate_name', '')}",
                f"- Target Role: {meta.get('target_role', '')}",
                f"- Location / Contact: {meta.get('location', '')} | {meta.get('email', '')} | {meta.get('phone', '')}",
                f"- Links: GitHub={meta.get('github_url', '')}, LinkedIn={meta.get('linkedin_url', '')}, Portfolio={meta.get('portfolio_url', '')}",
            ]
            context_block = "\n".join(
                line for line in context_lines if line.split(":", 1)[-1].strip()
            )
            cv_diagram_rules = (
                "For CVs/Resumes, keep visual_necessity_score=2, visual_type='none', and diagram_code='' "
                "unless the user explicitly forced visual_mode='mermaid'."
                if req.visual_mode == "auto"
                else diagram_rules
            )
            prompt = (
                "You are an executive technical recruiter and resume architect. "
                "Transform the candidate's background into an ATS-friendly, high-impact single-page A4 CV/Resume.\n\n"
                f"Candidate Background & Target Role:\n{req.project_brief}\n{ref_block}\n"
                f"Profile Details:\n{context_block or 'Extract from brief'}\n\n"
                "Section Requirements:\n"
                "- full_name_and_headline: 'Full Name — Target Role Title'\n"
                "- target_role: Target job title\n"
                "- professional_summary: Crisp 3-sentence executive summary highlighting impact, stack, and domain focus\n"
                "- technical_skills: Categorized bullet list (Languages, Frameworks & APIs, Databases & Cloud, Tools)\n"
                "- experience_and_projects: Action-verb bullet points with concrete technical outcomes and metrics\n"
                "- education_and_certifications: Degree, university, expected graduation, CGPA, and key certifications\n"
                "- core_competencies: 5-7 concise skill tags\n\n"
                f"{cv_diagram_rules}"
            )
            return prompt, GeminiCvResumeSchema

        if doc_type == DocumentType.REPORT:
            context_lines = [
                f"- Prepared By: {meta.get('author_name', '')}",
                f"- Organization: {meta.get('organization', '')}",
                f"- Target Audience: {meta.get('target_audience', '')}",
            ]
            context_block = "\n".join(
                line for line in context_lines if line.split(":", 1)[-1].strip()
            )
            prompt = (
                "You are an executive technical recruiter and resume architect. "
                "Transform the candidate's background into an ATS-friendly, high-impact single-page A4 CV/Resume. "
                "NEVER write narrative paragraphs for experience, projects, skills, or education—use structured entries and crisp bullet points.\n\n"
                f"Candidate Background & Target Role:\n{req.project_brief}{ref_block}\n\n"
                f"Profile Details:\n{context_block or 'Extract from brief'}\n\n"
                "Section Requirements:\n"
                "- full_name_and_headline: Candidate full name\n"
                "- target_role: Target job title\n"
                "- professional_summary: Crisp 2-3 sentence executive summary highlighting core expertise, tech stack, and measurable impact\n"
                "- technical_skills: Clean 2-column Markdown table ('| Category | Technologies & Tools |') covering Languages, Frameworks & APIs, Databases & Cloud, and Developer Tools\n"
                "- experience_entries: 3-5 structured work experience and key technical project entries, each with title_or_role, organization_or_stack, date_range, and 2-4 concise action-verb bullets with concrete technical metrics\n"
                "- education_entries: Structured degree(s) and key certifications, each with degree_or_cert, institution, year_or_status, and 1-2 concise detail bullets (CGPA, relevant coursework, honors, or credential ID)\n"
                "- core_competencies: 5-7 concise ATS skill keywords\n\n"
                f"{cv_diagram_rules}"
            )
            return prompt, GeminiReportSchema

        # Default: Commercial Freelance Proposal
        requested_currency = (req.currency or "USD").strip().upper()
        if requested_currency == "AUTO":
            currency_instruction = (
                "Detect the currency mentioned in the project brief (e.g., PKR, INR, EUR, GBP, AED, SAR, CAD, AUD). "
                "If none is mentioned, default to USD. Return the 3-letter ISO currency code in 'currency' and "
                "price all 'suggested_items' in that currency."
            )
            budget_label = f"{req.budget_hint:,.2f}" if req.budget_hint else ""
        else:
            currency_instruction = (
                f"Use {requested_currency} as the currency for all 'suggested_items' unit prices, "
                f"budget totals, and payment 'terms'. Return 'currency': '{requested_currency}'."
            )
            budget_label = f"{requested_currency} {req.budget_hint:,.2f}" if req.budget_hint else ""

        budget_note = (
            f"Target client budget hint: {budget_label} ({req.pricing_type.value})."
            if req.budget_hint
            else f"Pricing model: {req.pricing_type.value}."
        )
        prompt = (
            "You are a senior freelance proposal architect. Draft a clear, persuasive, client-ready project proposal.\n\n"
            f"Project Brief:\n{req.project_brief}\n{ref_block}\n"        
            f"{budget_note}\n"
            f"Currency Rule: {currency_instruction}\n\n"
            "Section Requirements:\n"
            "- title: Persuasive, outcome-focused proposal title\n"
            "- currency: 3-letter ISO currency code (e.g., USD, PKR, INR, EUR, GBP, AED)\n"
            "- scope: Project Overview & Scope of Work\n"
            "- deliverables: Concrete Deliverables & Acceptance Criteria\n"
            "- timeline: Phased Delivery Timeline & Milestones\n"
            "- terms: Payment Terms, Revisions & Support Policy\n"
            "- suggested_items: 2-5 realistic line items with description, quantity, unit_price, and milestone_date\n\n"
            f"{diagram_rules}"
        )
        return prompt, GeminiProposalSchema

    # ------------------------------------------------------------------ #
    # Gemini call
    # ------------------------------------------------------------------ #
    def _call_gemini_structured(self, prompt: str, schema: type):
        client = self._get_client()
        candidates = [
            getattr(settings, "GEMINI_MODEL", ""),
            "gemini-3.5-flash-lite",
            getattr(settings, "GEMINI_PRIMARY_MODEL", ""),
            getattr(settings, "GEMINI_FALLBACK_MODEL", ""),
            "gemini-3.5-flash",
        ]
        models_to_try = list(dict.fromkeys(m.strip() for m in candidates if m and m.strip()))
        last_error: Exception | None = None

        for model_name in models_to_try:
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=schema,
                        temperature=0.4,
                    ),
                )
                if response.parsed is not None:
                    return response.parsed, model_name
                if response.text:
                    data = json.loads(response.text)
                    return schema.model_validate(data), model_name
            except Exception as exc:
                logger.exception("Gemini structured call failed on model '%s'", model_name)
                last_error = exc
                continue

        reason = str(last_error) if last_error else "Empty model response"
        raise AIServiceError(
            f"Gemini generation failed: {reason[:240]}",
            details={"reason": reason, "models_tried": models_to_try},
        )

    # ------------------------------------------------------------------ #
    # Normalization
    # ------------------------------------------------------------------ #
    def _normalize_generated_fields(
        self,
        doc_type: DocumentType,
        parsed: Any,
        base_metadata: dict[str, Any],
        requested_currency: str = "USD",
    ) -> tuple[str, str, str, str, str, dict[str, Any], list[AISuggestedItem], str]:
        merged_meta = dict(base_metadata or {})
        req_curr = (requested_currency or "USD").strip().upper()

        if doc_type == DocumentType.ASSIGNMENT and isinstance(parsed, GeminiAssignmentSchema):
            if parsed.abstract:
                merged_meta["abstract"] = parsed.abstract
            if parsed.keywords:
                merged_meta["keywords"] = parsed.keywords
            return (
                parsed.title,
                parsed.problem_statement,
                parsed.methodology_and_design,
                parsed.implementation_and_analysis,
                parsed.conclusion_and_references,
                merged_meta,
                [],
                "USD",
            )

        if doc_type == DocumentType.CV_RESUME and isinstance(parsed, GeminiCvResumeSchema):
            if parsed.target_role and not merged_meta.get("target_role"):
                merged_meta["target_role"] = parsed.target_role
            if parsed.core_competencies:
                merged_meta["core_competencies"] = parsed.core_competencies

            exp_blocks: list[str] = []
            for entry in parsed.experience_entries:
                header_parts = [f"**{entry.title_or_role.strip()}**"]
                if entry.organization_or_stack.strip():
                    header_parts.append(entry.organization_or_stack.strip())
                if entry.date_range.strip():
                    header_parts.append(entry.date_range.strip())
                lines = [" | ".join(header_parts)]
                for b in entry.bullets:
                    clean_b = b.strip().lstrip("-•* ").strip()
                    if clean_b:
                        lines.append(f"- {clean_b}")
                exp_blocks.append("\n".join(lines))

            edu_blocks: list[str] = []
            for edu in parsed.education_entries:
                header_parts = [f"**{edu.degree_or_cert.strip()}**"]
                if edu.institution.strip():
                    header_parts.append(edu.institution.strip())
                if edu.year_or_status.strip():
                    header_parts.append(edu.year_or_status.strip())
                lines = [" | ".join(header_parts)]
                for d in edu.details:
                    clean_d = d.strip().lstrip("-•* ").strip()
                    if clean_d:
                        lines.append(f"- {clean_d}")
                edu_blocks.append("\n".join(lines))

            formatted_experience = (
                "\n\n".join(exp_blocks) if exp_blocks else parsed.experience_and_projects
            )
            formatted_education = (
                "\n\n".join(edu_blocks) if edu_blocks else parsed.education_and_certifications
            )

            return (
                parsed.full_name_and_headline,
                parsed.professional_summary,
                parsed.technical_skills,
                formatted_experience,
                formatted_education,
                merged_meta,
                [],
                "USD",
            )

        if doc_type == DocumentType.REPORT and isinstance(parsed, GeminiReportSchema):
            if parsed.key_takeaways:
                merged_meta["key_takeaways"] = parsed.key_takeaways
            return (
                parsed.title,
                parsed.executive_summary,
                parsed.objectives_and_findings,
                parsed.architecture_and_analysis,
                parsed.recommendations,
                merged_meta,
                [],
                "USD",
            )

        if not hasattr(parsed, "title") or not hasattr(parsed, "scope"):
            raise AIServiceError(
                "Gemini returned an unexpected schema for the requested document type.",
                details={"doc_type": doc_type.value, "type": type(parsed).__name__},
            )

        parsed_curr = (getattr(parsed, "currency", "") or "").strip().upper()
        resolved_currency = (
            parsed_curr
            if req_curr == "AUTO" and len(parsed_curr) >= 3
            else ("USD" if req_curr == "AUTO" else req_curr)
        )
        merged_meta["currency"] = resolved_currency

        if getattr(parsed, "executive_hook", ""):
            merged_meta["executive_hook"] = parsed.executive_hook

        raw_items = getattr(parsed, "suggested_items", []) or []
        items = [
            AISuggestedItem(
                description=(getattr(item, "description", "") or "Project Deliverable").strip(),
                quantity=Decimal(str(max(0.01, round(float(getattr(item, "quantity", 1)), 2)))),
                unit_price=Decimal(str(max(0.0, round(float(getattr(item, "unit_price", 0)), 2)))),
                milestone_date=(getattr(item, "milestone_date", None) or "").strip() or None,
            )
            for item in raw_items
        ]
        return (
            parsed.title,
            parsed.scope,
            parsed.deliverables,
            parsed.timeline,
            parsed.terms,
            merged_meta,
            items,
            resolved_currency,
        )

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #
    def generate_proposal(
        self,
        current_user: User,
        req: AIGenerateProposalRequest,
    ) -> AIGenerateProposalResponse:
        if req.save_as_draft and req.doc_type == DocumentType.PROPOSAL and req.client_id is None:
            raise ValidationError("client_id is required when save_as_draft is enabled for proposals.")

        limit = self._get_hourly_limit(current_user)
        used = self._count_generations_last_hour(current_user.id)
        if used >= limit:
            raise QuotaExceededError(
                f"Hourly AI generation limit ({limit}/hour on {current_user.plan_tier} plan) reached.",
                details={"plan_tier": current_user.plan_tier, "hourly_limit": limit, "used": used},
            )

        prompt, schema = self._build_document_prompt(req)
        parsed, model_used = self._call_gemini_structured(prompt, schema)

        visual_type, diagram_code, visual_reason = self._apply_visual_gatekeeper(
            visual_mode=req.visual_mode,
            score=parsed.visual_necessity_score,
            raw_visual_type=parsed.visual_type,
            raw_diagram_code=parsed.diagram_code,
            reason=parsed.visual_reason,
        )

        title, scope, deliverables, timeline, terms, merged_meta, suggested_items, resolved_currency = (
            self._normalize_generated_fields(
                req.doc_type,
                parsed,
                req.metadata_json,
                requested_currency=req.currency,
            )
        )

        self._enforce_and_record_quota(
            current_user,
            action=f"generate_{req.doc_type.value}",
            model_used=model_used,
        )

        saved_proposal = None
        if req.save_as_draft:
            if req.template_id:
                template = self.template_repo.get_by_id(req.template_id)
            else:
                active = self.template_repo.list_active()
                template = active[0] if active else None
            if not template:
                raise ValidationError("No active document template is available.")

            item_creates = [
                ProposalItemCreate(
                    description=item.description,
                    quantity=item.quantity,
                    unit_price=item.unit_price,
                    milestone_date=item.milestone_date,
                    sort_order=idx,
                )
                for idx, item in enumerate(suggested_items)
            ]
            if req.doc_type == DocumentType.PROPOSAL and not item_creates:
                item_creates = [
                    ProposalItemCreate(
                        description="Project Delivery & Implementation",
                        quantity=Decimal("1.00"),
                        unit_price=req.budget_hint or Decimal("500.00"),
                    )
                ]

            saved_proposal = ProposalService(self.db).create_proposal(
                current_user,
                ProposalCreate(
                    doc_type=req.doc_type,
                    client_id=req.client_id,
                    template_id=template.id,
                    metadata_json=merged_meta,
                    title=title,
                    scope=scope,
                    deliverables=deliverables,
                    timeline=timeline,
                    terms=terms,
                    accent_color=template.default_accent_color,
                    visual_type=VisualType(visual_type),
                    diagram_code=diagram_code,
                    pricing_type=req.pricing_type,
                    items=item_creates,
                ),
            )

        return AIGenerateProposalResponse(
            doc_type=req.doc_type.value,
            currency=resolved_currency,
            title=title,
            scope=scope,
            deliverables=deliverables,
            timeline=timeline,
            terms=terms,
            metadata_json=merged_meta,
            visual_necessity_score=parsed.visual_necessity_score,
            visual_type=visual_type,
            diagram_code=diagram_code,
            visual_reason=visual_reason,
            suggested_items=suggested_items,
            saved_proposal=saved_proposal,
            model_used=model_used,
            quota=self.get_quota_status(current_user),
        )

    def regenerate_visual(
        self,
        current_user: User,
        req: AIRegenerateVisualRequest,
    ) -> AIRegenerateVisualResponse:
        limit = self._get_hourly_limit(current_user)
        used = self._count_generations_last_hour(current_user.id)
        if used >= limit:
            raise QuotaExceededError(
                f"Hourly AI generation limit ({limit}/hour on {current_user.plan_tier} plan) reached.",
                details={"plan_tier": current_user.plan_tier, "hourly_limit": limit, "used": used},
            )

        diagram_rules = self._build_diagram_instructions(req.visual_mode, req.diagram_style)
        prompt = (
            "You are a software and systems diagramming specialist. Generate or refine a clean visual blueprint "
            "for the following document.\n\n"
            f"Document Type: {req.doc_type.value}\n"
            f"Title: {req.title}\n"
            f"Overview / Scope:\n{req.scope}\n\n"
            f"Details / Methodology:\n{req.deliverables}\n\n"
            f"Timeline / Analysis:\n{req.timeline}\n\n"
            f"Existing Diagram (if refining):\n{req.current_diagram_code or 'None'}\n\n"
            f"Extra User Instructions:\n{req.instructions or 'Make it clear, well-grouped, and visually balanced.'}\n\n"
            f"{diagram_rules}"
        )

        parsed, model_used = self._call_gemini_structured(prompt, GeminiVisualOnlySchema)
        visual_type, diagram_code, visual_reason = self._apply_visual_gatekeeper(
            visual_mode=req.visual_mode,
            score=parsed.visual_necessity_score,
            raw_visual_type=parsed.visual_type,
            raw_diagram_code=parsed.diagram_code,
            reason=parsed.visual_reason,
        )

        self._enforce_and_record_quota(
            current_user,
            action="regenerate_visual",
            model_used=model_used,
        )

        return AIRegenerateVisualResponse(
            visual_necessity_score=parsed.visual_necessity_score,
            visual_type=visual_type,
            diagram_code=diagram_code,
            visual_reason=visual_reason,
            quota=self.get_quota_status(current_user),
        )