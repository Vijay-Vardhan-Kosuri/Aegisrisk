def test_default_prediction_returns_probability_and_top_features(client, auth_headers):
    resp = client.post(
        "/api/v1/default-prediction/predict",
        headers=auth_headers["creditanalyst"],
        json={"application_id": 1},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert 0.0 <= body["default_probability"] <= 1.0
    assert len(body["top_contributing_features"]) > 0
