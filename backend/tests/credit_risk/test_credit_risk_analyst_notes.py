def test_analyst_notes_persisted_on_assessment(client, auth_headers):
    resp = client.post(
        "/api/v1/credit-risk/assess",
        headers=auth_headers["creditanalyst"],
        json={"customer_id": 1, "analyst_notes": "Verified collateral valuation"},
    )
    assert resp.status_code == 201
    assert resp.json()["analyst_notes"] == "Verified collateral valuation"
# PR 060: Add credit risk assessment reporting
