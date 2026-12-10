from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.client import Client

_UPDATABLE_FIELDS = {"name", "email", "company", "phone", "notes"}


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class ClientRepository:
    def __init__(self, db: Session):
        self.db = db

    def create(
        self,
        user_id: int,
        name: str,
        email: str,
        company: str | None = None,
        phone: str | None = None,
        notes: str | None = None,
    ) -> Client:
        client = Client(
            user_id=user_id,
            name=name.strip(),
            email=email.strip().lower(),
            company=company.strip() if company else None,
            phone=phone.strip() if phone else None,
            notes=notes,
        )
        self.db.add(client)
        self.db.commit()
        self.db.refresh(client)
        return client

    def get_by_id(self, client_id: int) -> Client | None:
        return self.db.scalar(select(Client).where(Client.id == client_id))

    def get_by_user_and_email(self, user_id: int, email: str) -> Client | None:
        return self.db.scalar(
            select(Client).where(
                Client.user_id == user_id,
                Client.email == email.strip().lower(),
            )
        )

    def list_by_user(self, user_id: int, search: str | None = None) -> list[Client]:
        stmt = select(Client).where(Client.user_id == user_id)
        if search and search.strip():
            term = f"%{_escape_like(search.strip())}%"
            stmt = stmt.where(
                or_(
                    Client.name.ilike(term, escape="\\"),
                    Client.email.ilike(term, escape="\\"),
                    Client.company.ilike(term, escape="\\"),
                )
            )
        stmt = stmt.order_by(Client.created_at.desc())
        return list(self.db.scalars(stmt).all())

    def update(self, client: Client, updates: dict) -> Client:
        for field, value in updates.items():
            if field not in _UPDATABLE_FIELDS:
                continue
            if field == "email" and isinstance(value, str):
                value = value.strip().lower()
            elif field in {"name", "company", "phone"} and isinstance(value, str):
                value = value.strip()
            setattr(client, field, value)
        self.db.commit()
        self.db.refresh(client)
        return client

    def delete(self, client: Client) -> None:
        self.db.delete(client)
        self.db.commit()