def test_risk_manager_can_reject_application_with_rationale(client, auth_headers):
    app = client.post(
        "/api/v1/loan-applications",
        headers=auth_headers["loanofficer"],
        json={
            "customer_id": 1,
            "product_id": 2,
            "applicant_name": "Aarav Patel",
            "date_of_birth": "1988-04-12",
            "employment_type": "Salaried",
            "annual_income": 480000,
            "monthly_income": 40000,
            "requested_amount": 900000,
            "tenure_months": 36,
            "interest_rate": 12.4,
            "loan_purpose": "Rejection test",
            "submit_immediately": True,
        },
    ).json()
    client.post(f"/api/v1/loan-applications/{app['id']}/status", headers=auth_headers["loanofficer"], json={"target_status": "Under Review"})

    dec = client.post(
        f"/api/v1/loan-applications/{app['id']}/decision",
        headers=auth_headers["riskmanager"],
        json={"decision": "Rejected", "rationale": "Excessive debt-to-income ratio"},
    )
    assert dec.status_code == 200
    assert dec.json()["decision"] == "Rejected"
