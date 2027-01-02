def test_loan_officer_can_register_customer(client, auth_headers):
    resp = client.post(
        "/api/v1/customers",
        headers=auth_headers["loanofficer"],
        json={
            "branch_id": 1,
            "first_name": "Kiran",
            "last_name": "Desai",
            "date_of_birth": "1990-05-14",
            "email": "kiran.desai@synthetic.demo",
            "phone": "+91-9820099901",
            "pan_number": "KLMNP4567Q",
            "address_line1": "42 Marine Drive",
            "city": "Mumbai",
            "state": "Maharashtra",
            "postal_code": "400002",
            "segment": "Salaried",
            "employment": {
                "employment_type": "Salaried",
                "annual_income": 1200000,
                "monthly_income": 100000,
                "employment_duration_months": 48,
            },
            "financial_profile": {
                "monthly_debt_obligations": 20000,
                "existing_liabilities": 240000,
                "total_available_credit": 400000,
                "outstanding_credit": 80000,
            },
        },
    )
    assert resp.status_code == 201
    assert resp.json()["customer_code"].startswith("CUST-")
    assert resp.json()["full_name"] == "Kiran Desai"
# PR 036: Implement customer employment information
