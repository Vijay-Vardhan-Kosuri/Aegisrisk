def test_report_generation_export_and_audit_trail_e2e(client, auth_headers):
    rm = auth_headers["riskmanager"]
    gen = client.post("/api/v1/reports/generate", headers=rm, json={"report_type": "loan_portfolio_performance"}).json()
    rid = gen["report"]["id"]
    pdf = client.get(f"/api/v1/reports/{rid}/export?format=pdf", headers=rm)
    assert pdf.status_code == 200

    logs = client.get("/api/v1/audit-logs?action=RISK_REPORT_EXPORTED", headers=auth_headers["auditor"]).json()
    assert logs["total"] >= 1
