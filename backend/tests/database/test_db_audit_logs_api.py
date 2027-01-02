def test_audit_logs_searchable_by_action(client, auth_headers):
    resp = client.get("/api/v1/audit-logs?action=LOGIN", headers=auth_headers["auditor"])
    assert resp.status_code == 200
    assert resp.json()["total"] >= 1
