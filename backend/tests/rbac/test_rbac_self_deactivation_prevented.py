def test_super_admin_cannot_deactivate_self(client, auth_headers):
    h = auth_headers["superadmin"]
    me = client.get("/api/v1/auth/me", headers=h).json()
    resp = client.patch(f"/api/v1/users/{me['id']}", headers=h, json={"is_active": False})
    assert resp.status_code == 400
