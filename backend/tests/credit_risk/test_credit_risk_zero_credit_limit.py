from app.services.credit_risk_service import calculate_credit_utilization


def test_utilization_handles_zero_available_credit_with_balance():
    assert calculate_credit_utilization(15000.0, 0.0) == 100.0
