def test_delhi_officer_cannot_create_customer_in_mumbai_branch(client, auth_headers):
    resp = client.post(
        "/api/v1/customers",
        headers=auth_headers["loanofficer_del"],
        json={
            "branch_id": 1,
            "first_name": "Test",
            "last_name": "User",
            "date_of_birth": "1991-01-01",
            "email": "test.branch@synthetic.demo",
            "phone": "+91-9810011223",
            "address_line1": "10 CP",
            "city": "Delhi",
            "state": "Delhi",
            "postal_code": "110001",
        },
    )
    assert resp.status_code == 403
