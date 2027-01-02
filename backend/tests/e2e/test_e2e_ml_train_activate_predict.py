def test_ml_train_activate_and_predict_e2e(client, auth_headers):
    sa = auth_headers["superadmin"]
    model = client.post(
        "/api/v1/ml-models/train",
        headers=sa,
        json={"algorithm": "gradient_boosting", "tune_hyperparameters": False, "activate_on_completion": True},
    )
    assert model.status_code == 201
    version = model.json()["version"]

    pred = client.post(
        "/api/v1/default-prediction/predict",
        headers=auth_headers["creditanalyst"],
        json={"application_id": 1},
    )
    assert pred.status_code == 201
    assert pred.json()["model_version"] == version
