def test_portfolio_performing_vs_npa_breakdown(client, auth_headers):
    resp = client.get("/api/v1/portfolio", headers=auth_headers["riskmanager"]).json()
    statuses = {item["status"] for item in resp["performing_vs_npa"]}
    assert statuses == {"Performing", "Non-Performing (NPA)"}
# PR 090: Add overdue and default monitoring
