def test_list_generated_reports_history(client, auth_headers):
    h = auth_headers["executive"]
    client.post("/api/v1/reports/generate", headers=h, json={"report_type": "repayment_analysis"})
    lst = client.get("/api/v1/reports", headers=h)
    assert lst.status_code == 200
    assert len(lst.json()) >= 1
