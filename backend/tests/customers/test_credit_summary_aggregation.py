def test_customer_credit_summary_contains_disclaimer_and_totals(client, auth_headers):
    resp = client.get("/api/v1/customers/1/credit-summary", headers=auth_headers["creditanalyst"])
    assert resp.status_code == 200
    body = resp.json()
    assert "not an official" in body["score_disclaimer"].lower() or "demonstration" in body["score_disclaimer"].lower()
    assert body["active_accounts_count"] >= 1
    assert len(body["score_history"]) >= 1
# PR 073: Implement customer payment behavior analytics
