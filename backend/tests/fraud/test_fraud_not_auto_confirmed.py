def test_newly_detected_alerts_never_auto_confirm(client, auth_headers):
    alerts = client.get("/api/v1/fraud-alerts?page_size=50", headers=auth_headers["fraudinvestigator"]).json()["items"]
    for a in alerts:
        if a["resolved_at"] is None:
            assert a["status"] != "Confirmed"
