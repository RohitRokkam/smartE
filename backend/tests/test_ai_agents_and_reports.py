from tests.conftest import login_headers


def test_ml_insights_and_alerts(client):
    headers = login_headers(client, "admin@apextech.example.com")

    insights = client.get("/api/v1/analytics/insights", headers=headers)
    assert insights.status_code == 200
    payload = insights.json()
    assert payload["forecast"]["predicted_monthly_kwh"] > 0
    assert "uncertainty_low_kwh" in payload["forecast"]
    assert payload["anomalies"]["anomaly_count"] >= 1
    assert len(payload["recommendations"]) >= 1

    alerts = client.get("/api/v1/alerts", headers=headers)
    assert alerts.status_code == 200
    assert len(alerts.json()) >= 1


def test_multi_agent_orchestration_and_conversations(client):
    headers = login_headers(client, "admin@apextech.example.com")

    chat = client.post(
        "/api/v1/agents/chat",
        json={"message": "Why is my electricity bill increasing and which department consumes the most?"},
        headers=headers,
    )
    assert chat.status_code == 200, chat.text
    res = chat.json()
    assert "Main Orchestrator Agent" in res["agents_invoked"]
    assert "Billing Consultant Agent" in res["agents_invoked"]
    assert "Company Intelligence Agent" in res["agents_invoked"]
    assert len(res["reply"]) > 50

    conv_id = res["conversation_id"]
    msgs = client.get(f"/api/v1/agents/conversations/{conv_id}/messages", headers=headers)
    assert msgs.status_code == 200
    assert len(msgs.json()) == 2


def test_report_generation_and_pdf_csv_exports(client):
    headers = login_headers(client, "home@example.com")

    gen = client.post(
        "/api/v1/reports/generate",
        json={"report_type": "monthly"},
        headers=headers,
    )
    assert gen.status_code == 201
    report_id = gen.json()["id"]

    csv_res = client.get(f"/api/v1/reports/{report_id}/export/csv", headers=headers)
    assert csv_res.status_code == 200
    assert "text/csv" in csv_res.headers["content-type"]
    assert b"Smart Energy Management System" in csv_res.content

    pdf_res = client.get(f"/api/v1/reports/{report_id}/export/pdf", headers=headers)
    assert pdf_res.status_code == 200
    assert "application/pdf" in pdf_res.headers["content-type"]
    assert pdf_res.content.startswith(b"%PDF")
