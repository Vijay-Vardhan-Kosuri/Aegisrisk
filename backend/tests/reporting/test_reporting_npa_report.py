def test_generate_npa_report(client, auth_headers):
    resp = client.post(
        "/api/v1/reports/generate",
        headers=auth_headers["bankadmin"],
        json={"report_type": "non_performing_asset"},
    )
    assert resp.status_code == 201
