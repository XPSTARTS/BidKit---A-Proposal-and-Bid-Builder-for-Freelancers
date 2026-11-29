from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.proposal import TemplateResponse
from app.services.template_service import TemplateService

router = APIRouter(prefix="/templates", tags=["Templates"])


@router.get("", response_model=list[TemplateResponse])
def list_templates(
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[TemplateResponse]:
    return TemplateService(db).list_active_templates()


@router.get("/{template_id}", response_model=TemplateResponse)
def get_template(
    template_id: int,
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TemplateResponse:
    return TemplateService(db).get_template(template_id)