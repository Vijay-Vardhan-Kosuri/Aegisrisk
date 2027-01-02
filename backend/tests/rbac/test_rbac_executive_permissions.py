def test_executive_can_view_dashboard_and_reports_only(client, auth_headers):
    h = auth_headers["executive"]
    assert client.get("/api/v1/dashboard", headers=h).status_code == 200
    assert client.get("/api/v1/portfolio", headers=h).status_code == 200
    assert client.get("/api/v1/reports", headers=h).status_code == 200
    assert client.post("/api/v1/customers", headers=h, json={}).status_code == 403
