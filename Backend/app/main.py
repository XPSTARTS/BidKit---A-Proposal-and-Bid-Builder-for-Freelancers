from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.core.config import settings
from app.core.database import Base, SessionLocal, engine
from app.core.exceptions import register_exception_handlers
from app.models import client, generation_log, proposal, template, user  # noqa: F401
from app.routers import admin, ai, auth, clients, dashboard, documents, proposals, templates
from app.services.auth_service import AuthService
from app.services.template_service import TemplateService


def _apply_v2_schema_migrations() -> None:
    """Safely adds v2 columns on existing PostgreSQL databases without data loss."""
    if engine.dialect.name != "postgresql":
        return
    statements = [
        "ALTER TABLE users ADD COLUMN IF NOT EXISTS github_id VARCHAR(128) UNIQUE;",
        "ALTER TABLE proposals ADD COLUMN IF NOT EXISTS doc_type VARCHAR(30) NOT NULL DEFAULT 'proposal';",
        "ALTER TABLE proposals ADD COLUMN IF NOT EXISTS metadata_json JSONB NOT NULL DEFAULT '{}'::jsonb;",
        "ALTER TABLE proposals ALTER COLUMN client_id DROP NOT NULL;",
    ]
    with engine.begin() as conn:
        for stmt in statements:
            conn.execute(text(stmt))


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    _apply_v2_schema_migrations()
    db = SessionLocal()
    try:
        AuthService(db).seed_owner_admin()
        TemplateService(db).seed_default_templates()
    finally:
        db.close()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL, "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)
app.include_router(auth.router, prefix="/api/v1")
app.include_router(clients.router, prefix="/api/v1")
app.include_router(templates.router, prefix="/api/v1")
app.include_router(proposals.router, prefix="/api/v1")
app.include_router(documents.router, prefix="/api/v1")
app.include_router(ai.router, prefix="/api/v1")
app.include_router(dashboard.router, prefix="/api/v1")
app.include_router(admin.router, prefix="/api/v1")


@app.get("/health", tags=["Health"])
def health_check() -> dict[str, str]:
    return {"status": "ok", "version": "2.0.0", "database": "postgresql"}