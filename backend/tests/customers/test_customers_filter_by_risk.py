def test_filter_customers_by_risk_classification(client, auth_headers):
    resp = client.get("/api/v1/customers?risk_classification=Low%20Risk", headers=auth_headers["superadmin"])
    assert resp.status_code == 200
    for item in resp.json()["items"]:
        assert item["risk_classification"] == "Low Risk"
