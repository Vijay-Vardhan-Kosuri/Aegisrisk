def test_fraud_alert_escalation_and_false_positive_resolution(client, auth_headers):
    h = auth_headers["fraudinvestigator"]
    alerts = client.get("/api/v1/fraud-alerts", headers=h).json()["items"]
    alert_id = alerts[0]["id"]

    esc = client.post(
        f"/api/v1/fraud-alerts/{alert_id}/status",
        headers=h,
        json={"new_status": "Escalated", "findings": "Escalating for KYC verification"},
    )
    assert esc.status_code == 200
    assert esc.json()["status"] == "Escalated"

    fp = client.post(
        f"/api/v1/fraud-alerts/{alert_id}/status",
        headers=h,
        json={"new_status": "False Positive", "findings": "Customer provided updated utility bill"},
    )
    assert fp.status_code == 200
    assert fp.json()["status"] == "False Positive"
