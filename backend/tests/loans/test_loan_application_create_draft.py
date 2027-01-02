def test_create_draft_loan_application(client, auth_headers):
    resp = client.post(
        "/api/v1/loan-applications",
        headers=auth_headers["loanofficer"],
        json={
            "customer_id": 1,
            "product_id": 2,
            "applicant_name": "Aarav Patel",
            "date_of_birth": "1988-04-12",
            "employment_type": "Salaried",
            "annual_income": 1500000,
            "monthly_income": 125000,
            "requested_amount": 350000,
            "tenure_months": 36,
            "interest_rate": 12.4,
            "loan_purpose": "Home renovation",
            "submit_immediately": False,
        },
    )
    assert resp.status_code == 201
    assert resp.json()["status"] == "Draft"
# PR 088: Add loan repayment schedule generation
