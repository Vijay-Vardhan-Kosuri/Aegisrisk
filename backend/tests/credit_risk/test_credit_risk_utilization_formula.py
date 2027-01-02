from app.services.credit_risk_service import calculate_credit_utilization


def test_credit_utilization_formula_exact_calculation():
    assert calculate_credit_utilization(50000.0, 200000.0) == 25.0
    assert calculate_credit_utilization(150000.0, 200000.0) == 75.0
    assert calculate_credit_utilization(0.0, 0.0) == 0.0
# PR 052: Implement credit utilization calculations
