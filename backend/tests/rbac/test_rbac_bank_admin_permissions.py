def test_bank_admin_cannot_escalate_to_super_admin(client, auth_headers):
    h = auth_headers["bankadmin"]
    resp = client.post(
        "/api/v1/users",
        headers=h,
        json={
            "username": "rogue_admin",
            "email": "rogue@aegisrisk.demo",
            "full_name": "Rogue Admin",
            "password": "Password@2026",
            "branch_id": 1,
            "role_names": ["Super Admin"],
        },
    )
    assert resp.status_code == 403
