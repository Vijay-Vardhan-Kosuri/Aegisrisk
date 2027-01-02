"""Credit risk evaluation engine implementing DTI, utilization, and configurable thresholds."""

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import BusinessRuleViolationError, ResourceNotFoundError
from app.models.customer import CreditHistory, Customer
from app.models.loan import LoanApplication
from app.models.risk_ml import CreditRiskAssessment
from app.models.system import SystemSetting
from app.permissions.dependencies import AuthenticatedUser
from app.services.audit_service import log_audit_event

DEFAULT_RISK_THRESHOLDS: Dict[str, float] = {
    "low_risk_max_score": 30.0,
    "moderate_risk_max_score": 55.0,
    "high_risk_max_score": 78.0,
    "dti_warning_pct": 40.0,
    "dti_critical_pct": 55.0,
    "utilization_warning_pct": 50.0,
    "utilization_critical_pct": 75.0,
}


def get_risk_thresholds(db: Session) -> Dict[str, float]:
    """Fetch configurable risk thresholds from system_settings or defaults."""
    setting = db.scalar(
        select(SystemSetting).where(SystemSetting.key == "risk_thresholds")
    )
    if setting and isinstance(setting.value_json, dict):
        merged = dict(DEFAULT_RISK_THRESHOLDS)
        merged.update(setting.value_json)
        return merged
    return dict(DEFAULT_RISK_THRESHOLDS)


def calculate_dti(monthly_debt_obligations: float, gross_monthly_income: float) -> float:
    """DTI = (Monthly Debt Obligations / Gross Monthly Income) * 100."""
    if gross_monthly_income <= 0:
        raise BusinessRuleViolationError(
            "Gross monthly income must be greater than zero to calculate DTI"
        )
    return round((monthly_debt_obligations / gross_monthly_income) * 100.0, 2)


def calculate_credit_utilization(
    outstanding_credit: float, total_available_credit: float
) -> float:
    """Credit Utilization = (Outstanding Credit / Total Available Credit) * 100."""
    if total_available_credit <= 0:
        return 0.0 if outstanding_credit <= 0 else 100.0
    return round((outstanding_credit / total_available_credit) * 100.0, 2)


def _classify_risk_category(score: float, thresholds: Dict[str, float]) -> tuple[str, str]:
    if score <= thresholds["low_risk_max_score"]:
        return "Low Risk", "AA" if score <= 18 else "A"
    if score <= thresholds["moderate_risk_max_score"]:
        return "Moderate Risk", "BBB"
    if score <= thresholds["high_risk_max_score"]:
        return "High Risk", "BB"
    return "Very High Risk", "C"


