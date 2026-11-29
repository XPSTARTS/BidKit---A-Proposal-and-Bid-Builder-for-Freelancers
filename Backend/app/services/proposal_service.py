from datetime import datetime, timezone
from decimal import Decimal
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, select_autoescape
from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, PermissionDeniedError, ValidationError
from app.models.proposal import Proposal, ProposalItem
from app.models.user import User
from app.repositories.client_repository import ClientRepository
from app.repositories.proposal_repository import ProposalRepository
from app.repositories.template_repository import TemplateRepository
from app.schemas.proposal import ProposalCreate, ProposalItemCreate, ProposalResponse, ProposalUpdate
from app.services.pricing_engine import LineItemInput, PricingEngine

TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates_html"
jinja_env = Environment(
    loader=FileSystemLoader(str(TEMPLATES_DIR)),
    autoescape=select_autoescape(["html"]),
)


class ProposalService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = ProposalRepository(db)
        self.client_repo = ClientRepository(db)
        self.template_repo = TemplateRepository(db)

    def _get_owned_proposal(self, proposal_id: int, current_user: User) -> Proposal:
        proposal = self.repo.get_by_id(proposal_id)
        if not proposal:
            raise NotFoundError(f"Proposal with ID {proposal_id} was not found.")
        if proposal.user_id != current_user.id:
            raise PermissionDeniedError("You do not have permission to access this proposal.")
        return proposal

    def _validate_client_and_template(self, user_id: int, client_id: int, template_id: int):
        client = self.client_repo.get_by_id(client_id)
        if not client or client.user_id != user_id:
            raise ValidationError("Selected client does not exist in your workspace.")

        template = self.template_repo.get_by_id(template_id)
        if not template or not template.is_active:
            raise ValidationError("Selected proposal template is unavailable.")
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
        _, template = self._validate_client_and_template(
            current_user.id,
            payload.client_id,
            payload.template_id,
        )

        pricing = PricingEngine.compute(
            pricing_type=payload.pricing_type.value,
            items=[LineItemInput(i.description, i.quantity, i.unit_price) for i in payload.items],
            tax_rate=payload.tax_rate,
            discount=payload.discount,
        )

        proposal = Proposal(
            user_id=current_user.id,
            client_id=payload.client_id,
            template_id=payload.template_id,
            title=payload.title.strip(),
            scope=payload.scope.strip(),
            deliverables=payload.deliverables.strip(),
            timeline=payload.timeline.strip(),
            terms=payload.terms.strip(),
            accent_color=(payload.accent_color or template.default_accent_color).upper(),
            visual_type=payload.visual_type.value,
            diagram_code=payload.diagram_code,
            pricing_type=pricing.pricing_type,
            subtotal=pricing.subtotal,
            tax_rate=pricing.tax_rate,
            discount=pricing.discount,
            total=pricing.total,
            items=self._build_item_models(payload.items),
        )
        saved = self.repo.save(proposal)
        return ProposalResponse.model_validate(saved)

    def list_proposals(
        self,
        current_user: User,
        status: str | None = None,
        search: str | None = None,
    ) -> list[ProposalResponse]:
        proposals = self.repo.list_by_user(current_user.id, status=status, search=search)
        return [ProposalResponse.model_validate(p) for p in proposals]

    def get_proposal(self, current_user: User, proposal_id: int) -> ProposalResponse:
        proposal = self._get_owned_proposal(proposal_id, current_user)
        return ProposalResponse.model_validate(proposal)

    def update_proposal(
        self,
        current_user: User,
        proposal_id: int,
        payload: ProposalUpdate,
    ) -> ProposalResponse:
        proposal = self._get_owned_proposal(proposal_id, current_user)
        updates = payload.model_dump(exclude_unset=True)

        target_client_id = updates.get("client_id", proposal.client_id)
        target_template_id = updates.get("template_id", proposal.template_id)
        self._validate_client_and_template(current_user.id, target_client_id, target_template_id)

        for field in ("client_id", "template_id", "title", "scope", "deliverables", "timeline", "terms", "diagram_code"):
            if field in updates and updates[field] is not None:
                val = updates[field]
                setattr(proposal, field, val.strip() if isinstance(val, str) else val)

        if "accent_color" in updates and updates["accent_color"]:
            proposal.accent_color = updates["accent_color"].upper()
        if "visual_type" in updates and updates["visual_type"] is not None:
            proposal.visual_type = updates["visual_type"].value

        # Recalculate pricing on backend whenever items, pricing_type, tax_rate, or discount change
        if payload.items is not None:
            self.repo.replace_items(proposal, self._build_item_models(payload.items))

        new_pricing_type = (
            updates["pricing_type"].value
            if "pricing_type" in updates and updates["pricing_type"] is not None
            else proposal.pricing_type
        )
        new_tax_rate = updates.get("tax_rate", proposal.tax_rate)
        new_discount = updates.get("discount", proposal.discount)

        pricing = PricingEngine.compute(
            pricing_type=new_pricing_type,
            items=[LineItemInput(i.description, Decimal(i.quantity), Decimal(i.unit_price)) for i in proposal.items],
            tax_rate=Decimal(new_tax_rate),
            discount=Decimal(new_discount),
        )

        proposal.pricing_type = pricing.pricing_type
        proposal.subtotal = pricing.subtotal
        proposal.tax_rate = pricing.tax_rate
        proposal.discount = pricing.discount
        proposal.total = pricing.total

        saved = self.repo.save(proposal)
        return ProposalResponse.model_validate(saved)

    def delete_proposal(self, current_user: User, proposal_id: int) -> None:
        proposal = self._get_owned_proposal(proposal_id, current_user)
        self.repo.delete(proposal)

    def render_proposal_html(self, current_user: User, proposal_id: int) -> str:
        proposal = self._get_owned_proposal(proposal_id, current_user)
        template = jinja_env.get_template(proposal.template.layout_file)
        taxable = Decimal(proposal.subtotal) - Decimal(proposal.discount)
        tax_amount = (taxable * (Decimal(proposal.tax_rate) / Decimal("100"))).quantize(Decimal("0.01"))
        return template.render(
            proposal=proposal,
            client=proposal.client,
            owner=current_user,
            tax_amount=tax_amount,
            generated_date=datetime.now(timezone.utc).strftime("%B %d, %Y"),
        )