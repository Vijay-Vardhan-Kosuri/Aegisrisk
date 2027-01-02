def test_list_historical_assessments_for_customer(client, auth_headers):
    resp = client.get("/api/v1/credit-risk/assessments?customer_id=1", headers=auth_headers["creditanalyst"])
    assert resp.status_code == 200
    assert len(resp.json()) >= 1
# PR 059: Implement historical risk assessment comparison
