from fastapi import APIRouter, Depends, File, Form, UploadFile
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.proposal import DocumentType
from app.models.user import User
from app.schemas.ai import (
    AIGenerateProposalRequest,
    AIGenerateProposalResponse,
    AIParseReferenceResponse,
    AIRegenerateVisualRequest,
    AIRegenerateVisualResponse,
)
from app.schemas.auth import QuotaStatus
from app.services.ai_service import AIService

router = APIRouter(prefix="/ai", tags=["AI Architect"])


@router.get("/quota", response_model=QuotaStatus)
def get_my_ai_quota(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> QuotaStatus:
    return AIService(db).get_quota_status(current_user)


@router.post("/parse-reference", response_model=AIParseReferenceResponse)
async def parse_reference_file(
    file: UploadFile = File(...),
    doc_type: DocumentType = Form(DocumentType.PROPOSAL),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AIParseReferenceResponse:
    file_bytes = await file.read()
    return AIService(db).parse_reference_document(
        file_bytes=file_bytes,
        filename=file.filename or "reference.txt",
        doc_type=doc_type,
    )


@router.post("/generate-proposal", response_model=AIGenerateProposalResponse)
def generate_ai_proposal(
    body: AIGenerateProposalRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AIGenerateProposalResponse:
    return AIService(db).generate_proposal(current_user, body)


@router.post("/generate-document", response_model=AIGenerateProposalResponse)
def generate_ai_document(
    body: AIGenerateProposalRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AIGenerateProposalResponse:
    return AIService(db).generate_proposal(current_user, body)


@router.post("/regenerate-visual", response_model=AIRegenerateVisualResponse)
def regenerate_proposal_visual(
    body: AIRegenerateVisualRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> AIRegenerateVisualResponse:
    return AIService(db).regenerate_visual(current_user, body)