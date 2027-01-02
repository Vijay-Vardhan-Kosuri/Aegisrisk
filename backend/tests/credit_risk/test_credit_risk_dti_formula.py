from app.services.credit_risk_service import calculate_dti


def test_dti_formula_exact_calculation():
    assert calculate_dti(25000.0, 100000.0) == 25.0
    assert calculate_dti(45000.0, 90000.0) == 50.0
    assert calculate_dti(0.0, 80000.0) == 0.0
# PR 051: Implement debt-to-income ratio calculations
