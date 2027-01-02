def test_approved_loan_disbursement_creates_balance(client, auth_headers):
    app = client.post(
        "/api/v1/loan-applications",
        headers=auth_headers["loanofficer"],
        json={
            "customer_id": 1,
            "product_id": 2,
            "applicant_name": "Disburse Test",
            "date_of_birth": "1988-04-12",
            "employment_type": "Salaried",
            "annual_income": 1800000,
            "monthly_income": 150000,
            "requested_amount": 300000,
            "tenure_months": 24,
            "interest_rate": 12.4,
            "loan_purpose": "Disbursement test",
            "submit_immediately": True,
        },
    ).json()
    client.post(f"/api/v1/loan-applications/{app['id']}/status", headers=auth_headers["loanofficer"], json={"target_status": "Under Review"})
    client.post(f"/api/v1/loan-applications/{app['id']}/decision", headers=auth_headers["riskmanager"], json={"decision": "Approved", "rationale": "Approved for disbursement"})

    disb = client.post(
        f"/api/v1/loan-applications/{app['id']}/disburse",
        headers=auth_headers["bankadmin"],
        json={"payment_mode": "NEFT", "destination_account_last4": "8899"},
    )
    assert disb.status_code == 201
    assert disb.json()["disbursement_reference"].startswith("DISB-")

    detail = client.get(f"/api/v1/loan-applications/{app['id']}", headers=auth_headers["bankadmin"]).json()
    assert detail["status"] == "Disbursed"
    assert float(detail["balance"]["outstanding_principal"]) == 300000.0
# PR 050: Add loan disbursement management
