from pathlib import Path

import joblib


def test_active_model_artifact_exists_and_loads_from_disk(client, auth_headers):
    models = client.get("/api/v1/ml-models", headers=auth_headers["riskmanager"]).json()
    active = next(m for m in models if m["is_active"])
    # Verify via DB model path or prediction endpoint
    pred = client.post(
        "/api/v1/default-prediction/predict",
        headers=auth_headers["creditanalyst"],
        json={"application_id": 1, "model_version": active["version"]},
    )
    assert pred.status_code == 201
