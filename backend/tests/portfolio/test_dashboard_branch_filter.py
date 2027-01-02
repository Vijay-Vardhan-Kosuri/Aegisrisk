def test_dashboard_branch_filter_changes_totals(client, auth_headers):
    h = auth_headers["executive"]
    all_kpis = client.get("/api/v1/dashboard", headers=h).json()["kpis"]
    branch_kpis = client.get("/api/v1/dashboard?branch_id=1", headers=h).json()["kpis"]
    assert branch_kpis["total_applications"] < all_kpis["total_applications"]
