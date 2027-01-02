from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError

from app.models.loan import LoanBalance


def test_negative_outstanding_principal_blocked(db_session):
    bal = LoanBalance(
        application_id=1,
        disbursed_principal=Decimal("10000.00"),
        repaid_principal=Decimal("0.00"),
        outstanding_principal=Decimal("-500.00"),
    )
    db_session.add(bal)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()
