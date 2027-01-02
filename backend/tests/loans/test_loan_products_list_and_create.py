def test_list_and_create_loan_product(client, auth_headers):
    lst = client.get("/api/v1/loan-products", headers=auth_headers["loanofficer"])
    assert lst.status_code == 200
    assert len(lst.json()) >= 5

    create = client.post(
        "/api/v1/loan-products",
        headers=auth_headers["superadmin"],
        json={
            "code": "EDU-PRM",
            "name": "Education Prime Loan",
            "category": "Education",
            "min_amount": 100000,
            "max_amount": 5000000,
            "min_tenure_months": 12,
            "max_tenure_months": 120,
            "base_interest_rate": 9.25,
        },
    )
    assert create.status_code == 201
    assert create.json()["code"] == "EDU-PRM"
# PR 041: Implement loan product management
