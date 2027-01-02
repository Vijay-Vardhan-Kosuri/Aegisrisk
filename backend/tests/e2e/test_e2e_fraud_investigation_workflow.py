def test_fraud_detection_to_investigation_resolution_e2e(client, auth_headers):
    h = auth_headers["fraudinvestigator"]
    scan = client.post("/api/v1/fraud-alerts/scan", headers=h, json={})
    assert scan.status_code == 201

    alerts = client.get("/api/v1/fraud-alerts", headers=h).json()["items"]
    target = alerts[0]
    me = client.get("/api/v1/auth/me", headers=h).json()

    client.post(f"/api/v1/fraud-alerts/{target['id']}/assign", headers=h, json={"investigator_id": me["id"]})
    res = client.post(
        f"/api/v1/fraud-alerts/{target['id']}/status",
        headers=h,
        json={"new_status": "Resolved", "findings": "E2E investigation completed and resolved"},
    )
    assert res.status_code == 200
    assert res.json()["status"] == "Resolved"
