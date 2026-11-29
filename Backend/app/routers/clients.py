from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.client import ClientCreate, ClientResponse, ClientUpdate
from app.services.client_service import ClientService

router = APIRouter(prefix="/clients", tags=["Clients"])


@router.post("", response_model=ClientResponse, status_code=status.HTTP_201_CREATED)
def create_client(
    body: ClientCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ClientResponse:
    return ClientService(db).create_client(current_user, body)


@router.get("", response_model=list[ClientResponse])
def list_clients(
    search: str | None = Query(default=None, description="Search by client name, email, or company"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ClientResponse]:
    return ClientService(db).list_clients(current_user, search=search)


@router.get("/{client_id}", response_model=ClientResponse)
def get_client(
    client_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ClientResponse:
    return ClientService(db).get_client(current_user, client_id)


@router.patch("/{client_id}", response_model=ClientResponse)
def update_client(
    client_id: int,
    body: ClientUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ClientResponse:
    return ClientService(db).update_client(current_user, client_id, body)


@router.delete("/{client_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_client(
    client_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    ClientService(db).delete_client(current_user, client_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)