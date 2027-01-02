def test_dashboard_date_range_filter(client, auth_headers):
    resp = client.get(
        "/api/v1/dashboard?start_date=2026-01-01&end_date=2026-12-31",
        headers=auth_headers["executive"],
    )
    assert resp.status_code == 200
