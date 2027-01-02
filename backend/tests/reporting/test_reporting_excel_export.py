def test_export_report_as_excel(client, auth_headers):
    h = auth_headers["riskmanager"]
    gen = client.post("/api/v1/reports/generate", headers=h, json={"report_type": "branch_wise_risk"}).json()
    rid = gen["report"]["id"]

    exp = client.get(f"/api/v1/reports/{rid}/export?format=xlsx", headers=h)
    assert exp.status_code == 200
    assert "spreadsheetml" in exp.headers["content-type"]
    assert exp.content[:2] == b"PK"  # Valid ZIP/XLSX magic header
# PR 099: Implement Excel report generation
