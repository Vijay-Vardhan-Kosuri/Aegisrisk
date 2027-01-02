def test_fraud_investigator_can_access_alerts_but_not_settings(client, auth_headers):
    h = auth_headers["fraudinvestigator"]
    assert client.get("/api/v1/fraud-alerts", headers=h).status_code == 200
    assert client.get("/api/v1/investigations", headers=h).status_code == 200
    assert client.get("/api/v1/settings", headers=h).status_code == 403
    assert client.get("/api/v1/audit-logs", headers=h).status_code == 403
