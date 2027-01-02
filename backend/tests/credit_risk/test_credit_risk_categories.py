from app.services.credit_risk_service import DEFAULT_RISK_THRESHOLDS, _classify_risk_category


def test_risk_category_classification_thresholds():
    assert _classify_risk_category(15.0, DEFAULT_RISK_THRESHOLDS)[0] == "Low Risk"
    assert _classify_risk_category(42.0, DEFAULT_RISK_THRESHOLDS)[0] == "Moderate Risk"
    assert _classify_risk_category(65.0, DEFAULT_RISK_THRESHOLDS)[0] == "High Risk"
    assert _classify_risk_category(88.0, DEFAULT_RISK_THRESHOLDS)[0] == "Very High Risk"
# PR 055: Configure credit risk classification