def evaluate_credit_risk(
    db: Session,
    *,
    customer_id: int,
    application_id: Optional[int],
    current_user: AuthenticatedUser,
    analyst_notes: Optional[str] = None,
) -> CreditRiskAssessment:
    """Execute deterministic multi-factor credit risk assessment and persist snapshot."""
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise ResourceNotFoundError("Customer not found")

    application: Optional[LoanApplication] = None
    if application_id is not None:
        application = db.get(LoanApplication, application_id)
        if application is None or application.customer_id != customer_id:
            raise ResourceNotFoundError("Loan application not found for this customer")

    employment = customer.employment
    financial = customer.financial_profile
    if employment is None or financial is None:
        raise BusinessRuleViolationError(
            "Customer employment and financial profile must be completed before risk assessment"
        )

    monthly_income = float(employment.monthly_income) + float(employment.other_income_monthly)
    annual_income = float(employment.annual_income)
    monthly_debt = float(financial.monthly_debt_obligations)
    if application is not None:
        # Include proposed EMI estimate in stressed DTI evaluation
        r = float(application.interest_rate) / 1200.0
        n = application.tenure_months
        p = float(application.requested_amount)
        est_emi = (p * r * ((1 + r) ** n) / (((1 + r) ** n) - 1)) if r > 0 else (p / n)
        monthly_debt_with_loan = monthly_debt + est_emi
    else:
        est_emi = 0.0
        monthly_debt_with_loan = monthly_debt

    dti_ratio = calculate_dti(monthly_debt_with_loan, monthly_income)
    utilization_ratio = calculate_credit_utilization(
        float(financial.outstanding_credit),
        float(financial.total_available_credit),
    )

    histories = db.scalars(
        select(CreditHistory).where(CreditHistory.customer_id == customer_id)
    ).all()

    previous_defaults = sum(1 for h in histories if h.has_defaulted)
    late_payments_12m = sum(h.late_payments_12m for h in histories)
    avg_on_time_ratio = (
        sum(float(h.on_time_payment_ratio) for h in histories) / len(histories)
        if histories
        else 85.0
    )

    thresholds = get_risk_thresholds(db)
    factors: List[Dict[str, Any]] = []
    total_score = 0.0

    # 1. Debt-to-Income Ratio (weight 24)
    dti_impact = min(24.0, (dti_ratio / thresholds["dti_critical_pct"]) * 20.0)
    total_score += dti_impact
    factors.append({
        "factor": "Debt-to-Income Ratio (DTI)",
        "value": f"{dti_ratio:.2f}%",
        "weight": 24,
        "impact_score": round(dti_impact, 2),
        "status": "Critical" if dti_ratio >= thresholds["dti_critical_pct"] else ("Warning" if dti_ratio >= thresholds["dti_warning_pct"] else "Healthy"),
        "explanation": "Measures monthly debt obligations (including proposed EMI) relative to gross monthly income.",
    })

    # 2. Credit Utilization (weight 18)
    util_impact = min(18.0, (utilization_ratio / thresholds["utilization_critical_pct"]) * 15.0)
    total_score += util_impact
    factors.append({
        "factor": "Credit Utilization",
        "value": f"{utilization_ratio:.2f}%",
        "weight": 18,
        "impact_score": round(util_impact, 2),
        "status": "Critical" if utilization_ratio >= thresholds["utilization_critical_pct"] else ("Warning" if utilization_ratio >= thresholds["utilization_warning_pct"] else "Healthy"),
        "explanation": "Measures outstanding revolving/credit usage against total available credit limit.",
    })

    # 3. Payment History & Late Payments (weight 20)
    payment_penalty = max(0.0, (100.0 - avg_on_time_ratio) * 0.45) + min(10.0, late_payments_12m * 2.5)
    payment_impact = min(20.0, payment_penalty)
    total_score += payment_impact
    factors.append({
        "factor": "Payment History",
        "value": f"{avg_on_time_ratio:.1f}% on-time ({late_payments_12m} late in 12m)",
        "weight": 20,
        "impact_score": round(payment_impact, 2),
        "status": "Critical" if payment_impact >= 12 else ("Warning" if payment_impact >= 6 else "Healthy"),
        "explanation": "Evaluates historical on-time repayment consistency and recent delinquencies.",
    })

    # 4. Previous Defaults (weight 16)
    default_impact = min(16.0, previous_defaults * 8.0)
    total_score += default_impact
    factors.append({
        "factor": "Previous Defaults",
        "value": previous_defaults,
        "weight": 16,
        "impact_score": round(default_impact, 2),
        "status": "Critical" if previous_defaults > 0 else "Healthy",
        "explanation": "Historical default events significantly elevate borrower credit risk.",
    })

    # 5. Employment Stability & Income (weight 12)
    emp_months = employment.employment_duration_months
    emp_impact = 10.0 if emp_months < 6 else (6.0 if emp_months < 24 else 2.0)
    if annual_income < 300000:
        emp_impact += 2.0
    total_score += emp_impact
    factors.append({
        "factor": "Employment Stability & Income",
        "value": f"{emp_months} months ({employment.employment_type})",
        "weight": 12,
        "impact_score": round(emp_impact, 2),
        "status": "Warning" if emp_months < 12 else "Healthy",
        "explanation": "Longer tenure and verified income reduce income interruption risk.",
    })

    # 6. Loan Exposure vs Annual Income (weight 10)
    loan_amount = float(application.requested_amount) if application else float(financial.existing_liabilities)
    loan_to_income = loan_amount / max(annual_income, 1.0)
    exposure_impact = min(10.0, loan_to_income * 2.5)
    total_score += exposure_impact
    factors.append({
        "factor": "Loan Exposure to Income",
        "value": f"{loan_to_income:.2f}x annual income",
        "weight": 10,
        "impact_score": round(exposure_impact, 2),
        "status": "Critical" if loan_to_income > 3.5 else ("Warning" if loan_to_income > 2.0 else "Healthy"),
        "explanation": "Evaluates requested/existing loan principal relative to annual earning capacity.",
    })

    final_score = round(min(100.0, max(0.0, total_score)), 2)
    risk_category, grade = _classify_risk_category(final_score, thresholds)

    inputs_snapshot = {
        "customer_id": customer_id,
        "application_id": application_id,
        "monthly_income": monthly_income,
        "annual_income": annual_income,
        "existing_monthly_debt": monthly_debt,
        "estimated_proposed_emi": round(est_emi, 2),
        "outstanding_credit": float(financial.outstanding_credit),
        "total_available_credit": float(financial.total_available_credit),
        "employment_duration_months": emp_months,
        "previous_defaults": previous_defaults,
        "late_payments_12m": late_payments_12m,
        "avg_on_time_payment_ratio": round(avg_on_time_ratio, 2),
        "requested_loan_amount": loan_amount,
        "loan_tenure_months": application.tenure_months if application else None,
    }

    assessment = CreditRiskAssessment(
        application_id=application_id,
        customer_id=customer_id,
        assessed_by_user_id=current_user.id,
        assessed_at=datetime.now(timezone.utc),
        dti_ratio=Decimal(str(dti_ratio)),
        credit_utilization_ratio=Decimal(str(utilization_ratio)),
        risk_score=Decimal(str(final_score)),
        risk_category=risk_category,
        creditworthiness_grade=grade,
        engine_version="risk-engine-v1.0",
        inputs_snapshot=inputs_snapshot,
        factor_breakdown=factors,
        thresholds_snapshot=thresholds,
        analyst_notes=analyst_notes,
    )
    db.add(assessment)

    customer.risk_classification = risk_category

    log_audit_event(
        db,
        action="CREDIT_RISK_ASSESSED",
        resource_type="credit_risk_assessment",
        resource_id=str(customer_id),
        user_id=current_user.id,
        username=current_user.username,
        metadata={
            "application_id": application_id,
            "risk_score": final_score,
            "risk_category": risk_category,
            "dti_ratio": dti_ratio,
        },
    )
    db.commit()
    db.refresh(assessment)
    return assessment
# PR 054: Implement borrower risk scoring engine
