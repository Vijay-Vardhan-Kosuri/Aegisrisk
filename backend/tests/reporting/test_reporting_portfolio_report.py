def test_generate_loan_portfolio_performance_report(client, auth_headers):
    resp = client.post(
        "/api/v1/reports/generate",
        headers=auth_headers["riskmanager"],
        json={"report_type": "loan_portfolio_performance"},
    )
    assert resp.status_code == 201
    assert resp.json()["report"]["report_code"].startswith("RPT-")
