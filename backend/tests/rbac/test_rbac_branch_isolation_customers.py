def test_delhi_loan_officer_cannot_view_mumbai_customer(client, auth_headers):
    # Customer 1 belongs to branch 1 (Mumbai); loanofficer_del is branch 2 (Delhi)
    mumbai_list = client.get("/api/v1/customers", headers=auth_headers["loanofficer"]).json()["items"]
    mumbai_cust = next(c for c in mumbai_list if c["branch_id"] == 1)

    resp = client.get(f"/api/v1/customers/{mumbai_cust['id']}", headers=auth_headers["loanofficer_del"])
    assert resp.status_code == 403
# PR 026: Implement branch-level access restrictions
