from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError

from app.models.loan import LoanApplication


def test_loan_application_rejects_invalid_customer_fk(db_session):
    bad = LoanApplication(
        application_number="LN-FK-TEST-1",
        customer_id=999999,
        branch_id=1,
        product_id=1,
        applicant_name="Bad FK",
        date_of_birth=date(1990, 1, 1),
        employment_type="Salaried",
        annual_income=Decimal("500000"),
        monthly_income=Decimal("40000"),
        requested_amount=Decimal("100000"),
        tenure_months=12,
        interest_rate=Decimal("10.0"),
        loan_purpose="FK test",
        application_date=date.today(),
    )
    db_session.add(bad)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()
