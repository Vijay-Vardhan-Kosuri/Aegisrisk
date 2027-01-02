"""Configurable financial fraud pattern identification and investigation workflow engine."""

import uuid
from datetime import datetime, timedelta, timezone
from typing import Dict, List, Optional

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.exceptions import BusinessRuleViolationError, ResourceNotFoundError
from app.models.customer import Customer
from app.models.fraud_portfolio import FraudAlert, FraudInvestigation
from app.models.loan import LoanApplication, LoanRepayment
from app.models.system import SystemSetting
from app.permissions.dependencies import AuthenticatedUser
from app.services.audit_service import log_audit_event

DEFAULT_FRAUD_RULES: Dict[str, float] = {
    "max_applications_30d": 3,
    "high_loan_to_annual_income_ratio": 5.0,
    "income_discrepancy_pct": 25.0,
    "max_failed_apps_90d": 2,
}


def get_fraud_rules_config(db: Session) -> Dict[str, float]:
    setting = db.scalar(select(SystemSetting).where(SystemSetting.key == "fraud_rules"))
    if setting and isinstance(setting.value_json, dict):
        merged = dict(DEFAULT_FRAUD_RULES)
        merged.update(setting.value_json)
        return merged
    return dict(DEFAULT_FRAUD_RULES)


def _create_alert_if_not_open(
    db: Session,
    *,
    customer_id: Optional[int],
    application_id: Optional[int],
    branch_id: Optional[int],
    rule_code: str,
    rule_name: str,
    severity: str,
    fraud_score: float,
    description: str,
    evidence: dict,
) -> Optional[FraudAlert]:
    existing = db.scalar(
        select(FraudAlert).where(
            FraudAlert.rule_code == rule_code,
            FraudAlert.customer_id == customer_id,
            FraudAlert.application_id == application_id,
            FraudAlert.status.in_(["New", "Under Investigation", "Escalated"]),
        )
    )
    if existing is not None:
        return None

    alert = FraudAlert(
        alert_code=f"FRD-{uuid.uuid4().hex[:8].upper()}",
        customer_id=customer_id,
        application_id=application_id,
        branch_id=branch_id,
        rule_code=rule_code,
        rule_name=rule_name,
        severity=severity,
        fraud_score=round(min(100.0, max(0.0, fraud_score)), 2),
        status="New",
        description=description,
        evidence=evidence,
        detected_at=datetime.now(timezone.utc),
    )
    db.add(alert)
    return alert


