def test_portfolio_branch_breakdown_present(client, auth_headers):
    resp = client.get("/api/v1/portfolio", headers=auth_headers["riskmanager"]).json()
    assert len(resp["by_branch"]) >= 1
# PR 094: Implement branch-wise portfolio analytics
