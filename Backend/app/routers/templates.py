from typing import Annotated

from fastapi import APIRouter, Depends, Path, Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.proposal import TemplateResponse
from app.services.template_service import TemplateService

router = APIRouter(prefix="/templates", tags=["Templates"])

TemplateId = Annotated[int, Path(ge=1, description="Positive integer ID of the template")]


@router.get("", response_model=list[TemplateResponse])
def list_templates(
    response: Response,
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[TemplateResponse]:
    response.headers["Cache-Control"] = "private, max-age=300"
    return TemplateService(db).list_active_templates()


@router.get("/{template_id}", response_model=TemplateResponse)
def get_template(
    template_id: TemplateId,
    response: Response,
    _: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> TemplateResponse:
    response.headers["Cache-Control"] = "private, max-age=300"
    return TemplateService(db).get_template(template_id)