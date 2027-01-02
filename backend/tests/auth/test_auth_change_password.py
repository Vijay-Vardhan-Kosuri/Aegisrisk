from app.core.security import hash_password
from app.models.auth import User


def test_authenticated_user_can_change_password(client, db_session):
    user = User(
        username="changepw_user",
        email="changepw@aegisrisk.demo",
        full_name="Change PW",
        hashed_password=hash_password("Initial@2026"),
        is_active=True,
    )
    db_session.add(user)
    db_session.commit()

    tok = client.post("/api/v1/auth/login", json={"username": "changepw_user", "password": "Initial@2026"}).json()["access_token"]
    resp = client.post(
        "/api/v1/auth/change-password",
        headers={"Authorization": f"Bearer {tok}"},
        json={"current_password": "Initial@2026", "new_password": "Rotated@2026"},
    )
    assert resp.status_code == 200

    relogin = client.post("/api/v1/auth/login", json={"username": "changepw_user", "password": "Rotated@2026"})
    assert relogin.status_code == 200
