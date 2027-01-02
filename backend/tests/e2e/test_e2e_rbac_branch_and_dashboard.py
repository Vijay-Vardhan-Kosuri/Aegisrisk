def test_branch_scoped_vs_executive_dashboard_e2e(client, auth_headers):
    exec_dash = client.get("/api/v1/dashboard", headers=auth_headers["executive"]).json()
    officer_dash = client.get("/api/v1/dashboard", headers=auth_headers["loanofficer"]).json()
    assert exec_dash["kpis"]["total_applications"] >= officer_dash["kpis"]["total_applications"]
