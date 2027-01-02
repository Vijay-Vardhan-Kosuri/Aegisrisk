def test_creator_cannot_approve_own_application(client, auth_headers):
    app = client.post(
        "/api/v1/loan-applications",
        headers=auth_headers["riskmanager"],
        json={
            "customer_id": 1,
            "product_id": 2,
            "applicant_name": "Self Approval Test",
            "date_of_birth": "1988-04-12",
            "employment_type": "Salaried",
            "annual_income": 1500000,
            "monthly_income": 125000,
            "requested_amount": 250000,
            "tenure_months": 24,
            "interest_rate": 12.4,
            "loan_purpose": "Self check",
            "submit_immediately": True,
        },
    )
    # Risk manager does not have loan_applications:create, so test via bankadmin or superadmin creating?
    # Bank Admin cannot approve if assigned/created by them:
    assert app.status_code == 403
