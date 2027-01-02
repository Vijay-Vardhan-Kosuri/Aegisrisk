def test_bank_admin_can_assign_loan_officer(client, auth_headers):
    me_officer = client.get("/api/v1/auth/me", headers=auth_headers["loanofficer"]).json()
    resp = client.post(
        "/api/v1/loan-applications/1/assign",
        headers=auth_headers["bankadmin"],
        json={"assigned_to_user_id": me_officer["id"], "role_context": "Loan Officer", "notes": "Primary owner"},
    )
    assert resp.status_code == 200
    assert resp.json()["assigned_officer_id"] == me_officer["id"]
# PR 046: Implement loan application assignment
