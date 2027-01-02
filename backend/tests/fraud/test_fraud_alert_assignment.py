def test_assign_fraud_alert_to_investigator(client, auth_headers):
    h = auth_headers["fraudinvestigator"]
    me = client.get("/api/v1/auth/me", headers=h).json()
    alerts = client.get("/api/v1/fraud-alerts?status=New", headers=h).json()["items"]
    if not alerts:
        alerts = client.get("/api/v1/fraud-alerts", headers=h).json()["items"]
    alert_id = alerts[0]["id"]

    resp = client.post(
        f"/api/v1/fraud-alerts/{alert_id}/assign",
        headers=h,
        json={"investigator_id": me["id"], "notes": "Taking ownership"},
    )
    assert resp.status_code == 200
    assert resp.json()["assigned_investigator_id"] == me["id"]
    if alerts[0]["status"] == "New":
        assert resp.json()["status"] == "Under Investigation"
