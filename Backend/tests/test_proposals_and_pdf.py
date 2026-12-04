from fastapi.testclient import TestClient


def _seed_client_and_template(
    client: TestClient, headers: dict[str, str]
) -> tuple[int, int]:
    client_res = client.post(
        "/api/v1/clients",
        headers=headers,
        json={"name": "Horizon Fintech", "email": "cto@horizonfintech.com"},
    )
    assert client_res.status_code == 201
    client_id = client_res.json()["id"]

    templates_res = client.get("/api/v1/templates", headers=headers)
    assert templates_res.status_code == 200
    template_id = templates_res.json()[0]["id"]
    return client_id, template_id


def test_proposal_pricing_live_text_only_and_pdf_export(
    client: TestClient,
    freelancer_a_headers: dict[str, str],
) -> None:
    client_id, template_id = _seed_client_and_template(client, freelancer_a_headers)

    # Create proposal: (2 * 500) - 100 discount = 900 taxable + 10% tax (90) = 990.00
    create_res = client.post(
        "/api/v1/proposals",
        headers=freelancer_a_headers,
        json={
            "client_id": client_id,
            "template_id": template_id,
            "title": "Payment Gateway Integration",
            "scope": "Integrate Stripe and local payment webhooks with automated ledger reconciliation.",
            "deliverables": "- Webhook API endpoints\n- Reconciliation dashboard\n- Unit test suite",
            "timeline": "3 weeks from kickoff",
            "terms": "50% upfront, 50% on production deployment.",
            "visual_type": "none",
            "pricing_type": "fixed",
            "tax_rate": 10,
            "discount": 100,
            "items": [
                {"description": "Backend API & Webhooks", "quantity": 2, "unit_price": 500}
            ],
        },
    )
    assert create_res.status_code == 201
    prop = create_res.json()
    proposal_id = prop["id"]
    assert prop["subtotal"] == "1000.00"
    assert prop["total"] == "990.00"
    assert prop["status"] == "Draft"

    # Live text-only endpoint accepts wording edits
    live_ok = client.patch(
        f"/api/v1/proposals/{proposal_id}/live-text",
        headers=freelancer_a_headers,
        json={"title": "Enterprise Payment Gateway Integration"},
    )
    assert live_ok.status_code == 200
    assert live_ok.json()["title"] == "Enterprise Payment Gateway Integration"

    # Live text-only endpoint rejects structural/pricing overrides (extra="forbid")
    live_forbidden = client.patch(
        f"/api/v1/proposals/{proposal_id}/live-text",
        headers=freelancer_a_headers,
        json={"total": "1.00"},
    )
    assert live_forbidden.status_code == 422

    # Invalid lifecycle jump (Draft -> Won) is blocked
    bad_status = client.post(
        f"/api/v1/proposals/{proposal_id}/status",
        headers=freelancer_a_headers,
        json={"status": "Won"},
    )
    assert bad_status.status_code in (400, 422)

    # Export A4 PDF via WeasyPrint -> returns real %PDF bytes & marks status Exported
    pdf_res = client.get(
        f"/api/v1/proposals/{proposal_id}/export-pdf",
        headers=freelancer_a_headers,
    )
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF-")

    updated = client.get(
        f"/api/v1/proposals/{proposal_id}", headers=freelancer_a_headers
    ).json()
    assert updated["status"] == "Exported"

    # Transition Exported -> Sent -> Won
    sent_res = client.post(
        f"/api/v1/proposals/{proposal_id}/status",
        headers=freelancer_a_headers,
        json={"status": "Sent"},
    )
    assert sent_res.status_code == 200
    assert sent_res.json()["status"] == "Sent"

    email_res = client.get(
        f"/api/v1/proposals/{proposal_id}/email-draft",
        headers=freelancer_a_headers,
    )
    assert email_res.status_code == 200
    assert "mailto:cto@horizonfintech.com" in email_res.json()["mailto_url"]

    won_res = client.post(
        f"/api/v1/proposals/{proposal_id}/status",
        headers=freelancer_a_headers,
        json={"status": "Won"},
    )
    assert won_res.status_code == 200
    assert won_res.json()["status"] == "Won"