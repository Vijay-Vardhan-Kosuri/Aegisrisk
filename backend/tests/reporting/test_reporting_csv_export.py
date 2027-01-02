def test_export_report_as_csv(client, auth_headers):
    h = auth_headers["riskmanager"]
    gen = client.post("/api/v1/reports/generate", headers=h, json={"report_type": "loan_approval"}).json()
    rid = gen["report"]["id"]

    exp = client.get(f"/api/v1/reports/{rid}/export?format=csv", headers=h)
    assert exp.status_code == 200
    assert "text/csv" in exp.headers["content-type"]
    assert b"Report Code" in exp.content
# PR 098: Add PDF and CSV report exports
