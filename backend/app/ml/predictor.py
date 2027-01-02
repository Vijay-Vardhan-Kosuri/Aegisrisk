"""Persisted ML model inference service for loan default probability prediction."""

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import joblib
import pandas as pd
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import BusinessRuleViolationError, ResourceNotFoundError
from app.ml.features import ALL_MODEL_FEATURES, build_application_feature_dict
from app.models.customer import CreditHistory, Customer
from app.models.loan import LoanApplication
from app.models.risk_ml import DefaultPrediction, MLModel
from app.services.audit_service import log_audit_event

PREDICTION_DISCLAIMER = (
    "Probabilistic ML estimate generated from historical patterns; "
    "not a guaranteed outcome and must not be used for automated approval."
)


def _classify_default_probability(prob: float) -> tuple[str, str]:
    if prob < 0.20:
        return "Low Default Risk", "Low Risk"
    if prob < 0.45:
        return "Moderate Default Risk", "Moderate Risk"
    if prob < 0.70:
        return "High Default Risk", "High Risk"
    return "Severe Default Risk", "Very High Risk"


def predict_default_for_application(
    db: Session,
    *,
    application_id: int,
    model_version: Optional[str] = None,
    predicted_by_user_id: Optional[int] = None,
    predicted_by_username: Optional[str] = None,
) -> DefaultPrediction:
    """Load persisted Scikit-learn model and generate a loan default prediction."""
    application = db.get(LoanApplication, application_id)
    if application is None:
        raise ResourceNotFoundError("Loan application not found")

    customer = db.get(Customer, application.customer_id)
    if customer is None:
        raise ResourceNotFoundError("Customer not found")

    if model_version:
        ml_model = db.scalar(select(MLModel).where(MLModel.version == model_version))
    else:
        ml_model = db.scalar(
            select(MLModel).where(MLModel.is_active.is_(True)).order_by(MLModel.id.desc())
        )
    if ml_model is None:
        raise BusinessRuleViolationError(
            "No active ML default prediction model is registered. Train or activate a model first."
        )

    artifact = Path(ml_model.artifact_path)
    if not artifact.exists():
        raise BusinessRuleViolationError(
            f"ML model artifact file missing on disk for version {ml_model.version}"
        )

    pipeline = joblib.load(artifact)

    histories = db.scalars(
        select(CreditHistory).where(CreditHistory.customer_id == customer.id)
    ).all()
    prev_defaults = sum(1 for h in histories if h.has_defaulted)
    late_12m = sum(h.late_payments_12m for h in histories)
    on_time_ratio = (
        sum(float(h.on_time_payment_ratio) for h in histories) / len(histories)
        if histories
        else 92.0
    )

    outstanding_credit = (
        float(customer.financial_profile.outstanding_credit)
        if customer.financial_profile
        else 0.0
    )
    total_credit = (
        float(customer.financial_profile.total_available_credit)
        if customer.financial_profile
        else 100000.0
    )

    feature_dict = build_application_feature_dict(
        date_of_birth=application.date_of_birth,
        annual_income=float(application.annual_income),
        monthly_income=float(application.monthly_income),
        loan_amount=float(application.requested_amount),
        tenure_months=application.tenure_months,
        interest_rate=float(application.interest_rate),
        existing_liabilities=float(application.existing_liabilities),
        existing_credit_obligations=float(application.existing_credit_obligations),
        employment_duration_months=application.employment_duration_months,
        employment_type=application.employment_type,
        outstanding_credit=outstanding_credit,
        total_available_credit=total_credit,
        previous_defaults=prev_defaults,
        late_payments_12m=late_12m,
        on_time_payment_ratio=on_time_ratio,
        internal_credit_score=customer.internal_credit_score,
    )

    X_df = pd.DataFrame([feature_dict])[ALL_MODEL_FEATURES]
    prob = float(pipeline.predict_proba(X_df)[0][1])
    prob = round(min(max(prob, 0.0), 1.0), 4)
    predicted_default = prob >= settings.ML_DEFAULT_THRESHOLD
    pred_category, risk_class = _classify_default_probability(prob)

    # Extract top contributing factors from model metrics + application feature values
    top_factors: List[Dict[str, Any]] = []
    if ml_model.metrics:
        for item in ml_model.metrics[0].feature_importances[:6]:
            fname = item["feature"].replace("cat__employment_type_", "employment_type:")
            val = feature_dict.get(item["feature"], feature_dict.get("employment_type"))
            top_factors.append(
                {
                    "feature": fname,
                    "importance": item["importance"],
                    "applicant_value": val,
                }
            )

    prediction = DefaultPrediction(
        application_id=application.id,
        customer_id=customer.id,
        model_id=ml_model.id,
        model_version=ml_model.version,
        default_probability=prob,
        predicted_default=predicted_default,
        predicted_category=pred_category,
        risk_classification=risk_class,
        top_contributing_features=top_factors,
        input_features=feature_dict,
        disclaimer=PREDICTION_DISCLAIMER,
        predicted_by_user_id=predicted_by_user_id,
        predicted_at=datetime.now(timezone.utc),
    )
    db.add(prediction)

    log_audit_event(
        db,
        action="DEFAULT_PREDICTION_GENERATED",
        resource_type="loan_application",
        resource_id=str(application.id),
        user_id=predicted_by_user_id,
        username=predicted_by_username,
        metadata={
            "model_version": ml_model.version,
            "default_probability": prob,
            "predicted_category": pred_category,
        },
    )
    db.commit()
    db.refresh(prediction)
    return prediction
