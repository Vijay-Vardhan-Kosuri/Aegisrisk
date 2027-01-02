from app.database.seed import DEMO_PASSWORD


def test_logout_revokes_access_token(client):
    login_resp = client.post("/api/v1/auth/login", json={"username": "creditanalyst", "password": DEMO_PASSWORD})
    token = login_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    me_before = client.get("/api/v1/auth/me", headers=headers)
    assert me_before.status_code == 200

    logout_resp = client.post("/api/v1/auth/logout", headers=headers)
    assert logout_resp.status_code == 200

    me_after = client.get("/api/v1/auth/me", headers=headers)
    assert me_after.status_code == 401
