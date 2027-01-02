from datetime import timedelta

import pytest

from app.core.exceptions import AuthenticationError
from app.core.security import create_access_token, decode_token


def test_expired_jwt_is_rejected():
    expired = create_access_token("1", ["Auditor"], expires_delta=timedelta(seconds=-5))
    with pytest.raises(AuthenticationError):
        decode_token(expired, expected_type="access")


def test_refresh_token_cannot_be_used_as_access_token(client):
    from app.database.seed import DEMO_PASSWORD
    ref = client.post("/api/v1/auth/login", json={"username": "auditor", "password": DEMO_PASSWORD}).json()["refresh_token"]
    resp = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {ref}"})
    assert resp.status_code == 401
