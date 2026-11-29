from sqlalchemy.orm import Session

from app.core.exceptions import NotFoundError, PermissionDeniedError, ValidationError
from app.models.client import Client
from app.models.user import User
from app.repositories.client_repository import ClientRepository
from app.schemas.client import ClientCreate, ClientResponse, ClientUpdate


class ClientService:
    def __init__(self, db: Session):
        self.repo = ClientRepository(db)

    def _get_owned_client(self, client_id: int, current_user: User) -> Client:
        client = self.repo.get_by_id(client_id)
        if not client:
            raise NotFoundError(f"Client with ID {client_id} was not found.")
        if client.user_id != current_user.id:
            raise PermissionDeniedError("You do not have permission to access this client record.")
        return client

    def create_client(self, current_user: User, payload: ClientCreate) -> ClientResponse:
        normalized_email = payload.email.lower().strip()
        existing = self.repo.get_by_user_and_email(current_user.id, normalized_email)
        if existing:
            raise ValidationError(
                f"You already have a client registered with email '{normalized_email}'.",
                details={"existing_client_id": existing.id},
            )

        client = self.repo.create(
            user_id=current_user.id,
            name=payload.name.strip(),
            email=normalized_email,
            company=payload.company.strip() if payload.company else None,
            phone=payload.phone.strip() if payload.phone else None,
            notes=payload.notes.strip() if payload.notes else None,
        )
        return ClientResponse.model_validate(client)

    def list_clients(self, current_user: User, search: str | None = None) -> list[ClientResponse]:
        clients = self.repo.list_by_user(current_user.id, search=search)
        return [ClientResponse.model_validate(c) for c in clients]

    def get_client(self, current_user: User, client_id: int) -> ClientResponse:
        client = self._get_owned_client(client_id, current_user)
        return ClientResponse.model_validate(client)

    def update_client(self, current_user: User, client_id: int, payload: ClientUpdate) -> ClientResponse:
        client = self._get_owned_client(client_id, current_user)
        updates = payload.model_dump(exclude_unset=True)

        if "email" in updates and updates["email"] is not None:
            normalized_email = updates["email"].lower().strip()
            duplicate = self.repo.get_by_user_and_email(current_user.id, normalized_email)
            if duplicate and duplicate.id != client.id:
                raise ValidationError(
                    f"Another client in your workspace already uses '{normalized_email}'.",
                    details={"existing_client_id": duplicate.id},
                )
            updates["email"] = normalized_email

        for text_field in ("name", "company", "phone", "notes"):
            if text_field in updates and isinstance(updates[text_field], str):
                cleaned = updates[text_field].strip()
                updates[text_field] = cleaned if cleaned else None

        updated = self.repo.update(client, updates)
        return ClientResponse.model_validate(updated)

    def delete_client(self, current_user: User, client_id: int) -> None:
        client = self._get_owned_client(client_id, current_user)
        self.repo.delete(client)