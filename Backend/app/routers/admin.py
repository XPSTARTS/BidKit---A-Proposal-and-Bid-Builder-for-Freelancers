from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import require_admin
from app.models.user import User
from app.schemas.admin import (
    AdminClientDetail,
    AdminOverviewResponse,
    AdminTemplateCreate,
    AdminTemplateUpdate,
    AdminUserPlanUpdate,
    AdminUserSummary,
)
from app.schemas.proposal import TemplateResponse
from app.services.admin_service import AdminService

router = APIRouter(prefix="/admin", tags=["Owner / Admin Panel"])

AdminUser = Annotated[User, Depends(require_admin)]
DbSession = Annotated[Session, Depends(get_db)]


@router.get("/overview", response_model=AdminOverviewResponse)
def get_admin_overview(
    _: AdminUser,
    db: DbSession,
) -> AdminOverviewResponse:
    return AdminService(db).get_platform_overview()


@router.get("/users", response_model=list[AdminUserSummary])
def list_platform_users(
    _: AdminUser,
    db: DbSession,
    search: str | None = None,
) -> list[AdminUserSummary]:
    return AdminService(db).list_all_users(search=search)


@router.patch("/users/{user_id}/plan", response_model=AdminUserSummary)
def update_user_tier_or_status(
    user_id: int,
    body: AdminUserPlanUpdate,
    admin_user: AdminUser,
    db: DbSession,
) -> AdminUserSummary:
    return AdminService(db).update_user_plan_or_status(admin_user, user_id, body)


@router.get("/clients", response_model=list[AdminClientDetail])
def inspect_all_clients(
    _: AdminUser,
    db: DbSession,
    freelancer_id: int | None = None,
    search: str | None = None,
) -> list[AdminClientDetail]:
    return AdminService(db).list_all_clients(freelancer_id=freelancer_id, search=search)


@router.get("/templates", response_model=list[TemplateResponse])
def admin_list_templates(
    _: AdminUser,
    db: DbSession,
) -> list[TemplateResponse]:
    return AdminService(db).list_all_templates()


@router.post("/templates", response_model=TemplateResponse, status_code=status.HTTP_201_CREATED)
def admin_create_template(
    body: AdminTemplateCreate,
    _: AdminUser,
    db: DbSession,
) -> TemplateResponse:
    return AdminService(db).create_template(body)


@router.patch("/templates/{template_id}", response_model=TemplateResponse)
def admin_update_template(
    template_id: int,
    body: AdminTemplateUpdate,
    _: AdminUser,
    db: DbSession,
) -> TemplateResponse:
    return AdminService(db).update_template(template_id, body)