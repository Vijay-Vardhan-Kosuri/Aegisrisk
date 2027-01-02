def test_super_admin_can_train_and_switch_active_model(client, auth_headers):
    h = auth_headers["superadmin"]
    trained = client.post(
        "/api/v1/ml-models/train",
        headers=h,
        json={"algorithm": "logistic_regression", "tune_hyperparameters": False, "activate_on_completion": False},
    )
    assert trained.status_code == 201
    new_id = trained.json()["id"]

    act = client.post(f"/api/v1/ml-models/{new_id}/activate", headers=h)
    assert act.status_code == 200
    assert act.json()["is_active"] is True
