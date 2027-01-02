def test_delhi_loan_officer_cannot_query_mumbai_branch_applications(client, auth_headers):
    resp = client.get("/api/v1/loan-applications?branch_id=1", headers=auth_headers["loanofficer_del"])
    assert resp.status_code == 403
