def test_credit_analyst_can_assess_risk_and_predict_but_cannot_disburse(client, auth_headers):
    h = auth_headers["creditanalyst"]
    assert client.get("/api/v1/credit-risk/assessments", headers=h).status_code == 200
    assert client.get("/api/v1/default-prediction", headers=h).status_code == 200
    assert client.post("/api/v1/loan-applications/1/disburse", headers=h, json={"destination_account_last4": "1234"}).status_code == 403
