def test_prediction_for_unknown_application_returns_404(client, auth_headers):
    resp = client.post(
        "/api/v1/default-prediction/predict",
        headers=auth_headers["creditanalyst"],
        json={"application_id": 999999},
    )
    assert resp.status_code == 404
