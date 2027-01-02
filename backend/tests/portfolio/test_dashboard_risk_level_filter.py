def test_dashboard_risk_level_filter(client, auth_headers):
    resp = client.get("/api/v1/dashboard?risk_level=Low%20Risk", headers=auth_headers["executive"])
    assert resp.status_code == 200
    assert resp.json()["kpis"]["total_applications"] >= 0
