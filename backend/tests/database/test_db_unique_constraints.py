import pytest
from sqlalchemy.exc import IntegrityError

from app.core.security import hash_password
from app.models.auth import User


def test_duplicate_username_raises_integrity_error(db_session):
    u = User(
        username="superadmin",
        email="unique_check@aegisrisk.demo",
        full_name="Dup Check",
        hashed_password=hash_password("Test@2026"),
    )
    db_session.add(u)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()
