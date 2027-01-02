def test_customers_pagination_and_search(client, auth_headers):
    h = auth_headers["superadmin"]
    resp = client.get("/api/v1/customers?page=1&page_size=5", headers=h)
    assert resp.status_code == 200
    body = resp.json()
    assert len(body["items"]) == 5
    assert body["total"] >= 24
    assert body["total_pages"] >= 5
# PR 035: Add customer search and filtering
