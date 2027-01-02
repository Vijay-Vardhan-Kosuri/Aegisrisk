def test_valid_status_transitions_draft_to_risk_assessment(client, auth_headers):
    h = auth_headers["loanofficer"]
    app = client.post(
        "/api/v1/loan-applications",
        headers=h,
        json={
            "customer_id": 1,
            "product_id": 2,
            "applicant_name": "Aarav Patel",
            "date_of_birth": "1988-04-12",
            "employment_type": "Salaried",
            "annual_income": 1500000,
            "monthly_income": 125000,
            "requested_amount": 300000,
            "tenure_months": 24,
            "interest_rate": 12.4,
            "loan_purpose": "Transition test",
            "submit_immediately": False,
        },
    ).json()

    for target in ["Submitted", "Under Review", "Risk Assessment"]:
        r = client.post(
            f"/api/v1/loan-applications/{app['id']}/status",
            headers=h,
            json={"target_status": target},
        )
        assert r.status_code == 200
        assert r.json()["status"] == target
# PR 048: Implement loan application review interface