def run_fraud_detection_scan(
    db: Session,
    *,
    application_id: Optional[int] = None,
    customer_id: Optional[int] = None,
    current_user: Optional[AuthenticatedUser] = None,
) -> List[FraudAlert]:
    """Run all 8 configurable fraud pattern rules across target or all recent applications."""
    rules = get_fraud_rules_config(db)
    created_alerts: List[FraudAlert] = []
    now = datetime.now(timezone.utc)

    stmt = select(LoanApplication)
    if application_id is not None:
        stmt = stmt.where(LoanApplication.id == application_id)
    elif customer_id is not None:
        stmt = stmt.where(LoanApplication.customer_id == customer_id)

    applications = db.scalars(stmt).all()

    for app in applications:
        customer = db.get(Customer, app.customer_id)
        if customer is None:
            continue

        # 1. Repeated loan applications in 30 days
        cutoff_30d = now.date() - timedelta(days=30)
        recent_count = db.scalar(
            select(func.count(LoanApplication.id)).where(
                LoanApplication.customer_id == customer.id,
                LoanApplication.application_date >= cutoff_30d,
            )
        ) or 0
        if recent_count >= int(rules["max_applications_30d"]):
            a = _create_alert_if_not_open(
                db,
                customer_id=customer.id,
                application_id=app.id,
                branch_id=app.branch_id,
                rule_code="REPEATED_APPLICATIONS",
                rule_name="Repeated Loan Applications (30 Days)",
                severity="High",
                fraud_score=76.0,
                description=f"Customer submitted {recent_count} applications within 30 days.",
                evidence={"applications_30d": recent_count, "threshold": rules["max_applications_30d"]},
            )
            if a:
                created_alerts.append(a)

        # 2. Duplicate customer PAN / identity across distinct customer records
        if customer.pan_number:
            dup_pan_count = db.scalar(
                select(func.count(Customer.id)).where(
                    Customer.pan_number == customer.pan_number,
                    Customer.id != customer.id,
                )
            ) or 0
            if dup_pan_count > 0:
                a = _create_alert_if_not_open(
                    db,
                    customer_id=customer.id,
                    application_id=app.id,
                    branch_id=app.branch_id,
                    rule_code="DUPLICATE_CUSTOMER_INFO",
                    rule_name="Duplicate Tax/PAN Identifier",
                    severity="Critical",
                    fraud_score=92.0,
                    description="PAN identifier is associated with multiple customer profiles.",
                    evidence={"duplicate_profiles": dup_pan_count},
                )
                if a:
                    created_alerts.append(a)

        # 3. Shared contact information (phone or email across different customers)
        shared_contact_count = db.scalar(
            select(func.count(Customer.id)).where(
                Customer.id != customer.id,
                (Customer.phone == customer.phone) | (Customer.email == customer.email),
            )
        ) or 0
        if shared_contact_count > 0:
            a = _create_alert_if_not_open(
                db,
                customer_id=customer.id,
                application_id=app.id,
                branch_id=app.branch_id,
                rule_code="SHARED_CONTACT_INFO",
                rule_name="Shared Contact Information Across Customers",
                severity="High",
                fraud_score=78.0,
                description="Phone or email is shared with another distinct customer record.",
                evidence={"shared_customer_records": shared_contact_count},
            )
            if a:
                created_alerts.append(a)

        # 4. Inconsistent income information vs customer employment record
        if customer.employment and float(customer.employment.annual_income) > 0:
            profile_inc = float(customer.employment.annual_income)
            app_inc = float(app.annual_income)
            diff_pct = abs(app_inc - profile_inc) / profile_inc * 100.0
            if diff_pct >= float(rules["income_discrepancy_pct"]):
                a = _create_alert_if_not_open(
                    db,
                    customer_id=customer.id,
                    application_id=app.id,
                    branch_id=app.branch_id,
                    rule_code="INCONSISTENT_INCOME",
                    rule_name="Inconsistent Stated Annual Income",
                    severity="High",
                    fraud_score=74.0,
                    description=f"Application income deviates by {diff_pct:.1f}% from verified employment profile.",
                    evidence={
                        "application_annual_income": app_inc,
                        "profile_annual_income": profile_inc,
                        "discrepancy_pct": round(diff_pct, 2),
                    },
                )
                if a:
                    created_alerts.append(a)

        # 5. Unusual loan amount request relative to annual income
        income_ratio = float(app.requested_amount) / max(float(app.annual_income), 1.0)
        if income_ratio >= float(rules["high_loan_to_annual_income_ratio"]):
            a = _create_alert_if_not_open(
                db,
                customer_id=customer.id,
                application_id=app.id,
                branch_id=app.branch_id,
                rule_code="UNUSUAL_LOAN_AMOUNT",
                rule_name="Unusual Loan Amount to Income Ratio",
                severity="Medium",
                fraud_score=62.0,
                description=f"Requested loan is {income_ratio:.2f}x annual income.",
                evidence={"loan_to_income_ratio": round(income_ratio, 2)},
            )
            if a:
                created_alerts.append(a)

        # 6. Repeated failed/rejected applications in 90 days
        cutoff_90d = now.date() - timedelta(days=90)
        rejected_count = db.scalar(
            select(func.count(LoanApplication.id)).where(
                LoanApplication.customer_id == customer.id,
                LoanApplication.status == "Rejected",
                LoanApplication.application_date >= cutoff_90d,
            )
        ) or 0
        if rejected_count >= int(rules["max_failed_apps_90d"]):
            a = _create_alert_if_not_open(
                db,
                customer_id=customer.id,
                application_id=app.id,
                branch_id=app.branch_id,
                rule_code="REPEATED_FAILED_APPS",
                rule_name="Repeated Rejected Applications (90 Days)",
                severity="Medium",
                fraud_score=65.0,
                description=f"Customer has {rejected_count} rejected applications in the last 90 days.",
                evidence={"rejected_count_90d": rejected_count},
            )
            if a:
                created_alerts.append(a)

        # 7. Suspicious repayment pattern (multiple missed/overdue payments)
        missed_count = db.scalar(
            select(func.count(LoanRepayment.id)).where(
                LoanRepayment.application_id == app.id,
                LoanRepayment.payment_status.in_(["Missed", "Overdue"]),
            )
        ) or 0
        if missed_count >= 2:
            a = _create_alert_if_not_open(
                db,
                customer_id=customer.id,
                application_id=app.id,
                branch_id=app.branch_id,
                rule_code="SUSPICIOUS_REPAYMENT",
                rule_name="Suspicious / Repeated Missed Repayments",
                severity="High",
                fraud_score=71.0,
                description=f"Loan shows {missed_count} missed or overdue repayment entries.",
                evidence={"missed_or_overdue_count": missed_count},
            )
            if a:
                created_alerts.append(a)

    if current_user is not None:
        log_audit_event(
            db,
            action="FRAUD_SCAN_EXECUTED",
            resource_type="fraud_alert",
            resource_id=str(application_id or customer_id or "ALL"),
            user_id=current_user.id,
            username=current_user.username,
            metadata={"alerts_generated": len(created_alerts)},
        )

    db.commit()
    for a in created_alerts:
        db.refresh(a)
    return created_alerts


