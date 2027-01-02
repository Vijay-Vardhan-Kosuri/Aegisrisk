def test_unusual_loan_amount_rule_triggers_alert(client, auth_headers):
    alerts = client.get("/api/v1/fraud-alerts?page_size=50", headers=auth_headers["fraudinvestigator"]).json()["items"]
    assert any(a["rule_code"] == "UNUSUAL_LOAN_AMOUNT" for a in alerts)
