def test_add_and_list_credit_history(client, auth_headers):
    h = auth_headers["loanofficer"]
    add = client.post(
        "/api/v1/credit-history",
        headers=h,
        json={
            "customer_id": 1,
            "account_type": "Auto Loan",
            "institution_name": "HDFC Demo Bank",
            "credit_limit": 600000,
            "current_balance": 250000,
            "monthly_emi": 14500,
            "opened_date": "2023-06-01",
            "account_status": "Active",
            "on_time_payment_ratio": 100.0,
        },
    )
    assert add.status_code == 201
    lst = client.get("/api/v1/credit-history?customer_id=1", headers=h)
    assert lst.status_code == 200
    assert any(item["institution_name"] == "HDFC Demo Bank" for item in lst.json())
# PR 038: Implement customer credit history records
