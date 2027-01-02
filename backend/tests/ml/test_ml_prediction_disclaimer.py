def test_prediction_includes_non_guarantee_disclaimer(client, auth_headers):
    resp = client.post(
        "/api/v1/default-prediction/predict",
        headers=auth_headers["creditanalyst"],
        json={"application_id": 1},
    )
    assert resp.status_code == 201
    assert "not a guaranteed outcome" in resp.json()["disclaimer"].lower()
