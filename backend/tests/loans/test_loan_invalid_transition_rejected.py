def test_cannot_jump_from_draft_to_closed_or_approved(client, auth_headers):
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
            "requested_amount": 200000,
            "tenure_months": 24,
            "interest_rate": 12.4,
            "loan_purpose": "Invalid transition",
            "submit_immediately": False,
        },
    ).json()

    assert client.post(f"/api/v1/loan-applications/{app['id']}/status", headers=h, json={"target_status": "Closed"}).status_code == 400
    assert client.post(f"/api/v1/loan-applications/{app['id']}/status", headers=h, json={"target_status": "Approved"}).status_code == 400
