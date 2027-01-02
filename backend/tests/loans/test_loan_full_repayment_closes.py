def test_full_repayment_automatically_closes_loan(client, auth_headers):
    app = client.post(
        "/api/v1/loan-applications",
        headers=auth_headers["loanofficer"],
        json={
            "customer_id": 1,
            "product_id": 2,
            "applicant_name": "Full Close Test",
            "date_of_birth": "1988-04-12",
            "employment_type": "Salaried",
            "annual_income": 1800000,
            "monthly_income": 150000,
            "requested_amount": 60000,
            "tenure_months": 12,
            "interest_rate": 10.0,
            "loan_purpose": "Closure test",
            "submit_immediately": True,
        },
    ).json()
    client.post(f"/api/v1/loan-applications/{app['id']}/status", headers=auth_headers["loanofficer"], json={"target_status": "Under Review"})
    client.post(f"/api/v1/loan-applications/{app['id']}/decision", headers=auth_headers["riskmanager"], json={"decision": "Approved", "rationale": "Approved"})
    client.post(f"/api/v1/loan-applications/{app['id']}/disburse", headers=auth_headers["bankadmin"], json={"destination_account_last4": "3344"})

    client.post(
        f"/api/v1/loan-applications/{app['id']}/repayments",
        headers=auth_headers["loanofficer"],
        json={"principal_paid": 60000, "interest_paid": 500, "payment_status": "Paid"},
    )
    detail = client.get(f"/api/v1/loan-applications/{app['id']}", headers=auth_headers["loanofficer"]).json()
    assert detail["status"] == "Closed"
    assert float(detail["balance"]["outstanding_principal"]) == 0.0
