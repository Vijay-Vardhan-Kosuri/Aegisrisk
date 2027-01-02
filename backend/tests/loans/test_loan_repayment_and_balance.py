def test_repayment_reduces_outstanding_principal(client, auth_headers):
    app = client.post(
        "/api/v1/loan-applications",
        headers=auth_headers["loanofficer"],
        json={
            "customer_id": 1,
            "product_id": 2,
            "applicant_name": "Repay Test",
            "date_of_birth": "1988-04-12",
            "employment_type": "Salaried",
            "annual_income": 1800000,
            "monthly_income": 150000,
            "requested_amount": 100000,
            "tenure_months": 12,
            "interest_rate": 12.0,
            "loan_purpose": "Repay test",
            "submit_immediately": True,
        },
    ).json()
    client.post(f"/api/v1/loan-applications/{app['id']}/status", headers=auth_headers["loanofficer"], json={"target_status": "Under Review"})
    client.post(f"/api/v1/loan-applications/{app['id']}/decision", headers=auth_headers["riskmanager"], json={"decision": "Approved", "rationale": "Approved"})
    client.post(f"/api/v1/loan-applications/{app['id']}/disburse", headers=auth_headers["bankadmin"], json={"destination_account_last4": "1122"})

    rep = client.post(
        f"/api/v1/loan-applications/{app['id']}/repayments",
        headers=auth_headers["loanofficer"],
        json={"principal_paid": 25000, "interest_paid": 1000, "payment_status": "Paid"},
    )
    assert rep.status_code == 201

    detail = client.get(f"/api/v1/loan-applications/{app['id']}", headers=auth_headers["loanofficer"]).json()
    assert float(detail["balance"]["outstanding_principal"]) == 75000.0
    assert float(detail["balance"]["repaid_principal"]) == 25000.0
# PR 089: Implement loan repayment recording
