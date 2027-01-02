from app.core.security import hash_password
from app.models.auth import User


def test_forgot_and_reset_password_flow(client, db_session):
    user = User(
        username="reset_target",
        email="reset_target@aegisrisk.demo",
        full_name="Reset Target",
        hashed_password=hash_password("OldPass@2026"),
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()

    req = client.post("/api/v1/auth/forgot-password", json={"email": "reset_target@aegisrisk.demo"})
    assert req.status_code == 200
    reset_token = req.json()["reset_token_preview"]
    assert reset_token

    res = client.post("/api/v1/auth/reset-password", json={"token": reset_token, "new_password": "NewSecure@2026"})
    assert res.status_code == 200

    login_new = client.post("/api/v1/auth/login", json={"username": "reset_target", "password": "NewSecure@2026"})
    assert login_new.status_code == 200
# PR 017: Add password recovery functionality
