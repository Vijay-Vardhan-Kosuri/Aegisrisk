from app.core.security import hash_password
from app.models.auth import User


def test_inactive_user_cannot_login(client, db_session):
    user = User(
        username="inactive_banker",
        email="inactive@aegisrisk.demo",
        full_name="Inactive Banker",
        hashed_password=hash_password("ValidPass@2026"),
        is_active=False,
    )
    db_session.add(user)
    db_session.commit()

    resp = client.post("/api/v1/auth/login", json={"username": "inactive_banker", "password": "ValidPass@2026"})
    assert resp.status_code == 401
    assert "deactivated" in resp.json()["error"]["message"].lower()
