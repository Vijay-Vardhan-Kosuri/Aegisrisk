def test_super_admin_role_permissions_cannot_be_stripped(client, auth_headers):
    h = auth_headers["superadmin"]
    roles = client.get("/api/v1/roles", headers=h).json()
    sa_role = next(r for r in roles if r["name"] == "Super Admin")
    resp = client.put(
        f"/api/v1/roles/{sa_role['id']}/permissions",
        headers=h,
        json={"permission_codes": ["dashboard:read"]},
    )
    assert resp.status_code == 400
