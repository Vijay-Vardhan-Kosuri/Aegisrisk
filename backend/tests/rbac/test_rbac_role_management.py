def test_super_admin_can_create_custom_role_and_update_permissions(client, auth_headers):
    h = auth_headers["superadmin"]
    create = client.post(
        "/api/v1/roles",
        headers=h,
        json={
            "name": "Junior Reviewer",
            "slug": "junior-reviewer",
            "description": "Read-only loan reviewer",
            "permission_codes": ["loan_applications:read", "customers:read"],
        },
    )
    assert create.status_code == 201
    role_id = create.json()["id"]

    upd = client.put(
        f"/api/v1/roles/{role_id}/permissions",
        headers=h,
        json={"permission_codes": ["loan_applications:read", "customers:read", "credit_risk:read"]},
    )
    assert upd.status_code == 200
    assert "credit_risk:read" in upd.json()["permissions"]
# PR 029: Implement granular permission management
