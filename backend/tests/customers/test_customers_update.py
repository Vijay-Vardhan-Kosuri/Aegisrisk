def test_update_customer_segment_and_kyc(client, auth_headers):
    resp = client.patch(
        "/api/v1/customers/1",
        headers=auth_headers["loanofficer"],
        json={"segment": "HNI", "kyc_verified": True},
    )
    assert resp.status_code == 200
    assert resp.json()["segment"] == "HNI"
# PR 037: Add customer financial profile management
