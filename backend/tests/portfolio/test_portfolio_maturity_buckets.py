def test_portfolio_maturity_distribution_buckets(client, auth_headers):
    resp = client.get("/api/v1/portfolio", headers=auth_headers["riskmanager"]).json()
    buckets = [b["bucket"] for b in resp["maturity_distribution"]]
    assert "<= 12 Months" in buckets
    assert "> 60 Months" in buckets
# PR 093: Add loan portfolio concentration analysis
