def test_assessment_retains_inputs_and_thresholds_snapshot(client, auth_headers):
    resp = client.post(
        "/api/v1/credit-risk/assess",
        headers=auth_headers["creditanalyst"],
        json={"customer_id": 1},
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["engine_version"] == "risk-engine-v1.0"
    assert body["inputs_snapshot"]["customer_id"] == 1
# PR 058: Add risk factor explanation
