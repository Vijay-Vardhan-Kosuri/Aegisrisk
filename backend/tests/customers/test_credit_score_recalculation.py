def test_credit_score_recalculation_appends_history(client, auth_headers):
    h = auth_headers["creditanalyst"]
    before = client.get("/api/v1/customers/1/credit-summary", headers=h).json()["score_history"]
    recalc = client.post("/api/v1/customers/1/credit-score/recalculate", headers=h)
    assert recalc.status_code == 200
    assert 300 <= recalc.json()["internal_score"] <= 900

    after = client.get("/api/v1/customers/1/credit-summary", headers=h).json()["score_history"]
    assert len(after) == len(before) + 1
# PR 072: Add credit score history tracking
