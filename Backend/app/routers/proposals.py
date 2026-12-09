from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Response, status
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
ProposalId = Annotated[int, Path(ge=1, description="Positive integer ID of the proposal")]


def _safe_attachment_filename(filename: str) -> str:
    cleaned = filename.replace("\r", "").replace("\n", "").replace('"', "'").strip()
    return cleaned or "proposal.pdf"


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
    status_filter: Annotated[str | None, Query(alias="status", max_length=50)] = None,
    search: Annotated[str | None, Query(max_length=100)] = None,
) -> list[ProposalResponse]:
    clean_status = status_filter.strip() if status_filter and status_filter.strip() else None
    clean_search = search.strip() if search and search.strip() else None
    return ProposalService(db).list_proposals(current_user, status=clean_status, search=clean_search)


@router.get("/{proposal_id}", response_model=ProposalResponse)
def get_proposal(
    proposal_id: ProposalId,
    current_user: CurrentUser,
    db: DbSession,
) -> ProposalResponse:
    return ProposalService(db).get_proposal(current_user, proposal_id)


@router.patch("/{proposal_id}", response_model=ProposalResponse)
def update_proposal(
    proposal_id: ProposalId,
    body: ProposalUpdate,
    current_user: CurrentUser,
    db: DbSession,
) -> ProposalResponse:
    if not body.model_dump(exclude_unset=True):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one field must be provided to update a proposal.",
        )
    return ProposalService(db).update_proposal(current_user, proposal_id, body)


@router.delete("/{proposal_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_proposal(
    proposal_id: ProposalId,
    current_user: CurrentUser,
    db: DbSession,
) -> Response:
    ProposalService(db).delete_proposal(current_user, proposal_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{proposal_id}/preview-html", response_class=HTMLResponse)
def preview_proposal_html(
    proposal_id: ProposalId,
    current_user: CurrentUser,
    db: DbSession,
) -> HTMLResponse:
    html = ProposalService(db).render_proposal_html(current_user, proposal_id)
    return HTMLResponse(content=html)


@router.patch("/{proposal_id}/live-text", response_model=ProposalResponse)
def update_proposal_live_text(
    proposal_id: ProposalId,
    body: ProposalLiveTextUpdate,
    current_user: CurrentUser,
    db: DbSession,
) -> ProposalResponse:
    return ProposalService(db).apply_live_text_edit(current_user, proposal_id, body)


@router.post("/{proposal_id}/status", response_model=ProposalResponse)
def change_proposal_status(
    proposal_id: ProposalId,
    body: ProposalStatusUpdate,
    current_user: CurrentUser,
    db: DbSession,
) -> ProposalResponse:
    return ProposalService(db).transition_status(current_user, proposal_id, body.status)


@router.get("/{proposal_id}/export-pdf")
def export_proposal_pdf(
    proposal_id: ProposalId,
    current_user: CurrentUser,
    db: DbSession,
) -> Response:
    exported = ProposalService(db).export_pdf(current_user, proposal_id)
    safe_name = _safe_attachment_filename(exported.filename)
    return Response(
        content=exported.content,
        media_type=exported.media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{safe_name}"',
        },
    )


@router.get("/{proposal_id}/email-draft", response_model=EmailDraftResponse)
def get_proposal_email_draft(
    proposal_id: ProposalId,
    current_user: CurrentUser,
    db: DbSession,
) -> EmailDraftResponse:
    return ProposalService(db).build_email_draft(current_user, proposal_id)