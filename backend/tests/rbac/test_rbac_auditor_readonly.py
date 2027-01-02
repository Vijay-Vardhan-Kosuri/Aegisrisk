def test_auditor_has_readonly_and_cannot_mutate(client, auth_headers):
    h = auth_headers["auditor"]
    assert client.get("/api/v1/audit-logs", headers=h).status_code == 200
    assert client.get("/api/v1/loan-applications", headers=h).status_code == 200

    # Cannot create customer, approve loan, or modify settings
    assert client.post("/api/v1/loan-applications/1/decision", headers=h, json={"decision": "Approved", "rationale": "Test audit"}).status_code == 403
    assert client.put("/api/v1/settings/risk_thresholds", headers=h, json={"value_json": {}}).status_code == 403
