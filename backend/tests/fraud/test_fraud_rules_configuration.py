def test_super_admin_can_configure_fraud_rules(client, auth_headers):
    h = auth_headers["superadmin"]
    resp = client.put(
        "/api/v1/fraud-alerts/rules",
        headers=h,
        json={
            "max_applications_30d": 4,
            "high_loan_to_annual_income_ratio": 6.0,
            "income_discrepancy_pct": 30.0,
            "max_failed_apps_90d": 3,
        },
    )
    assert resp.status_code == 200
    assert resp.json()["max_applications_30d"] == 4
