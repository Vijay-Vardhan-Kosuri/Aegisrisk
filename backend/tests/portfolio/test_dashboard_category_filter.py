def test_dashboard_loan_category_filter(client, auth_headers):
    resp = client.get("/api/v1/dashboard?loan_category=Home", headers=auth_headers["executive"])
    assert resp.status_code == 200
    dist = resp.json()["portfolio_distribution"]
    assert all(d["category"] == "Home" for d in dist)
