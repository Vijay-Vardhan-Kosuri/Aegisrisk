def test_run_credit_risk_assessment_endpoint(client, auth_headers):
    resp = client.post(
        "/api/v1/credit-risk/assess",
        headers=auth_headers["creditanalyst"],
        json={"customer_id": 1, "analyst_notes": "Quarterly review"},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["risk_category"] in {"Low Risk", "Moderate Risk", "High Risk", "Very High Risk"}
    assert len(body["factor_breakdown"]) == 6
    assert "dti_ratio" in body
# PR 076: Implement credit profile risk segmentation
