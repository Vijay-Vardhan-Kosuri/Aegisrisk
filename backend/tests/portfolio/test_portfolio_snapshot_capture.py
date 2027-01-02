def test_risk_manager_can_capture_portfolio_snapshot(client, auth_headers):
    resp = client.post("/api/v1/portfolio/snapshots", headers=auth_headers["riskmanager"])
    assert resp.status_code == 201
    assert resp.json()["total_loans"] >= 1
# PR 095: Add portfolio historical snapshots
