import json
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from google import genai

from app.core.config import settings


def _mock_gemini_payload(score: int, visual_type: str, diagram_code: str | None) -> str:
    return json.dumps(
        {
            "title": "Cloud Inventory Management Platform",
            "scope": "Build a multi-warehouse inventory platform with real-time stock alerts and audit trails.",
            "deliverables": "- React web portal\n- FastAPI REST services\n- PostgreSQL schema",
            "timeline": "4 weeks across two 2-week milestones.",
            "terms": "50% upfront, 50% on final delivery.",
            "suggested_items": [
                {
                    "description": "Full-Stack Architecture & Delivery",
                    "quantity": 1,
                    "unit_price": 3200.00,
                    "milestone_date": "Week 4",
                }
            ],
            "visual_necessity_score": score,
            "visual_type": visual_type,
            "diagram_code": diagram_code,
            "visual_reason": "Evaluated workflow complexity for visual necessity.",
        }
    )


def _install_fake_genai(monkeypatch: pytest.MonkeyPatch, payload_box: dict[str, str]) -> None:
    class FakeModels:
        def generate_content(self, **_kwargs):
            return SimpleNamespace(parsed=None, text=payload_box["text"])

    class FakeClient:
        def __init__(self, **_kwargs):
            self.models = FakeModels()

    monkeypatch.setattr(genai, "Client", FakeClient)


def test_smart_visual_gatekeeper_and_hourly_quota(
    client: TestClient,
    freelancer_a_headers: dict[str, str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "test-api-key")

    current_response = {
        "text": _mock_gemini_payload(
            score=4,
            visual_type="mermaid",
            diagram_code="flowchart LR\n  A-->B",
        )
    }
    _install_fake_genai(monkeypatch, current_response)

    # 1. Low necessity score (4/10) in auto mode -> Gatekeeper strips diagram
    res_1 = client.post(
        "/api/v1/ai/generate-proposal",
        headers=freelancer_a_headers,
        json={
            "project_brief": "Write a simple landing page copy update for our local bakery.",
            "pricing_type": "fixed",
            "visual_mode": "auto",
            "save_as_draft": False,
        },
    )
    assert res_1.status_code == 200
    assert res_1.json()["visual_type"] == "none"
    assert res_1.json()["diagram_code"] is None

    # 2. High necessity score (9/10) in auto mode -> Gatekeeper keeps Mermaid flowchart
    current_response["text"] = _mock_gemini_payload(
        score=9,
        visual_type="mermaid",
        diagram_code="flowchart LR\n  Client[Web App] --> API[FastAPI]\n  API --> DB[(PostgreSQL)]",
    )
    res_2 = client.post(
        "/api/v1/ai/generate-proposal",
        headers=freelancer_a_headers,
        json={
            "project_brief": "Design a multi-service event-driven SaaS backend with webhook retries.",
            "pricing_type": "fixed",
            "visual_mode": "auto",
            "save_as_draft": False,
        },
    )
    assert res_2.status_code == 200
    assert res_2.json()["visual_type"] == "mermaid"
    assert "flowchart LR" in res_2.json()["diagram_code"]

    # 3. Exhaust remaining Free tier hourly quota (4/hour total -> 2 more allowed, 5th returns 429)
    for _ in range(2):
        ok_res = client.post(
            "/api/v1/ai/generate-proposal",
            headers=freelancer_a_headers,
            json={
                "project_brief": "Build an automated invoice reminder microservice in Python.",
                "pricing_type": "fixed",
                "visual_mode": "none",
                "save_as_draft": False,
            },
        )
        assert ok_res.status_code == 200

    rate_limited = client.post(
        "/api/v1/ai/generate-proposal",
        headers=freelancer_a_headers,
        json={
            "project_brief": "Fifth request within the same hour on Free plan.",
            "pricing_type": "fixed",
            "visual_mode": "none",
            "save_as_draft": False,
        },
    )
    assert rate_limited.status_code == 429

    # 4. Simulated Premium upgrade unlocks 20/hour quota immediately
    upgrade_res = client.post("/api/v1/auth/mock-upgrade", headers=freelancer_a_headers)
    assert upgrade_res.status_code == 200

    after_upgrade = client.post(
        "/api/v1/ai/generate-proposal",
        headers=freelancer_a_headers,
        json={
            "project_brief": "Fifth request after upgrading to Premium plan.",
            "pricing_type": "fixed",
            "visual_mode": "none",
            "save_as_draft": False,
        },
    )
    assert after_upgrade.status_code == 200
    assert after_upgrade.json()["quota"]["plan_tier"] == "premium"


def test_visual_mode_none_overrides_high_necessity_score(
    client: TestClient,
    freelancer_a_headers: dict[str, str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "test-api-key")
    current_response = {
        "text": _mock_gemini_payload(
            score=10,
            visual_type="mermaid",
            diagram_code="flowchart TD\n  Start --> End",
        )
    }
    _install_fake_genai(monkeypatch, current_response)

    res = client.post(
        "/api/v1/ai/generate-proposal",
        headers=freelancer_a_headers,
        json={
            "project_brief": "Build a distributed payment reconciliation engine with retry queues.",
            "pricing_type": "fixed",
            "visual_mode": "none",
            "save_as_draft": False,
        },
    )
    assert res.status_code == 200
    body = res.json()
    assert body["visual_type"] == "none"
    assert body["diagram_code"] is None


def test_generate_proposal_save_as_draft_persists_document(
    client: TestClient,
    freelancer_b_headers: dict[str, str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "GEMINI_API_KEY", "test-api-key")
    current_response = {
        "text": _mock_gemini_payload(
            score=3,
            visual_type="none",
            diagram_code=None,
        )
    }
    _install_fake_genai(monkeypatch, current_response)

    res = client.post(
        "/api/v1/ai/generate-proposal",
        headers=freelancer_b_headers,
        json={
            "project_brief": "Develop a custom inventory management portal with PostgreSQL and FastAPI.",
            "pricing_type": "fixed",
            "visual_mode": "auto",
            "save_as_draft": True,
        },
    )
    assert res.status_code == 200
    data = res.json()
    saved_id = data.get("saved_proposal_id") or (data.get("proposal") or {}).get("id")
    assert saved_id is not None

    list_res = client.get("/api/v1/proposals", headers=freelancer_b_headers)
    assert list_res.status_code == 200
    proposals = list_res.json()
    assert any(p["id"] == saved_id and p["status"] == "Draft" for p in proposals)


def test_generate_proposal_requires_authentication(client: TestClient) -> None:
    res = client.post(
        "/api/v1/ai/generate-proposal",
        json={
            "project_brief": "Unauthorized proposal generation attempt.",
            "pricing_type": "fixed",
            "visual_mode": "auto",
            "save_as_draft": False,
        },
    )
    assert res.status_code == 401