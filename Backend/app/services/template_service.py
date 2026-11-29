from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError
from app.repositories.template_repository import TemplateRepository
from app.schemas.proposal import TemplateResponse

DEFAULT_TEMPLATES = [
    {
        "slug": "executive-slate",
        "name": "Executive Slate",
        "category": "Software & Consulting",
        "description": "Clean Swiss typographic grid with top accent rule and bordered financial ledger.",
        "layout_file": "executive_slate.html",
        "default_accent_color": "#0F172A",
    },
    {
        "slug": "midnight-neon",
        "name": "Midnight & Neon Grid",
        "category": "Full-Stack, AI & SaaS",
        "description": "High-contrast obsidian header banner paired with a structured technical diagram frame.",
        "layout_file": "midnight_neon.html",
        "default_accent_color": "#06B6D4",
    },
    {
        "slug": "editorial-atelier",
        "name": "Editorial Atelier",
        "category": "UI/UX & Creative Design",
        "description": "Asymmetric left accent stripe with classic serif headings and airy section spacing.",
        "layout_file": "editorial_atelier.html",
        "default_accent_color": "#7C3AED",
    },
    {
        "slug": "agile-blueprint",
        "name": "Agile Delivery Blueprint",
        "category": "MVP Sprints & Retainers",
        "description": "Milestone-oriented header badge layout built for phased engineering roadmaps.",
        "layout_file": "agile_blueprint.html",
        "default_accent_color": "#059669",
    },
    {
        "slug": "consultancy-standard",
        "name": "Consultancy Standard",
        "category": "Marketing & Formal RFPs",
        "description": "Centered double-rule letterhead style tailored for formal agency statements of work.",
        "layout_file": "consultancy_standard.html",
        "default_accent_color": "#2563EB",
    },
]


class TemplateService:
    def __init__(self, db: Session):
        self.repo = TemplateRepository(db)

    def seed_default_templates(self) -> None:
        for item in DEFAULT_TEMPLATES:
            self.repo.create_if_missing(item)

    def list_active_templates(self) -> list[TemplateResponse]:
        return [TemplateResponse.model_validate(t) for t in self.repo.list_templates(active_only=True)]

    def get_template(self, template_id: int) -> TemplateResponse:
        tmpl = self.repo.get_by_id(template_id)
        if not tmpl:
            raise NotFoundError(f"Template with ID {template_id} not found.")
        return TemplateResponse.model_validate(tmpl)