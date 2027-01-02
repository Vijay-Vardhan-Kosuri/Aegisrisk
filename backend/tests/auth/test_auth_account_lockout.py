from app.core.config import settings
from app.core.security import hash_password
from app.models.auth import User


def test_account_locks_after_max_failed_attempts(client, db_session):
    user = User(
        username="locktest_user",
        email="locktest@aegisrisk.demo",
        full_name="Lock Test",
        hashed_password=hash_password("ValidPass@2026"),
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()

    for _ in range(settings.MAX_FAILED_LOGIN_ATTEMPTS):
        r = client.post("/api/v1/auth/login", json={"username": "locktest_user", "password": "WrongPassword"})
        assert r.status_code == 401

    locked_resp = client.post("/api/v1/auth/login", json={"username": "locktest_user", "password": "ValidPass@2026"})
    assert locked_resp.status_code == 401
    assert "locked" in locked_resp.json()["error"]["message"].lower()
