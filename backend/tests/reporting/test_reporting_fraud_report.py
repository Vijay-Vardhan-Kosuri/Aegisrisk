def test_generate_fraud_monitoring_report(client, auth_headers):
    resp = client.post(
        "/api/v1/reports/generate",
        headers=auth_headers["fraudinvestigator"],
        json={"report_type": "fraud_monitoring"},
    )
    assert resp.status_code == 201
    assert "total_alerts" in resp.json()["kpis"]