def assign_fraud_alert(
    db: Session,
    *,
    alert_id: int,
    investigator_id: int,
    notes: Optional[str],
    current_user: AuthenticatedUser,
) -> FraudAlert:
    alert = db.get(FraudAlert, alert_id)
    if alert is None:
        raise ResourceNotFoundError("Fraud alert not found")

    prev_status = alert.status
    alert.assigned_investigator_id = investigator_id
    if alert.status == "New":
        alert.status = "Under Investigation"

    db.add(
        FraudInvestigation(
            alert_id=alert.id,
            investigator_id=current_user.id,
            action="Assigned",
            previous_status=prev_status,
            new_status=alert.status,
            findings=notes or f"Assigned to investigator #{investigator_id}",
            action_timestamp=datetime.now(timezone.utc),
        )
    )
    log_audit_event(
        db,
        action="FRAUD_ALERT_ASSIGNED",
        resource_type="fraud_alert",
        resource_id=str(alert.id),
        user_id=current_user.id,
        username=current_user.username,
        metadata={"investigator_id": investigator_id},
    )
    db.commit()
    db.refresh(alert)
    return alert


def update_fraud_alert_status(
    db: Session,
    *,
    alert_id: int,
    new_status: str,
    findings: str,
    current_user: AuthenticatedUser,
) -> FraudAlert:
    alert = db.get(FraudAlert, alert_id)
    if alert is None:
        raise ResourceNotFoundError("Fraud alert not found")

    if new_status == "Escalated" and not current_user.has_permission("fraud_alerts:escalate"):
        raise BusinessRuleViolationError("Permission 'fraud_alerts:escalate' required to escalate")

    prev_status = alert.status
    alert.status = new_status
    if new_status in {"Confirmed", "False Positive", "Resolved"}:
        alert.resolved_at = datetime.now(timezone.utc)

    db.add(
        FraudInvestigation(
            alert_id=alert.id,
            investigator_id=current_user.id,
            action=f"Status Updated to {new_status}",
            previous_status=prev_status,
            new_status=new_status,
            findings=findings,
            action_timestamp=datetime.now(timezone.utc),
        )
    )
    log_audit_event(
        db,
        action="FRAUD_ALERT_STATUS_UPDATED",
        resource_type="fraud_alert",
        resource_id=str(alert.id),
        user_id=current_user.id,
        username=current_user.username,
        metadata={"from_status": prev_status, "to_status": new_status},
    )
    db.commit()
    db.refresh(alert)
    return alert
