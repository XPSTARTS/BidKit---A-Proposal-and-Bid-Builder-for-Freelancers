from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Response, status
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
DocumentId = Annotated[int, Path(ge=1, description="Positive integer ID of the document")]


def _safe_attachment_filename(filename: str) -> str:
    cleaned = filename.replace("\r", "").replace("\n", "").replace('"', "'").strip()
    return cleaned or "document.pdf"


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
    doc_type: Annotated[str | None, Query(max_length=50)] = None,
    status_filter: Annotated[str | None, Query(alias="status", max_length=50)] = None,
    search: Annotated[str | None, Query(max_length=100)] = None,
) -> list[ProposalResponse]:
    clean_doc_type = doc_type.strip() if doc_type and doc_type.strip() else None
    clean_status = status_filter.strip() if status_filter and status_filter.strip() else None
    clean_search = search.strip() if search and search.strip() else None
    return ProposalService(db).list_proposals(
        current_user,
        status=clean_status,
        search=clean_search,
        doc_type=clean_doc_type,
    )


@router.get("/{document_id}", response_model=ProposalResponse)
def get_document(
    document_id: DocumentId,
    current_user: CurrentUser,
    db: DbSession,
) -> ProposalResponse:
    return ProposalService(db).get_proposal(current_user, document_id)


@router.patch("/{document_id}", response_model=ProposalResponse)
def update_document(
    document_id: DocumentId,
    body: ProposalUpdate,
    current_user: CurrentUser,
    db: DbSession,
) -> ProposalResponse:
    if not body.model_dump(exclude_unset=True):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one field must be provided to update a document.",
        )
    return ProposalService(db).update_proposal(current_user, document_id, body)


@router.patch("/{document_id}/live-text", response_model=ProposalResponse)
def update_document_live_text(
    document_id: DocumentId,
    body: ProposalLiveTextUpdate,
    current_user: CurrentUser,
    db: DbSession,
) -> ProposalResponse:
    return ProposalService(db).apply_live_text_edit(current_user, document_id, body)


@router.post("/{document_id}/status", response_model=ProposalResponse)
def change_document_status(
    document_id: DocumentId,
    body: ProposalStatusUpdate,
    current_user: CurrentUser,
    db: DbSession,
) -> ProposalResponse:
    return ProposalService(db).transition_status(current_user, document_id, body.status)


@router.get("/{document_id}/preview-html", response_class=HTMLResponse)
def preview_document_html(
    document_id: DocumentId,
    current_user: CurrentUser,
    db: DbSession,
) -> HTMLResponse:
    html = ProposalService(db).render_proposal_html(current_user, document_id)
    return HTMLResponse(content=html)


@router.get("/{document_id}/export-pdf")
def export_document_pdf(
    document_id: DocumentId,
    current_user: CurrentUser,
    db: DbSession,
) -> Response:
    exported = ProposalService(db).export_pdf(current_user, document_id)
    safe_name = _safe_attachment_filename(exported.filename)
    return Response(
        content=exported.content,
        media_type=exported.media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{safe_name}"',
        },
    )


@router.post("/{document_id}/export-pdf")
def export_document_pdf_with_svg(
    document_id: DocumentId,
    current_user: CurrentUser,
    db: DbSession,
    body: ExportPdfRequest | None = None,
) -> Response:
    svg = body.rendered_svg if body else None
    exported = ProposalService(db).export_pdf(current_user, document_id, rendered_svg=svg)
    safe_name = _safe_attachment_filename(exported.filename)
    return Response(
        content=exported.content,
        media_type=exported.media_type,
        headers={
            "Content-Disposition": f'attachment; filename="{safe_name}"',
        },
    )


@router.get("/{document_id}/email-draft", response_model=EmailDraftResponse)
def get_document_email_draft(
    document_id: DocumentId,
    current_user: CurrentUser,
    db: DbSession,
) -> EmailDraftResponse:
    return ProposalService(db).build_email_draft(current_user, document_id)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    document_id: DocumentId,
    current_user: CurrentUser,
    db: DbSession,
) -> Response:
    ProposalService(db).delete_proposal(current_user, document_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)