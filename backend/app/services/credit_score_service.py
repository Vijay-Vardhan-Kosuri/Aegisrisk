"""Internal analytical credit score calculation and history tracking service."""

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ResourceNotFoundError
from app.models.customer import CreditHistory, CreditScoreHistory, Customer
from app.services.audit_service import log_audit_event
from app.services.credit_risk_service import calculate_credit_utilization, calculate_dti

INTERNAL_SCORE_DISCLAIMER = (
    "Internal analytical credit score for demonstration only. "
    "Does not represent or reproduce official CIBIL, Experian, Equifax, or CRIF bureau scores."
)


def classify_score_band(score: int) -> str:
    if score >= 780:
        return "Excellent"
    if score >= 700:
        return "Good"
    if score >= 620:
        return "Fair"
    return "Poor"


def recalculate_internal_credit_score(
    db: Session,
    *,
    customer_id: int,
    reason: str = "Periodic analytical recalculation",
    recorded_by_user_id: Optional[int] = None,
    recorded_by_username: Optional[str] = None,
) -> CreditScoreHistory:
    """Compute internal analytical credit score (300-900) and append history record."""
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise ResourceNotFoundError("Customer not found")

    histories = db.scalars(
        select(CreditHistory).where(CreditHistory.customer_id == customer_id)
    ).all()

    base_score = 720

    # Payment history contribution
    if histories:
        avg_on_time = sum(float(h.on_time_payment_ratio) for h in histories) / len(histories)
        late_12m = sum(h.late_payments_12m for h in histories)
        defaults = sum(1 for h in histories if h.has_defaulted)
        base_score += int((avg_on_time - 85.0) * 2.0)
        base_score -= late_12m * 18
        base_score -= defaults * 110

    # Utilization & DTI contribution
    if customer.financial_profile and customer.employment:
        monthly_inc = float(customer.employment.monthly_income)
        if monthly_inc > 0:
            dti = calculate_dti(
                float(customer.financial_profile.monthly_debt_obligations),
                monthly_inc,
            )
            if dti > 50:
                base_score -= 55
            elif dti > 35:
                base_score -= 20
            else:
                base_score += 20

        util = calculate_credit_utilization(
            float(customer.financial_profile.outstanding_credit),
            float(customer.financial_profile.total_available_credit),
        )
        if util > 75:
            base_score -= 50
        elif util > 45:
            base_score -= 20
        elif util < 25:
            base_score += 25

        if customer.employment.employment_duration_months >= 36:
            base_score += 25
        elif customer.employment.employment_duration_months < 6:
            base_score -= 20

    final_score = max(300, min(900, base_score))
    previous_score = customer.internal_credit_score
    band = classify_score_band(final_score)

    customer.internal_credit_score = final_score
    if final_score >= 760:
        customer.risk_classification = "Low Risk"
    elif final_score >= 660:
        customer.risk_classification = "Moderate Risk"
    elif final_score >= 560:
        customer.risk_classification = "High Risk"
    else:
        customer.risk_classification = "Very High Risk"

    entry = CreditScoreHistory(
        customer_id=customer_id,
        internal_score=final_score,
        previous_score=previous_score,
        score_band=band,
        change_reason=reason,
        disclaimer=INTERNAL_SCORE_DISCLAIMER,
        recorded_at=datetime.now(timezone.utc),
        recorded_by=recorded_by_user_id,
    )
    db.add(entry)

    log_audit_event(
        db,
        action="CREDIT_SCORE_RECALCULATED",
        resource_type="customer",
        resource_id=str(customer_id),
        user_id=recorded_by_user_id,
        username=recorded_by_username,
        metadata={
            "previous_score": previous_score,
            "new_score": final_score,
            "score_band": band,
        },
    )
    db.commit()
    db.refresh(entry)
    return entry
# PR 071: Implement internal customer credit scoring
