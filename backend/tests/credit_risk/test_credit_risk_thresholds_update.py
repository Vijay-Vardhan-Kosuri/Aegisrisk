def test_risk_manager_can_update_thresholds(client, auth_headers):
    h = auth_headers["riskmanager"]
    upd = client.put(
        "/api/v1/credit-risk/thresholds",
        headers=h,
        json={
            "low_risk_max_score": 28.0,
            "moderate_risk_max_score": 52.0,
            "high_risk_max_score": 76.0,
            "dti_warning_pct": 38.0,
            "dti_critical_pct": 52.0,
            "utilization_warning_pct": 45.0,
            "utilization_critical_pct": 70.0,
        },
    )
    assert upd.status_code == 200
    assert upd.json()["dti_warning_pct"] == 38.0
