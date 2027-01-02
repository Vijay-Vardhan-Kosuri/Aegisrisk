def test_update_draft_application(client, auth_headers):
    create = client.post(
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
            "requested_amount": 250000,
            "tenure_months": 24,
            "interest_rate": 12.4,
            "loan_purpose": "Initial purpose",
            "submit_immediately": False,
        },
    ).json()

    upd = client.patch(
        f"/api/v1/loan-applications/{create['id']}",
        headers=auth_headers["loanofficer"],
        json={"loan_purpose": "Updated medical expense", "requested_amount": 300000},
    )
    assert upd.status_code == 200
    assert upd.json()["loan_purpose"] == "Updated medical expense"
