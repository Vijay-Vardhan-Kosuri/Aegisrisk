def test_pii_is_masked_for_standard_roles_and_visible_for_superadmin(client, auth_headers):
    c_officer = client.get("/api/v1/customers/1", headers=auth_headers["loanofficer"]).json()
    assert "*" in (c_officer["pan_number"] or "")
    assert "*" in c_officer["phone"]

    c_admin = client.get("/api/v1/customers/1", headers=auth_headers["superadmin"]).json()
    assert "*" not in (c_admin["pan_number"] or "")
# PR 040: Add customer profile activity history
