def test_application_rejects_amount_outside_product_bounds(client, auth_headers):
    resp = client.post(
        "/api/v1/loan-applications",
        headers=auth_headers["loanofficer"],
        json={
            "customer_id": 1,
            "product_id": 1,  # Home loan min 500,000
            "applicant_name": "Aarav Patel",
            "date_of_birth": "1988-04-12",
            "employment_type": "Salaried",
            "annual_income": 1500000,
            "monthly_income": 125000,
            "requested_amount": 10000,
            "tenure_months": 36,
            "interest_rate": 8.65,
            "loan_purpose": "Too small",
        },
    )
    assert resp.status_code == 400
# PR 087: Implement EMI calculation service
