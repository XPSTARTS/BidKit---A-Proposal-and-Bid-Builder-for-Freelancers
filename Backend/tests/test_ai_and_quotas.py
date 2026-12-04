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

    class FakeModels:
        def generate_content(self, **_kwargs):
            return SimpleNamespace(parsed=None, text=current_response["text"])

    class FakeClient:
        def __init__(self, **_kwargs):
            self.models = FakeModels()

    monkeypatch.setattr(genai, "Client", FakeClient)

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