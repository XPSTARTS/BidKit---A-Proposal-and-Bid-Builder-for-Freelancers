from datetime import datetime, timedelta, timezone
from decimal import Decimal
from urllib.parse import quote

from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, PermissionDeniedError, ValidationError
from app.models.proposal import DocumentType, Proposal, ProposalItem, ProposalStatus
from app.models.user import User
from app.repositories.client_repository import ClientRepository
from app.repositories.proposal_repository import ProposalRepository
from app.repositories.template_repository import TemplateRepository
from app.schemas.proposal import (
    EmailDraftResponse,
    ProposalCreate,
    ProposalItemCreate,
    ProposalLiveTextUpdate,
    ProposalResponse,
    ProposalUpdate,
)
from app.services.exporter_service import ExportedFile, PdfExporter
from app.services.pricing_engine import LineItemInput, PricingEngine


class ProposalService:
    FOLLOWUP_THRESHOLD_DAYS = 5

    def __init__(self, db: Session):
        self.db = db
        self.repo = ProposalRepository(db)
        self.client_repo = ClientRepository(db)
        self.template_repo = TemplateRepository(db)
        self.pdf_exporter = PdfExporter()

    def _to_response(self, proposal: Proposal) -> ProposalResponse:
        dto = ProposalResponse.model_validate(proposal)
        if proposal.status == ProposalStatus.SENT.value and proposal.sent_at is not None:
            sent_dt = (
                proposal.sent_at.replace(tzinfo=timezone.utc)
                if proposal.sent_at.tzinfo is None
                else proposal.sent_at
            )
            elapsed = datetime.now(timezone.utc) - sent_dt
            dto.days_since_sent = max(0, elapsed.days)
            dto.needs_followup = elapsed > timedelta(days=self.FOLLOWUP_THRESHOLD_DAYS)
        else:
            dto.days_since_sent = None
            dto.needs_followup = False
        return dto

    def _get_owned_proposal(self, proposal_id: int, current_user: User) -> Proposal:
        proposal = self.repo.get_by_id(proposal_id)
        if not proposal:
            raise NotFoundError(f"Document with ID {proposal_id} was not found.")
        if proposal.user_id != current_user.id:
            raise PermissionDeniedError("You do not have permission to access this document.")
        return proposal

    def _validate_client_and_template(
        self,
        user_id: int,
        client_id: int | None,
        template_id: int,
        doc_type: str = DocumentType.PROPOSAL.value,
    ):
        if doc_type == DocumentType.PROPOSAL.value and client_id is None:
            raise ValidationError("A client must be selected for freelance proposals.")

        client = None
        if client_id is not None:
            client = self.client_repo.get_by_id(client_id)
            if not client or client.user_id != user_id:
                raise ValidationError("Selected client does not exist in your workspace.")

        template = self.template_repo.get_by_id(template_id)
        if not template or not template.is_active:
            raise ValidationError("Selected document template is unavailable.")
        return client, template

    @staticmethod
    def _build_item_models(items_in: list[ProposalItemCreate]) -> list[ProposalItem]:
        return [
            ProposalItem(
                description=item.description.strip(),
                quantity=item.quantity,
                unit_price=item.unit_price,
                milestone_date=item.milestone_date.strip() if item.milestone_date else None,
                sort_order=idx,
            )
            for idx, item in enumerate(items_in)
        ]

    def create_proposal(self, current_user: User, payload: ProposalCreate) -> ProposalResponse:
        doc_type_val = payload.doc_type.value
        _, template = self._validate_client_and_template(
            current_user.id,
            payload.client_id,
            payload.template_id,
            doc_type=doc_type_val,
        )

        if doc_type_val == DocumentType.PROPOSAL.value and not payload.items:
            raise ValidationError("At least one pricing line item is required for proposals.")

        if payload.items:
            pricing = PricingEngine.compute(
                pricing_type=payload.pricing_type.value,
                items=[LineItemInput(i.description, i.quantity, i.unit_price) for i in payload.items],
                tax_rate=payload.tax_rate,
                discount=payload.discount,
            )
            pricing_type_val = pricing.pricing_type
            subtotal = pricing.subtotal
            tax_rate = pricing.tax_rate
            discount = pricing.discount
            total = pricing.total
        else:
            pricing_type_val = payload.pricing_type.value
            subtotal = Decimal("0.00")
            tax_rate = Decimal("0.00")
            discount = Decimal("0.00")
            total = Decimal("0.00")

        proposal = Proposal(
            user_id=current_user.id,
            client_id=payload.client_id,
            template_id=payload.template_id,
            doc_type=doc_type_val,
            metadata_json=payload.metadata_json or {},
            title=payload.title.strip(),
            scope=payload.scope.strip(),
            deliverables=payload.deliverables.strip(),
            timeline=payload.timeline.strip(),
            terms=payload.terms.strip(),
            accent_color=(payload.accent_color or template.default_accent_color).upper(),
            visual_type=payload.visual_type.value,
            diagram_code=payload.diagram_code,
            pricing_type=pricing_type_val,
            subtotal=subtotal,
            tax_rate=tax_rate,
            discount=discount,
            total=total,
            items=self._build_item_models(payload.items),
        )
        saved = self.repo.save(proposal)
        return self._to_response(saved)

    def list_proposals(
        self,
        current_user: User,
        status: str | None = None,
        search: str | None = None,
        doc_type: str | None = None,
    ) -> list[ProposalResponse]:
        proposals = self.repo.list_by_user(
            current_user.id, status=status, search=search, doc_type=doc_type
        )
        return [self._to_response(p) for p in proposals]

    def get_proposal(self, current_user: User, proposal_id: int) -> ProposalResponse:
        proposal = self._get_owned_proposal(proposal_id, current_user)
        return self._to_response(proposal)

    def update_proposal(
        self,
        current_user: User,
        proposal_id: int,
        payload: ProposalUpdate,
    ) -> ProposalResponse:
        proposal = self._get_owned_proposal(proposal_id, current_user)
        updates = payload.model_dump(exclude_unset=True)

        target_client_id = updates["client_id"] if "client_id" in updates else proposal.client_id
        target_template_id = updates.get("template_id") or proposal.template_id
        self._validate_client_and_template(
            current_user.id,
            target_client_id,
            target_template_id,
            doc_type=proposal.doc_type,
        )

        if "client_id" in updates:
            proposal.client_id = updates["client_id"]

        if "metadata_json" in updates and updates["metadata_json"] is not None:
            proposal.metadata_json = {
                **(proposal.metadata_json or {}),
                **updates["metadata_json"],
            }

        for field in ("template_id", "title", "scope", "deliverables", "timeline", "terms", "diagram_code"):
            if field in updates and updates[field] is not None:
                val = updates[field]
                setattr(proposal, field, val.strip() if isinstance(val, str) else val)

        if "accent_color" in updates and updates["accent_color"]:
            proposal.accent_color = updates["accent_color"].upper()
        if "visual_type" in updates and updates["visual_type"] is not None:
            proposal.visual_type = updates["visual_type"].value

        if payload.items is not None:
            self.repo.replace_items(proposal, self._build_item_models(payload.items))

        if proposal.items:
            new_pricing_type = (
                updates["pricing_type"].value
                if "pricing_type" in updates and updates["pricing_type"] is not None
                else proposal.pricing_type
            )
            new_tax_rate = updates.get("tax_rate", proposal.tax_rate)
            new_discount = updates.get("discount", proposal.discount)

            pricing = PricingEngine.compute(
                pricing_type=new_pricing_type,
                items=[
                    LineItemInput(i.description, Decimal(i.quantity), Decimal(i.unit_price))
                    for i in proposal.items
                ],
                tax_rate=Decimal(new_tax_rate),
                discount=Decimal(new_discount),
            )
            proposal.pricing_type = pricing.pricing_type
            proposal.subtotal = pricing.subtotal
            proposal.tax_rate = pricing.tax_rate
            proposal.discount = pricing.discount
            proposal.total = pricing.total
        else:
            proposal.subtotal = Decimal("0.00")
            proposal.tax_rate = Decimal("0.00")
            proposal.discount = Decimal("0.00")
            proposal.total = Decimal("0.00")

        saved = self.repo.save(proposal)
        return self._to_response(saved)

    def apply_live_text_edit(
        self,
        current_user: User,
        proposal_id: int,
        payload: ProposalLiveTextUpdate,
    ) -> ProposalResponse:
        proposal = self._get_owned_proposal(proposal_id, current_user)
        updates = payload.model_dump(exclude_unset=True)
        for field in ("title", "scope", "deliverables", "timeline", "terms", "diagram_code"):
            if field in updates and updates[field] is not None:
                val = updates[field]
                setattr(proposal, field, val.strip() if isinstance(val, str) else val)

        if "metadata_json" in updates and updates["metadata_json"] is not None:
            proposal.metadata_json = {
                **(proposal.metadata_json or {}),
                **updates["metadata_json"],
            }

        saved = self.repo.save(proposal)
        return self._to_response(saved)

    def transition_status(
        self,
        current_user: User,
        proposal_id: int,
        new_status: ProposalStatus,
    ) -> ProposalResponse:
        proposal = self._get_owned_proposal(proposal_id, current_user)
        proposal.transition_to(new_status)
        saved = self.repo.save(proposal)
        return self._to_response(saved)

    def delete_proposal(self, current_user: User, proposal_id: int) -> None:
        proposal = self._get_owned_proposal(proposal_id, current_user)
        self.repo.delete(proposal)

    def render_proposal_html(
        self,
        current_user: User,
        proposal_id: int,
        rendered_svg: str | None = None,
    ) -> str:
        proposal = self._get_owned_proposal(proposal_id, current_user)
        return self.pdf_exporter.build_html(proposal, current_user, rendered_svg=rendered_svg)
    
    def export_pdf(
        self,
        current_user: User,
        proposal_id: int,
        rendered_svg: str | None = None,
    ) -> ExportedFile:
        proposal = self._get_owned_proposal(proposal_id, current_user)
        exported = self.pdf_exporter.export(proposal, current_user, rendered_svg=rendered_svg)

        if proposal.status == ProposalStatus.DRAFT.value:
            proposal.transition_to(ProposalStatus.EXPORTED)
            self.repo.save(proposal)

        return exported

    def build_email_draft(self, current_user: User, proposal_id: int) -> EmailDraftResponse:
        proposal = self._get_owned_proposal(proposal_id, current_user)
        meta = proposal.metadata_json or {}

        if proposal.client:
            recipient_name = proposal.client.name
            recipient_email = proposal.client.email
            subject = f"Project Proposal: {proposal.title}"
            body = (
                f"Hi {recipient_name},\n\n"
                f"Please find attached our project proposal for \"{proposal.title}\".\n\n"
                f"Summary:\n"
                f"- Estimated Timeline: {proposal.timeline.splitlines()[0] if proposal.timeline else 'As outlined in proposal'}\n"
                f"- Total Investment: ${proposal.total:,.2f} ({proposal.pricing_type.capitalize()})\n\n"
                f"I would be happy to walk through any details or answer questions at your convenience.\n\n"
                f"Best regards,\n"
                f"{current_user.name}"
            )
        else:
            recipient_name = str(meta.get("instructor_name") or meta.get("recipient_name") or "Recipient")
            recipient_email = str(meta.get("recipient_email") or "")
            subject = f"{proposal.doc_type.replace('_', ' ').title()}: {proposal.title}"
            body = (
                f"Hello {recipient_name},\n\n"
                f"Please find attached \"{proposal.title}\".\n\n"
                f"Best regards,\n"
                f"{current_user.name}"
            )

        mailto_url = f"mailto:{quote(recipient_email)}?subject={quote(subject)}&body={quote(body)}"

        return EmailDraftResponse(
            proposal_id=proposal.id,
            recipient_email=recipient_email,
            recipient_name=recipient_name,
            subject=subject,
            body=body,
            mailto_url=mailto_url,
        )