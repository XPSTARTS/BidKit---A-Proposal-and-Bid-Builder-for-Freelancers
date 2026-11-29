from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.template import Template


class TemplateRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, template_id: int) -> Template | None:
        return self.db.scalar(select(Template).where(Template.id == template_id))

    def get_by_slug(self, slug: str) -> Template | None:
        return self.db.scalar(select(Template).where(Template.slug == slug))

    def list_templates(self, active_only: bool = True) -> list[Template]:
        stmt = select(Template)
        if active_only:
            stmt = stmt.where(Template.is_active.is_(True))
        stmt = stmt.order_by(Template.id.asc())
        return list(self.db.scalars(stmt).all())

    def create_if_missing(self, data: dict) -> Template:
        existing = self.get_by_slug(data["slug"])
        if existing:
            return existing
        tmpl = Template(**data)
        self.db.add(tmpl)
        self.db.commit()
        self.db.refresh(tmpl)
        return tmpl