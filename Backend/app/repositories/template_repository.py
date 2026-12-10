from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.template import Template

_TEMPLATE_FIELDS = {
    "slug",
    "name",
    "description",
    "category",
    "doc_type",
    "content",
    "html_template",
    "default_terms",
    "is_active",
}


class TemplateRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, template_id: int) -> Template | None:
        return self.db.scalar(select(Template).where(Template.id == template_id))

    def get_by_slug(self, slug: str) -> Template | None:
        normalized_slug = slug.strip().lower()
        return self.db.scalar(select(Template).where(Template.slug == normalized_slug))

    def list_templates(self, active_only: bool = True) -> list[Template]:
        stmt = select(Template)
        if active_only:
            stmt = stmt.where(Template.is_active.is_(True))
        stmt = stmt.order_by(Template.id.asc())
        return list(self.db.scalars(stmt).all())

    def create_if_missing(self, data: dict) -> Template:
        raw_slug = str(data.get("slug", "")).strip().lower()
        if not raw_slug:
            raise ValueError("Template data must include a non-empty 'slug'.")

        existing = self.get_by_slug(raw_slug)
        if existing:
            return existing

        filtered_data = {
            key: value for key, value in data.items() if key in _TEMPLATE_FIELDS
        }
        filtered_data["slug"] = raw_slug

        tmpl = Template(**filtered_data)
        self.db.add(tmpl)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            existing = self.get_by_slug(raw_slug)
            if existing:
                return existing
            raise
        self.db.refresh(tmpl)
        return tmpl