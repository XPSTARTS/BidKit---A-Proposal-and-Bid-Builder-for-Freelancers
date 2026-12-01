from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.proposal import (
    EmailDraftResponse,
    ProposalCreate,
    ProposalLiveTextUpdate,
    ProposalResponse,
    ProposalStatusUpdate,
    ProposalUpdate,
)
from app.services.proposal_service import ProposalService

router = APIRouter(prefix="/proposals", tags=["Proposals"])

CurrentUser = Annotated[User, Depends(get_current_user)]
DbSession = Annotated[Session, Depends(get_db)]


@router.post("", response_model=ProposalResponse, status_code=status.HTTP_201_CREATED)
def create_proposal(
    body: ProposalCreate,
    current_user: CurrentUser,
    db: DbSession,
) -> ProposalResponse:
    return ProposalService(db).create_proposal(current_user, body)


@router.get("", response_model=list[ProposalResponse])
def list_proposals(
    current_user: CurrentUser,
    db: DbSession,
    status_filter: Annotated[str | None, Query(alias="status")] = None,
    search: str | None = None,
) -> list[ProposalResponse]:
    return ProposalService(db).list_proposals(current_user, status=status_filter, search=search)


@router.get("/{proposal_id}", response_model=ProposalResponse)
def get_proposal(
    proposal_id: int,
    current_user: CurrentUser,
    db: DbSession,
) -> ProposalResponse:
    return ProposalService(db).get_proposal(current_user, proposal_id)


@router.patch("/{proposal_id}", response_model=ProposalResponse)
def update_proposal(
    proposal_id: int,
    body: ProposalUpdate,
    current_user: CurrentUser,
    db: DbSession,
) -> ProposalResponse:
    return ProposalService(db).update_proposal(current_user, proposal_id, body)


@router.delete("/{proposal_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_proposal(
    proposal_id: int,
    current_user: CurrentUser,
    db: DbSession,
) -> Response:
    ProposalService(db).delete_proposal(current_user, proposal_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{proposal_id}/preview-html", response_class=HTMLResponse)
def preview_proposal_html(
    proposal_id: int,
    current_user: CurrentUser,
    db: DbSession,
) -> HTMLResponse:
    html = ProposalService(db).render_proposal_html(current_user, proposal_id)
    return HTMLResponse(content=html)


@router.patch("/{proposal_id}/live-text", response_model=ProposalResponse)
def update_proposal_live_text(
    proposal_id: int,
    body: ProposalLiveTextUpdate,
    current_user: CurrentUser,
    db: DbSession,
) -> ProposalResponse:
    return ProposalService(db).apply_live_text_edit(current_user, proposal_id, body)


@router.post("/{proposal_id}/status", response_model=ProposalResponse)
def change_proposal_status(
    proposal_id: int,
    body: ProposalStatusUpdate,
    current_user: CurrentUser,
    db: DbSession,
) -> ProposalResponse:
    return ProposalService(db).transition_status(current_user, proposal_id, body.status)


@router.get("/{proposal_id}/export-pdf")
def export_proposal_pdf(
    proposal_id: int,
    current_user: CurrentUser,
    db: DbSession,
) -> Response:
    exported = ProposalService(db).export_pdf(current_user, proposal_id)
    return Response(
        content=exported.content,
        media_type=exported.media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{exported.filename}"',
        },
    )


@router.get("/{proposal_id}/email-draft", response_model=EmailDraftResponse)
def get_proposal_email_draft(
    proposal_id: int,
    current_user: CurrentUser,
    db: DbSession,
) -> EmailDraftResponse:
    return ProposalService(db).build_email_draft(current_user, proposal_id)