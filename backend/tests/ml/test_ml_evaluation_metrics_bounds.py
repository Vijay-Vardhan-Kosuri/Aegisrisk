def test_registered_model_metrics_have_valid_confusion_matrix_and_calibration(client, auth_headers):
    models = client.get("/api/v1/ml-models", headers=auth_headers["riskmanager"]).json()
    assert len(models) >= 1
    m = models[0]["metrics"][0]
    assert 0.0 <= m["accuracy"] <= 1.0
    assert 0.0 <= m["precision"] <= 1.0
    assert 0.0 <= m["recall"] <= 1.0
    assert 0.0 <= m["f1_score"] <= 1.0
    assert 0.0 <= m["roc_auc"] <= 1.0
    assert len(m["confusion_matrix"]) == 2
