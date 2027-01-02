from app.database.seed import DEMO_PASSWORD


def test_login_returns_jwt_and_user_profile(client):
    resp = client.post("/api/v1/auth/login", json={"username": "superadmin", "password": DEMO_PASSWORD})
    assert resp.status_code == 200
    body = resp.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["refresh_token"]
    assert body["user"]["username"] == "superadmin"
    assert "Super Admin" in body["user"]["roles"]
