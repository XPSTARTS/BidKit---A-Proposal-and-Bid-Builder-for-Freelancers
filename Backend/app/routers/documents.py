from typing import Annotated

from fastapi import APIRouter, Depends, Query, Response, status
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.proposal import (
    EmailDraftResponse,
    ExportPdfRequest,
    ProposalCreate,
    ProposalLiveTextUpdate,
    ProposalResponse,
    ProposalStatusUpdate,
    ProposalUpdate,
)
from app.services.proposal_service import ProposalService

router = APIRouter(prefix="/documents", tags=["Documents"])

CurrentUser = Annotated[User, Depends(get_current_user)]
DbSession = Annotated[Session, Depends(get_db)]


@router.post("", response_model=ProposalResponse, status_code=status.HTTP_201_CREATED)
def create_document(
    body: ProposalCreate,
    current_user: CurrentUser,
    db: DbSession,
) -> ProposalResponse:
    return ProposalService(db).create_proposal(current_user, body)


@router.get("", response_model=list[ProposalResponse])
def list_documents(
    current_user: CurrentUser,
    db: DbSession,
    doc_type: Annotated[str | None, Query()] = None,
    status_filter: Annotated[str | None, Query(alias="status")] = None,
    search: str | None = None,
) -> list[ProposalResponse]:
    return ProposalService(db).list_proposals(
        current_user, status=status_filter, search=search, doc_type=doc_type
    )


@router.get("/{document_id}", response_model=ProposalResponse)
def get_document(
    document_id: int,
    current_user: CurrentUser,
    db: DbSession,
) -> ProposalResponse:
    return ProposalService(db).get_proposal(current_user, document_id)


@router.patch("/{document_id}", response_model=ProposalResponse)
def update_document(
    document_id: int,
    body: ProposalUpdate,
    current_user: CurrentUser,
    db: DbSession,
) -> ProposalResponse:
    return ProposalService(db).update_proposal(current_user, document_id, body)


@router.patch("/{document_id}/live-text", response_model=ProposalResponse)
def update_document_live_text(
    document_id: int,
    body: ProposalLiveTextUpdate,
    current_user: CurrentUser,
    db: DbSession,
) -> ProposalResponse:
    return ProposalService(db).apply_live_text_edit(current_user, document_id, body)


@router.post("/{document_id}/status", response_model=ProposalResponse)
def change_document_status(
    document_id: int,
    body: ProposalStatusUpdate,
    current_user: CurrentUser,
    db: DbSession,
) -> ProposalResponse:
    return ProposalService(db).transition_status(current_user, document_id, body.status)


@router.get("/{document_id}/preview-html", response_class=HTMLResponse)
def preview_document_html(
    document_id: int,
    current_user: CurrentUser,
    db: DbSession,
) -> HTMLResponse:
    html = ProposalService(db).render_proposal_html(current_user, document_id)
    return HTMLResponse(content=html)


@router.get("/{document_id}/export-pdf")
def export_document_pdf(
    document_id: int,
    current_user: CurrentUser,
    db: DbSession,
) -> Response:
    exported = ProposalService(db).export_pdf(current_user, document_id)
    return Response(
        content=exported.content,
        media_type=exported.media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{exported.filename}"',
        },
    )

@router.post("/{document_id}/export-pdf")
def export_document_pdf_with_svg(
    document_id: int,
    current_user: CurrentUser,
    db: DbSession,
    body: ExportPdfRequest | None = None,
    ) -> Response:
    svg = body.rendered_svg if body else None
    exported = ProposalService(db).export_pdf(current_user, document_id, rendered_svg=svg)
    return Response(
        content=exported.content,
        media_type=exported.media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{exported.filename}"',
        },
    )


@router.get("/{document_id}/email-draft", response_model=EmailDraftResponse)
def get_document_email_draft(
    document_id: int,
    current_user: CurrentUser,
    db: DbSession,
) -> EmailDraftResponse:
    return ProposalService(db).build_email_draft(current_user, document_id)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    document_id: int,
    current_user: CurrentUser,
    db: DbSession,
) -> Response:
    ProposalService(db).delete_proposal(current_user, document_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)