import pytest

from app.database.session import db_transaction
from app.models.auth import Branch


def test_db_transaction_rolls_back_on_exception(db_session):
    with pytest.raises(RuntimeError):
        with db_transaction(db_session):
            db_session.add(
                Branch(
                    code="TMP-RB",
                    name="Rollback Branch",
                    city="Pune",
                    state="Maharashtra",
                    ifsc_code="AEGS0009999",
                )
            )
            raise RuntimeError("Simulated failure")

    from sqlalchemy import select
    assert db_session.scalar(select(Branch).where(Branch.code == "TMP-RB")) is None
