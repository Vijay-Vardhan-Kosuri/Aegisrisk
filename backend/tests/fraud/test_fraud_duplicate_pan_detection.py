def test_seeded_duplicate_pan_generates_alert(client, auth_headers):
    alerts = client.get("/api/v1/fraud-alerts?page_size=50", headers=auth_headers["superadmin"]).json()["items"]
    assert any(a["rule_code"] == "DUPLICATE_CUSTOMER_INFO" for a in alerts)
