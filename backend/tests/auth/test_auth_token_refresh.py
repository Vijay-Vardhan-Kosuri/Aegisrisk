from app.database.seed import DEMO_PASSWORD


def test_refresh_token_issues_new_pair_and_rotates(client):
    login_resp = client.post("/api/v1/auth/login", json={"username": "executive", "password": DEMO_PASSWORD})
    refresh_tok = login_resp.json()["refresh_token"]

    ref_resp = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_tok})
    assert ref_resp.status_code == 200
    assert ref_resp.json()["access_token"]
    assert ref_resp.json()["refresh_token"] != refresh_tok

    # Reusing rotated refresh token must fail
    reuse_resp = client.post("/api/v1/auth/refresh", json={"refresh_token": refresh_tok})
    assert reuse_resp.status_code == 401
