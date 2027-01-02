def test_assessment_linked_to_loan_application_includes_proposed_emi(client, auth_headers):
    resp = client.post(
        "/api/v1/credit-risk/assess",
        headers=auth_headers["creditanalyst"],
        json={"customer_id": 1, "application_id": 1},
    )
    assert resp.status_code == 201
    assert resp.json()["inputs_snapshot"]["estimated_proposed_emi"] > 0
# PR 075: Add customer credit profile comparison
