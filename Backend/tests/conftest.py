from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from google.oauth2 import id_token
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import settings
from app.core.database import Base, get_db
from app.main import app
from app.services.auth_service import AuthService
from app.services.template_service import TemplateService

SQLALCHEMY_TEST_DATABASE_URL = "sqlite://"

engine = create_engine(
    SQLALCHEMY_TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)


@event.listens_for(engine, "connect")
def _enable_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(autouse=True)
def reset_database() -> Generator[None, None, None]:
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    db = TestingSessionLocal()
    try:
        AuthService(db).seed_owner_admin()
        TemplateService(db).seed_default_templates()
    finally:
        db.close()

    yield


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    def override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def mock_google_verify(monkeypatch: pytest.MonkeyPatch):
    """Mocks Google OAuth ID token verification for deterministic tests."""

    def _set_google_user(sub: str, email: str, name: str) -> None:
        def fake_verify(_token: str, _request, _audience: str) -> dict:
            return {
                "iss": "https://accounts.google.com",
                "aud": settings.GOOGLE_CLIENT_ID,
                "sub": sub,
                "email": email,
                "email_verified": True,
                "name": name,
                "picture": "https://example.com/avatar.png",
            }

        monkeypatch.setattr(id_token, "verify_oauth2_token", fake_verify)

    return _set_google_user


@pytest.fixture()
def freelancer_a_headers(client: TestClient, mock_google_verify) -> dict[str, str]:
    mock_google_verify("google-sub-alice", "alice@freelance.dev", "Alice Freelancer")
    res = client.post("/api/v1/auth/google", json={"id_token": "valid-token-alice"})
    assert res.status_code == 200
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def freelancer_b_headers(client: TestClient, mock_google_verify) -> dict[str, str]:
    mock_google_verify("google-sub-bob", "bob@freelance.dev", "Bob Developer")
    res = client.post("/api/v1/auth/google", json={"id_token": "valid-token-bob"})
    assert res.status_code == 200
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def admin_headers(client: TestClient) -> dict[str, str]:
    res = client.post(
        "/api/v1/auth/admin/login",
        json={
            "email": settings.ADMIN_EMAIL,
            "password": settings.ADMIN_PASSWORD,
        },
    )
    assert res.status_code == 200
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}