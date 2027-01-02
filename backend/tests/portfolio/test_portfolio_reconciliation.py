def test_portfolio_principal_reconciles_disbursed_minus_repaid(client, auth_headers):
    resp = client.get("/api/v1/portfolio", headers=auth_headers["riskmanager"])
    assert resp.status_code == 200
    s = resp.json()["summary"]
    assert round(s["disbursed_amount"] if "disbursed_amount" in s else s["total_disbursed"], 2) == round(
        s["outstanding_principal"] + s["repaid_principal"], 2
    )
