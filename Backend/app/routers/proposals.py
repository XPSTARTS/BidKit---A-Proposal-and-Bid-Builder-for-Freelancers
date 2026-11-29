from fastapi import APIRouter, Depends, Query, Response, status
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.proposal import ProposalCreate, ProposalResponse, ProposalUpdate
from app.services.proposal_service import ProposalService

router = APIRouter(prefix="/proposals", tags=["Proposals"])


@router.post("", response_model=ProposalResponse, status_code=status.HTTP_201_CREATED)
def create_proposal(
    body: ProposalCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProposalResponse:
    return ProposalService(db).create_proposal(current_user, body)


@router.get("", response_model=list[ProposalResponse])
def list_proposals(
    status_filter: str | None = Query(default=None, alias="status"),
    search: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ProposalResponse]:
    return ProposalService(db).list_proposals(current_user, status=status_filter, search=search)


@router.get("/{proposal_id}", response_model=ProposalResponse)
def get_proposal(
    proposal_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProposalResponse:
    return ProposalService(db).get_proposal(current_user, proposal_id)


@router.patch("/{proposal_id}", response_model=ProposalResponse)
def update_proposal(
    proposal_id: int,
    body: ProposalUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ProposalResponse:
    return ProposalService(db).update_proposal(current_user, proposal_id, body)


@router.delete("/{proposal_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_proposal(
    proposal_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    ProposalService(db).delete_proposal(current_user, proposal_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{proposal_id}/preview-html", response_class=HTMLResponse)
def preview_proposal_html(
    proposal_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> HTMLResponse:
    html = ProposalService(db).render_proposal_html(current_user, proposal_id)
    return HTMLResponse(content=html)