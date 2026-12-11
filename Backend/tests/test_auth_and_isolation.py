from fastapi.testclient import TestClient

from app.core.config import settings


def test_admin_login_and_invalid_password(client: TestClient) -> None:
    bad_res = client.post(
        "/api/v1/auth/admin/login",
        json={"email": settings.ADMIN_EMAIL, "password": "WrongPassword123!"},
    )
    assert bad_res.status_code == 401

    good_res = client.post(
        "/api/v1/auth/admin/login",
        json={"email": settings.ADMIN_EMAIL, "password": settings.ADMIN_PASSWORD},
    )
    assert good_res.status_code == 200
    payload = good_res.json()
    assert payload["user"]["role"] == "admin"
    assert payload["user"]["plan_tier"] == "premium"


def test_google_login_refresh_and_logout(client: TestClient, mock_google_verify) -> None:
    # Refresh before login fails cleanly with 401
    unauth_refresh = client.post("/api/v1/auth/refresh")
    assert unauth_refresh.status_code == 401

    mock_google_verify("google-sub-zain", "zain@example.com", "Zain Ul Abideen")
    login_res = client.post("/api/v1/auth/google", json={"id_token": "mock-google-jwt"})
    assert login_res.status_code == 200
    assert login_res.json()["user"]["role"] == "freelancer"
    assert login_res.json()["user"]["plan_tier"] == "free"

    refresh_res = client.post("/api/v1/auth/refresh")
    assert refresh_res.status_code == 200
    assert "access_token" in refresh_res.json()

    logout_res = client.post("/api/v1/auth/logout")
    assert logout_res.status_code == 200

    # Refresh after logout is rejected because the cookie was cleared
    post_logout_refresh = client.post("/api/v1/auth/refresh")
    assert post_logout_refresh.status_code == 401


def test_multi_tenant_client_and_proposal_isolation(
    client: TestClient,
    freelancer_a_headers: dict[str, str],
    freelancer_b_headers: dict[str, str],
) -> None:
    # Freelancer A creates a client
    create_client = client.post(
        "/api/v1/clients",
        headers=freelancer_a_headers,
        json={
            "name": "Acme Corp",
            "email": "billing@acmecorp.io",
            "company": "Acme Inc.",
        },
    )
    assert create_client.status_code == 201
    alice_client_id = create_client.json()["id"]

    # Freelancer B cannot view, edit, or delete Freelancer A's client
    assert (
        client.get(f"/api/v1/clients/{alice_client_id}", headers=freelancer_b_headers).status_code
        == 403
    )
    assert (
        client.patch(
            f"/api/v1/clients/{alice_client_id}",
            headers=freelancer_b_headers,
            json={"name": "Hijacked Name"},
        ).status_code
        == 403
    )
    assert (
        client.delete(
            f"/api/v1/clients/{alice_client_id}", headers=freelancer_b_headers
        ).status_code
        == 403
    )

    # Fetch an active template ID and create a proposal as Freelancer A
    templates_res = client.get("/api/v1/templates", headers=freelancer_a_headers)
    assert templates_res.status_code == 200
    template_id = templates_res.json()[0]["id"]

    create_proposal = client.post(
        "/api/v1/proposals",
        headers=freelancer_a_headers,
        json={
            "client_id": alice_client_id,
            "template_id": template_id,
            "title": "Acme API Modernization",
            "scope": "Migrate legacy REST endpoints to FastAPI.",
            "deliverables": "- API Service\n- Test Suite",
            "timeline": "3 weeks",
            "terms": "50% upfront, 50% on delivery.",
            "pricing_type": "fixed",
            "tax_rate": 0,
            "discount": 0,
            "items": [
                {
                    "description": "Backend Engineering",
                    "quantity": 1,
                    "unit_price": 2500,
                    "sort_order": 0,
                }
            ],
        },
    )
    assert create_proposal.status_code == 201
    alice_proposal_id = create_proposal.json()["id"]

    # Freelancer B cannot read, modify, export, or delete Freelancer A's proposal
    assert (
        client.get(
            f"/api/v1/proposals/{alice_proposal_id}", headers=freelancer_b_headers
        ).status_code
        == 403
    )
    assert (
        client.patch(
            f"/api/v1/proposals/{alice_proposal_id}",
            headers=freelancer_b_headers,
            json={"title": "Unauthorized Edit"},
        ).status_code
        == 403
    )
    assert (
        client.get(
            f"/api/v1/proposals/{alice_proposal_id}/export-pdf",
            headers=freelancer_b_headers,
        ).status_code
        == 403
    )
    assert (
        client.delete(
            f"/api/v1/proposals/{alice_proposal_id}", headers=freelancer_b_headers
        ).status_code
        == 403
    )

    # Freelancer B cannot attach Freelancer A's client to a new proposal
    cross_tenant_create = client.post(
        "/api/v1/proposals",
        headers=freelancer_b_headers,
        json={
            "client_id": alice_client_id,
            "template_id": template_id,
            "title": "Cross-Tenant Client Attachment",
            "scope": "Attempt to bind another user's client.",
            "deliverables": "- Deliverable",
            "timeline": "1 week",
            "terms": "Net 15",
            "pricing_type": "fixed",
            "tax_rate": 0,
            "discount": 0,
            "items": [
                {
                    "description": "Service",
                    "quantity": 1,
                    "unit_price": 500,
                    "sort_order": 0,
                }
            ],
        },
    )
    assert cross_tenant_create.status_code in (403, 404)


def test_admin_inspection_and_tier_control(
    client: TestClient,
    freelancer_a_headers: dict[str, str],
    admin_headers: dict[str, str],
) -> None:
    # Freelancer cannot access Owner/Admin routes
    forbidden = client.get("/api/v1/admin/overview", headers=freelancer_a_headers)
    assert forbidden.status_code == 403

    # Freelancer creates a client record
    client.post(
        "/api/v1/clients",
        headers=freelancer_a_headers,
        json={"name": "Northstar Retail", "email": "ops@northstar.com"},
    )

    # Admin inspects overview, users, and client details
    overview = client.get("/api/v1/admin/overview", headers=admin_headers)
    assert overview.status_code == 200
    assert overview.json()["freelancer_count"] == 1
    assert overview.json()["total_clients"] == 1

    users = client.get("/api/v1/admin/users", headers=admin_headers).json()
    alice = next(u for u in users if u["email"] == "alice@freelance.dev")
    assert alice["plan_tier"] == "free"

    # Admin upgrades Alice to premium
    upgrade = client.patch(
        f"/api/v1/admin/users/{alice['id']}/plan",
        headers=admin_headers,
        json={"plan_tier": "premium"},
    )
    assert upgrade.status_code == 200
    assert upgrade.json()["plan_tier"] == "premium"

    admin_clients = client.get("/api/v1/admin/clients", headers=admin_headers).json()
    assert len(admin_clients) == 1
    assert admin_clients[0]["freelancer_email"] == "alice@freelance.dev"