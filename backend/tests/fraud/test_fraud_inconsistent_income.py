def test_inconsistent_income_triggers_alert_on_scan(client, auth_headers):
    # Customer 1 has ~480k-3.2M annual income; submit application with wildly inflated income
    app = client.post(
        "/api/v1/loan-applications",
        headers=auth_headers["loanofficer"],
        json={
            "customer_id": 1,
            "product_id": 2,
            "applicant_name": "Income Mismatch",
            "date_of_birth": "1988-04-12",
            "employment_type": "Salaried",
            "annual_income": 95000000,
            "monthly_income": 7900000,
            "requested_amount": 200000,
            "tenure_months": 24,
            "interest_rate": 12.4,
            "loan_purpose": "Mismatch test",
        },
    ).json()

    scan = client.post(
        "/api/v1/fraud-alerts/scan",
        headers=auth_headers["fraudinvestigator"],
        json={"application_id": app["id"]},
    )
    assert scan.status_code == 201
    assert any(a["rule_code"] == "INCONSISTENT_INCOME" for a in scan.json())
