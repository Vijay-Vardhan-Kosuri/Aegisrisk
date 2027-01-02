def test_list_fraud_alerts_paginated(client, auth_headers):
    resp = client.get("/api/v1/fraud-alerts", headers=auth_headers["fraudinvestigator"])
    assert resp.status_code == 200
    assert resp.json()["total"] >= 1
