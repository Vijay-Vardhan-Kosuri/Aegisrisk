from datetime import date

from app.ml.features import ALL_MODEL_FEATURES, build_application_feature_dict


def test_build_application_feature_dict_contains_all_features():
    feats = build_application_feature_dict(
        date_of_birth=date(1990, 5, 10),
        annual_income=1200000,
        monthly_income=100000,
        loan_amount=500000,
        tenure_months=36,
        interest_rate=11.5,
        existing_liabilities=200000,
        existing_credit_obligations=25000,
        employment_duration_months=48,
        employment_type="Salaried",
        outstanding_credit=50000,
        total_available_credit=200000,
        previous_defaults=0,
        late_payments_12m=0,
        on_time_payment_ratio=100.0,
        internal_credit_score=760,
    )
    assert set(feats.keys()) == set(ALL_MODEL_FEATURES)
    assert feats["dti_ratio"] == 25.0
    assert feats["credit_utilization_ratio"] == 25.0
