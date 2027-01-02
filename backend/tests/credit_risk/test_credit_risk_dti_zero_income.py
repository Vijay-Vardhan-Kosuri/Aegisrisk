import pytest

from app.core.exceptions import BusinessRuleViolationError
from app.services.credit_risk_service import calculate_dti


def test_dti_raises_on_zero_or_negative_income():
    with pytest.raises(BusinessRuleViolationError):
        calculate_dti(10000.0, 0.0)
    with pytest.raises(BusinessRuleViolationError):
        calculate_dti(10000.0, -5000.0)
