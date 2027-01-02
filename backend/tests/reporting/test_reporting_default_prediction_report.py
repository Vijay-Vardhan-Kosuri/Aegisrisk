def test_generate_default_prediction_report(client, auth_headers):
    resp = client.post(
        "/api/v1/reports/generate",
        headers=auth_headers["creditanalyst"],
        json={"report_type": "loan_default_prediction"},
    )
    assert resp.status_code == 201
    assert "total_predictions" in resp.json()["kpis"]
