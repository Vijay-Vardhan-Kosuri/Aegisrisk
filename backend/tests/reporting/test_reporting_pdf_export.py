def test_export_report_as_pdf(client, auth_headers):
    h = auth_headers["riskmanager"]
    gen = client.post("/api/v1/reports/generate", headers=h, json={"report_type": "customer_credit_risk"}).json()
    rid = gen["report"]["id"]

    exp = client.get(f"/api/v1/reports/{rid}/export?format=pdf", headers=h)
    assert exp.status_code == 200
    assert "application/pdf" in exp.headers["content-type"]
    assert exp.content[:4] == b"%PDF"
