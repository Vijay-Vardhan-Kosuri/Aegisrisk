def test_assessment_fails_gracefully_without_employment_profile(client, auth_headers):
    cust = client.post(
        "/api/v1/customers",
        headers=auth_headers["loanofficer"],
        json={
            "branch_id": 1,
            "first_name": "NoProfile",
            "last_name": "Borrower",
            "date_of_birth": "1992-01-01",
            "email": "noprofile@synthetic.demo",
            "phone": "+91-9820011199",
            "address_line1": "1 Test St",
            "city": "Mumbai",
            "state": "Maharashtra",
            "postal_code": "400001",
        },
    ).json()

    resp = client.post(
        "/api/v1/credit-risk/assess",
        headers=auth_headers["creditanalyst"],
        json={"customer_id": cust["id"]},
    )
    assert resp.status_code == 400
