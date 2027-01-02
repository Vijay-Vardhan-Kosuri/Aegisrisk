def test_login_rejects_wrong_password(client):
    resp = client.post("/api/v1/auth/login", json={"username": "auditor", "password": "WrongPassword99!"})
    assert resp.status_code == 401
    assert resp.json()["error"]["code"] == "AUTHENTICATION_FAILED"


def test_login_rejects_unknown_user(client):
    resp = client.post("/api/v1/auth/login", json={"username": "nonexistent_user", "password": "Password123!"})
    assert resp.status_code == 401
