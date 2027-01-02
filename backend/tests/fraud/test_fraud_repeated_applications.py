def test_repeated_applications_within_30_days_triggers_alert(client, auth_headers):
    for idx in range(3):
        app = client.post(
            "/api/v1/loan-applications",
            headers=auth_headers["loanofficer"],
            json={
                "customer_id": 1,
                "product_id": 2,
                "applicant_name": "Velocity Test",
                "date_of_birth": "1985-02-02",
                "employment_type": "Salaried",
                "annual_income": 1200000,
                "monthly_income": 100000,
                "requested_amount": 150000,
                "tenure_months": 24,
                "interest_rate": 12.4,
                "loan_purpose": f"Burst {idx}",
            },
        ).json()

    scan = client.post(
        "/api/v1/fraud-alerts/scan",
        headers=auth_headers["fraudinvestigator"],
        json={"application_id": app["id"]},
    )
    assert scan.status_code == 201
    assert any(a["rule_code"] == "REPEATED_APPLICATIONS" for a in scan.json())
