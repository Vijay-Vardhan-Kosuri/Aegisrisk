def test_executive_dashboard_kpis_derived_from_db(client, auth_headers):
    resp = client.get("/api/v1/dashboard", headers=auth_headers["executive"])
    assert resp.status_code == 200
    kpis = resp.json()["kpis"]
    assert kpis["total_applications"] >= 28
    assert float(kpis["total_disbursements"]) > 0
    assert float(kpis["outstanding_loan_balance"]) > 0
