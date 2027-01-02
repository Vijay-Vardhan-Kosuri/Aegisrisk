def test_seeded_shared_contact_generates_alert(client, auth_headers):
    alerts = client.get("/api/v1/fraud-alerts?page_size=50", headers=auth_headers["fraudinvestigator"]).json()["items"]
    assert any(a["rule_code"] == "SHARED_CONTACT_INFO" for a in alerts)
