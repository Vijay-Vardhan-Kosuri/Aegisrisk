def test_complete_loan_lifecycle_e2e(client, auth_headers):
    # 1. Loan Officer registers customer
    cust = client.post(
        "/api/v1/customers",
        headers=auth_headers["loanofficer"],
        json={
            "branch_id": 1,
            "first_name": "E2E",
            "last_name": "Borrower",
            "date_of_birth": "1989-07-15",
            "email": "e2e.borrower@synthetic.demo",
            "phone": "+91-9820077788",
            "address_line1": "100 Nariman Point",
            "city": "Mumbai",
            "state": "Maharashtra",
            "postal_code": "400021",
            "employment": {
                "employment_type": "Salaried",
                "annual_income": 2400000,
                "monthly_income": 200000,
                "employment_duration_months": 60,
            },
            "financial_profile": {
                "monthly_debt_obligations": 25000,
                "existing_liabilities": 300000,
                "total_available_credit": 600000,
                "outstanding_credit": 90000,
            },
        },
    ).json()

    # 2. Loan Officer creates and submits application
    app = client.post(
        "/api/v1/loan-applications",
        headers=auth_headers["loanofficer"],
        json={
            "customer_id": cust["id"],
            "product_id": 2,
            "applicant_name": cust["full_name"],
            "date_of_birth": "1989-07-15",
            "employment_type": "Salaried",
            "annual_income": 2400000,
            "monthly_income": 200000,
            "requested_amount": 500000,
            "tenure_months": 36,
            "interest_rate": 12.4,
            "loan_purpose": "E2E Personal Loan",
            "submit_immediately": True,
        },
    ).json()

    # 3. Move to Under Review -> Risk Assessment
    client.post(f"/api/v1/loan-applications/{app['id']}/status", headers=auth_headers["loanofficer"], json={"target_status": "Under Review"})
    client.post(f"/api/v1/loan-applications/{app['id']}/status", headers=auth_headers["loanofficer"], json={"target_status": "Risk Assessment"})

    # 4. Credit Analyst runs risk assessment & ML prediction
    risk = client.post("/api/v1/credit-risk/assess", headers=auth_headers["creditanalyst"], json={"customer_id": cust["id"], "application_id": app["id"]})
    assert risk.status_code == 201
    pred = client.post("/api/v1/default-prediction/predict", headers=auth_headers["creditanalyst"], json={"application_id": app["id"]})
    assert pred.status_code == 201

    # 5. Risk Manager approves
    dec = client.post(f"/api/v1/loan-applications/{app['id']}/decision", headers=auth_headers["riskmanager"], json={"decision": "Approved", "rationale": "Low DTI and strong income"})
    assert dec.status_code == 200

    # 6. Bank Admin disburses
    disb = client.post(f"/api/v1/loan-applications/{app['id']}/disburse", headers=auth_headers["bankadmin"], json={"destination_account_last4": "9090"})
    assert disb.status_code == 201

    # 7. Loan Officer records repayment
    rep = client.post(f"/api/v1/loan-applications/{app['id']}/repayments", headers=auth_headers["loanofficer"], json={"principal_paid": 100000, "interest_paid": 5000})
    assert rep.status_code == 201
