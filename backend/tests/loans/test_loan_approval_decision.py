def test_risk_manager_can_approve_submitted_application_under_review(client, auth_headers):
    app = client.post(
        "/api/v1/loan-applications",
        headers=auth_headers["loanofficer"],
        json={
            "customer_id": 1,
            "product_id": 2,
            "applicant_name": "Aarav Patel",
            "date_of_birth": "1988-04-12",
            "employment_type": "Salaried",
            "annual_income": 1800000,
            "monthly_income": 150000,
            "requested_amount": 400000,
            "tenure_months": 36,
            "interest_rate": 12.4,
            "loan_purpose": "Approval test",
            "submit_immediately": True,
        },
    ).json()
    client.post(f"/api/v1/loan-applications/{app['id']}/status", headers=auth_headers["loanofficer"], json={"target_status": "Under Review"})

    dec = client.post(
        f"/api/v1/loan-applications/{app['id']}/decision",
        headers=auth_headers["riskmanager"],
        json={"decision": "Approved", "rationale": "Strong income and clean repayment history"},
    )
    assert dec.status_code == 200
    assert dec.json()["decision"] == "Approved"
# PR 049: Add loan approval and rejection workflow
