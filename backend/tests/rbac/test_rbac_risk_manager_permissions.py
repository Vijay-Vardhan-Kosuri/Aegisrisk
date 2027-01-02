def test_risk_manager_can_view_models_and_portfolio_but_not_create_users(client, auth_headers):
    h = auth_headers["riskmanager"]
    assert client.get("/api/v1/portfolio", headers=h).status_code == 200
    assert client.get("/api/v1/ml-models", headers=h).status_code == 200
    assert client.get("/api/v1/credit-risk/thresholds", headers=h).status_code == 200
    assert client.get("/api/v1/users", headers=h).status_code == 403
