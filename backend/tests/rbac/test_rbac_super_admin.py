def test_super_admin_can_access_admin_endpoints(client, auth_headers):
    h = auth_headers["superadmin"]
    assert client.get("/api/v1/users", headers=h).status_code == 200
    assert client.get("/api/v1/roles", headers=h).status_code == 200
    assert client.get("/api/v1/permissions", headers=h).status_code == 200
    assert client.get("/api/v1/audit-logs", headers=h).status_code == 200
    assert client.get("/api/v1/settings", headers=h).status_code == 200
# PR 023: Add Super Admin role and initial permissions
