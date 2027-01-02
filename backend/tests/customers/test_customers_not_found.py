def test_get_nonexistent_customer_returns_404(client, auth_headers):
    resp = client.get("/api/v1/customers/999999", headers=auth_headers["superadmin"])
    assert resp.status_code == 404
