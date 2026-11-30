import math
import re
import textwrap
from datetime import datetime, timedelta, timezone
from decimal import Decimal

from google import genai
from google.genai import types
from google.genai.errors import APIError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import BidKitException, QuotaExceededError, ValidationError
from app.models.proposal import VisualType
from app.models.user import PlanTier, User
from app.repositories.generation_log_repository import GenerationLogRepository
from app.schemas.ai import (
    AIGenerateProposalRequest,
    AIGenerateProposalResponse,
    AIRegenerateVisualRequest,
    AIRegenerateVisualResponse,
    GeminiProposalSchema,
    GeminiVisualOnlySchema,
    VisualMode,
)
from app.schemas.auth import QuotaStatus
from app.schemas.proposal import ProposalCreate, ProposalItemCreate, ProposalUpdate
from app.services.proposal_service import ProposalService


class VisualGatekeeper:
    """Two-stage filter ensuring diagrams are added only when structurally valuable."""

    NON_STRUCTURAL_KEYWORDS = {
        "blog post",
        "article writing",
        "copywriting",
        "proofreading",
        "translation",
        "translate",
        "voiceover",
        "voice over",
        "transcription",
        "data entry",
        "social media caption",
        "instagram caption",
        "resume writing",
    }

    VALID_MERMAID_PREFIXES = (
        "graph ",
        "flowchart ",
        "sequencediagram",
        "erdiagram",
        "gantt",
        "statediagram",
    )

    MAX_ASCII_WIDTH = 68

    @classmethod
    def is_non_structural_brief(cls, brief: str) -> bool:
        cleaned = brief.strip().lower()
        if len(cleaned) < 80:
            return True
        return any(kw in cleaned for kw in cls.NON_STRUCTURAL_KEYWORDS)

    @staticmethod
    def _strip_code_fences(raw: str | None) -> str:
        if not raw:
            return ""
        text = raw.strip()
        text = re.sub(r"^```[a-zA-Z0-9_-]*\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
        return text.strip()

    @classmethod
    def _format_ascii_safe(cls, code: str) -> str:
        lines = code.splitlines()
        bounded: list[str] = []
        for line in lines[:28]:  # Cap vertical height so A4 single-page flow stays balanced
            if len(line) <= cls.MAX_ASCII_WIDTH:
                bounded.append(line.rstrip())
            else:
                wrapped = textwrap.wrap(line, width=cls.MAX_ASCII_WIDTH) or [line[: cls.MAX_ASCII_WIDTH]]
                bounded.extend(wrapped)
        return "\n".join(bounded).strip()

    @classmethod
    def evaluate_and_sanitize(
        cls,
        score: int,
        raw_type: str,
        raw_code: str | None,
        reason: str,
        mode: str,
    ) -> tuple[str, str | None, int, str]:
        if mode == VisualMode.NONE.value:
            return VisualType.NONE.value, None, min(score, 3), "Diagrams disabled by user preference."

        # In auto mode, enforce necessity threshold >= 7
        if mode == VisualMode.AUTO.value and score < 7:
            return (
                VisualType.NONE.value,
                None,
                score,
                reason or "Visual necessity score below threshold; kept clean text layout.",
            )

        target_type = raw_type if mode == VisualMode.AUTO.value else mode
        cleaned_code = cls._strip_code_fences(raw_code)

        if not cleaned_code or target_type == VisualType.NONE.value:
            return VisualType.NONE.value, None, score, reason

        if target_type == VisualType.MERMAID.value:
            first_line = cleaned_code.splitlines()[0].strip().lower()
            if not first_line.startswith(cls.VALID_MERMAID_PREFIXES):
                cleaned_code = f"flowchart TD\n{cleaned_code}"
            return VisualType.MERMAID.value, cleaned_code, score, reason

        if target_type == VisualType.ASCII.value:
            ascii_safe = cls._format_ascii_safe(cleaned_code)
            return VisualType.ASCII.value, ascii_safe, score, reason

        return VisualType.NONE.value, None, score, reason


class AIService:
    def __init__(self, db: Session):
        self.db = db
        self.log_repo = GenerationLogRepository(db)

    def _limits_for_user(self, user: User) -> tuple[int, int]:
        is_premium = user.plan_tier == PlanTier.PREMIUM.value
        hourly = settings.PREMIUM_HOURLY_LIMIT if is_premium else settings.FREE_HOURLY_LIMIT
        daily = settings.PREMIUM_DAILY_LIMIT if is_premium else settings.FREE_DAILY_LIMIT
        return hourly, daily

    def get_quota_status(self, user: User) -> QuotaStatus:
        hourly_used, daily_used, _ = self.log_repo.get_usage_stats(user.id)
        hourly_limit, daily_limit = self._limits_for_user(user)
        return QuotaStatus(
            plan_tier=user.plan_tier,
            hourly_used=hourly_used,
            hourly_limit=hourly_limit,
            daily_used=daily_used,
            daily_limit=daily_limit,
        )

    def enforce_quota(self, user: User) -> None:
        hourly_used, daily_used, oldest_in_hour = self.log_repo.get_usage_stats(user.id)
        hourly_limit, daily_limit = self._limits_for_user(user)

        if hourly_used >= hourly_limit:
            retry_minutes = 60
            if oldest_in_hour:
                if oldest_in_hour.tzinfo is None:
                    oldest_in_hour = oldest_in_hour.replace(tzinfo=timezone.utc)
                reset_at = oldest_in_hour + timedelta(hours=1)
                remaining_sec = max(60.0, (reset_at - datetime.now(timezone.utc)).total_seconds())
                retry_minutes = math.ceil(remaining_sec / 60)

            raise QuotaExceededError(
                f"Hourly AI generation limit reached ({hourly_used}/{hourly_limit} on {user.plan_tier} plan). "
                f"Try again in ~{retry_minutes} min or upgrade to Premium for {settings.PREMIUM_HOURLY_LIMIT}/hr.",
                details={
                    "plan_tier": user.plan_tier,
                    "hourly_used": hourly_used,
                    "hourly_limit": hourly_limit,
                    "retry_after_minutes": retry_minutes,
                },
            )

        if daily_used >= daily_limit:
            raise QuotaExceededError(
                f"Daily AI generation limit reached ({daily_used}/{daily_limit} on {user.plan_tier} plan).",
                details={
                    "plan_tier": user.plan_tier,
                    "daily_used": daily_used,
                    "daily_limit": daily_limit,
                },
            )

    def _get_client(self) -> genai.Client:
        if not settings.GEMINI_API_KEY or settings.GEMINI_API_KEY.startswith("your-"):
            raise ValidationError("GEMINI_API_KEY is not configured in Backend/.env.")
        return genai.Client(api_key=settings.GEMINI_API_KEY)

    def _call_gemini_structured(self, prompt: str, schema: type):
        client = self._get_client()
        models_to_try = [settings.GEMINI_PRIMARY_MODEL, settings.GEMINI_FALLBACK_MODEL]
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
                    return schema.model_validate_json(response.text), model_name
            except APIError as exc:
                last_error = exc
                if exc.code in (404, 429, 503):
                    continue
                raise BidKitException(
                    f"Gemini API error ({exc.code}): {exc.message}",
                    details={"model": model_name, "upstream_code": exc.code},
                    status_code=502,
                ) from exc

        raise BidKitException(
            "AI service could not complete generation across primary and fallback models.",
            details={"upstream_error": str(last_error)},
            status_code=502,
        )

    def generate_proposal(
        self,
        current_user: User,
        payload: AIGenerateProposalRequest,
    ) -> AIGenerateProposalResponse:
        if payload.save_as_draft and (not payload.client_id or not payload.template_id):
            raise ValidationError("client_id and template_id are required when save_as_draft is true.")

        self.enforce_quota(current_user)

        skip_visuals = (
            payload.visual_mode == VisualMode.NONE
            or (
                payload.visual_mode == VisualMode.AUTO
                and VisualGatekeeper.is_non_structural_brief(payload.project_brief)
            )
        )

        visual_instruction = (
            "Set visual_necessity_score=2, visual_type='none', diagram_code=null because this project does not benefit from a diagram."
            if skip_visuals
            else (
                f"Visual mode preference: '{payload.visual_mode.value}'. "
                "Score visual_necessity_score from 1 to 10 based on whether a diagram genuinely clarifies architecture, "
                "system workflows, data pipelines, or phased milestones. "
                "Only choose 'mermaid' (valid flowchart TD or sequenceDiagram, no markdown fences) or 'ascii' "
                "(strictly <= 65 characters wide, no markdown fences) if score >= 7 (or if explicitly requested). Otherwise set visual_type='none'."
            )
        )

        prompt = f"""
You are a senior freelance proposal architect. Draft a clear, persuasive, client-ready project proposal.

Project Brief:
{payload.project_brief.strip()}

Pricing Model: {payload.pricing_type.value} ({'use estimated hours as quantity and hourly rate as unit_price' if payload.pricing_type.value == 'hourly' else 'use deliverable units as quantity and fixed price as unit_price'})
Budget / Rate Guidance: {payload.budget_hint or 'Estimate realistic mid-market freelance rates'}

Requirements:
- Write concise, high-impact prose for scope, deliverables (bulleted lines), timeline (phased weeks/milestones), and terms.
- Provide 2 to 6 realistic line items in suggested_items with positive quantities and unit prices.
- {visual_instruction}
""".strip()

        parsed: GeminiProposalSchema
        parsed, model_used = self._call_gemini_structured(prompt, GeminiProposalSchema)

        visual_type, diagram_code, final_score, final_reason = VisualGatekeeper.evaluate_and_sanitize(
            score=parsed.visual_necessity_score,
            raw_type=parsed.visual_type,
            raw_code=parsed.diagram_code,
            reason=parsed.visual_reason,
            mode=payload.visual_mode.value,
        )

        clean_items = [
            ProposalItemCreate(
                description=item.description[:250],
                quantity=max(Decimal("1"), Decimal(str(round(item.quantity, 2)))),
                unit_price=max(Decimal("0"), Decimal(str(round(item.unit_price, 2)))),
                milestone_date=item.milestone_date[:45] if item.milestone_date else None,
            )
            for item in (parsed.suggested_items or [])
        ] or [
            ProposalItemCreate(
                description="Core Project Implementation",
                quantity=Decimal("1"),
                unit_price=Decimal("500.00"),
            )
        ]

        # Record quota usage only after successful generation
        self.log_repo.log_success(
            user_id=current_user.id,
            endpoint="POST /api/v1/ai/generate-proposal",
            model_used=model_used,
        )
        updated_quota = self.get_quota_status(current_user)

        saved_proposal = None
        if payload.save_as_draft and payload.client_id and payload.template_id:
            saved_proposal = ProposalService(self.db).create_proposal(
                current_user,
                ProposalCreate(
                    client_id=payload.client_id,
                    template_id=payload.template_id,
                    title=parsed.title[:195],
                    scope=parsed.scope,
                    deliverables=parsed.deliverables,
                    timeline=parsed.timeline,
                    terms=parsed.terms,
                    visual_type=VisualType(visual_type),
                    diagram_code=diagram_code,
                    pricing_type=payload.pricing_type,
                    items=clean_items,
                ),
            )

        return AIGenerateProposalResponse(
            title=parsed.title,
            scope=parsed.scope,
            deliverables=parsed.deliverables,
            timeline=parsed.timeline,
            terms=parsed.terms,
            pricing_type=payload.pricing_type.value,
            suggested_items=clean_items,
            visual_necessity_score=final_score,
            visual_type=visual_type,
            diagram_code=diagram_code,
            visual_reason=final_reason,
            model_used=model_used,
            quota=updated_quota,
            saved_proposal=saved_proposal,
        )

    def regenerate_visual(
        self,
        current_user: User,
        payload: AIRegenerateVisualRequest,
    ) -> AIRegenerateVisualResponse:
        self.enforce_quota(current_user)

        prompt = f"""
Analyze this freelance proposal and generate an architectural or workflow diagram if helpful.
Preferred diagram format: {payload.preferred_type}

Title: {payload.title}
Scope: {payload.scope}
Deliverables: {payload.deliverables}

Rules:
- For 'mermaid', return clean Mermaid syntax starting with 'flowchart TD' or 'sequenceDiagram' (no markdown backticks).
- For 'ascii', keep every line strictly under 65 characters wide using clean box-drawing or +---+ / --> arrows (no markdown backticks).
- Score visual_necessity_score from 1 to 10.
""".strip()

        parsed: GeminiVisualOnlySchema
        parsed, model_used = self._call_gemini_structured(prompt, GeminiVisualOnlySchema)

        visual_type, diagram_code, final_score, final_reason = VisualGatekeeper.evaluate_and_sanitize(
            score=parsed.visual_necessity_score,
            raw_type=parsed.visual_type,
            raw_code=parsed.diagram_code,
            reason=parsed.visual_reason,
            mode=payload.preferred_type,
        )

        self.log_repo.log_success(
            user_id=current_user.id,
            endpoint="POST /api/v1/ai/regenerate-visual",
            model_used=model_used,
        )

        if payload.proposal_id is not None:
            ProposalService(self.db).update_proposal(
                current_user,
                payload.proposal_id,
                ProposalUpdate(
                    visual_type=VisualType(visual_type),
                    diagram_code=diagram_code,
                ),
            )

        return AIRegenerateVisualResponse(
            visual_necessity_score=final_score,
            visual_type=visual_type,
            diagram_code=diagram_code,
            visual_reason=final_reason,
            model_used=model_used,
            quota=self.get_quota_status(current_user),
        )