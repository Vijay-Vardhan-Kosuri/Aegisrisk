def test_loan_officer_can_read_but_cannot_manage_users_or_models(client, auth_headers):
    h = auth_headers["loanofficer"]
    assert client.get("/api/v1/loan-applications", headers=h).status_code == 200
    assert client.get("/api/v1/customers", headers=h).status_code == 200
    assert client.get("/api/v1/users", headers=h).status_code == 403
    assert client.post("/api/v1/ml-models/train", headers=h, json={"algorithm": "logistic_regression"}).status_code == 403
