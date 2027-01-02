"""Loan application workflow state machine, approvals, disbursements, and repayments."""

import uuid
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Dict, Optional, Set

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import (
    BusinessRuleViolationError,
    ResourceNotFoundError,
)
from app.models.loan import (
    LoanApplication,
    LoanApplicationNote,
    LoanApproval,
    LoanAssignment,
    LoanBalance,
    LoanDisbursement,
    LoanProduct,
    LoanRepayment,
    LoanStatusHistory,
)
from app.permissions.dependencies import AuthenticatedUser, prevent_self_approval
from app.schemas.loan import (
    LoanApplicationCreate,
    LoanApplicationUpdate,
    LoanDecisionRequest,
    LoanDisbursementRequest,
    LoanRepaymentRequest,
)
from app.services.audit_service import log_audit_event

VALID_STATUS_TRANSITIONS: Dict[str, Set[str]] = {
    "Draft": {"Submitted"},
    "Submitted": {"Under Review", "Documents Required"},
    "Documents Required": {"Submitted", "Under Review"},
    "Under Review": {"Risk Assessment", "Documents Required"},
    "Risk Assessment": {"Documents Required", "Under Review"},
    "Approved": {"Closed"},
    "Rejected": {"Closed"},
    "Disbursed": {"Closed"},
    "Closed": set(),
}

EDITABLE_STATUSES: Set[str] = {"Draft", "Documents Required", "Submitted"}


def _record_status_history(
    db: Session,
    *,
    application_id: int,
    from_status: Optional[str],
    to_status: str,
    user_id: Optional[int],
    reason: Optional[str] = None,
) -> None:
    db.add(
        LoanStatusHistory(
            application_id=application_id,
            from_status=from_status,
            to_status=to_status,
            changed_by_user_id=user_id,
            reason=reason,
            changed_at=datetime.now(timezone.utc),
        )
    )


def create_loan_application(
    db: Session,
    *,
    payload: LoanApplicationCreate,
    current_user: AuthenticatedUser,
    branch_id: int,
) -> LoanApplication:
    """Create a new loan application in Draft or Submitted state."""
    product = db.get(LoanProduct, payload.product_id)
    if product is None or not product.is_active:
        raise ResourceNotFoundError("Selected loan product not found or inactive")

    if payload.requested_amount < product.min_amount or payload.requested_amount > product.max_amount:
        raise BusinessRuleViolationError(
            f"Requested amount must be between {product.min_amount} and {product.max_amount} for {product.name}"
        )
    if payload.tenure_months < product.min_tenure_months or payload.tenure_months > product.max_tenure_months:
        raise BusinessRuleViolationError(
            f"Tenure must be between {product.min_tenure_months} and {product.max_tenure_months} months for {product.name}"
        )

    initial_status = "Submitted" if payload.submit_immediately else "Draft"
    now = datetime.now(timezone.utc)
    app_num = f"LN-{now.strftime('%Y%m')}-{uuid.uuid4().hex[:6].upper()}"

    application = LoanApplication(
        application_number=app_num,
        customer_id=payload.customer_id,
        branch_id=branch_id,
        product_id=payload.product_id,
        applicant_name=payload.applicant_name.strip(),
        date_of_birth=payload.date_of_birth,
        employment_type=payload.employment_type,
        annual_income=payload.annual_income,
        monthly_income=payload.monthly_income,
        existing_liabilities=payload.existing_liabilities,
        existing_credit_obligations=payload.existing_credit_obligations,
        employment_duration_months=payload.employment_duration_months,
        requested_amount=payload.requested_amount,
        tenure_months=payload.tenure_months,
        interest_rate=payload.interest_rate,
        loan_purpose=payload.loan_purpose.strip(),
        application_date=payload.application_date or date.today(),
        status=initial_status,
        assigned_officer_id=current_user.id,
        created_by=current_user.id,
        submitted_at=now if payload.submit_immediately else None,
    )
    db.add(application)
    db.flush()

    _record_status_history(
        db,
        application_id=application.id,
        from_status=None,
        to_status=initial_status,
        user_id=current_user.id,
        reason="Application registered",
    )

    log_audit_event(
        db,
        action="LOAN_APPLICATION_CREATED",
        resource_type="loan_application",
        resource_id=str(application.id),
        user_id=current_user.id,
        username=current_user.username,
        metadata={
            "application_number": app_num,
            "customer_id": payload.customer_id,
            "requested_amount": str(payload.requested_amount),
            "status": initial_status,
        },
    )
    db.commit()
    db.refresh(application)
    return application


def update_loan_application(
    db: Session,
    *,
    application: LoanApplication,
    payload: LoanApplicationUpdate,
    current_user: AuthenticatedUser,
) -> LoanApplication:
    """Update editable fields of a loan application with audit trail."""
    if application.status not in EDITABLE_STATUSES:
        raise BusinessRuleViolationError(
            f"Cannot modify application in '{application.status}' status"
        )

    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        return application

    for field, value in changes.items():
        setattr(application, field, value)

    log_audit_event(
        db,
        action="LOAN_APPLICATION_UPDATED",
        resource_type="loan_application",
        resource_id=str(application.id),
        user_id=current_user.id,
        username=current_user.username,
        metadata={"updated_fields": list(changes.keys())},
    )
    db.commit()
    db.refresh(application)
    return application


def transition_loan_status(
    db: Session,
    *,
    application: LoanApplication,
    target_status: str,
    current_user: AuthenticatedUser,
    reason: Optional[str] = None,
) -> LoanApplication:
    """Enforce workflow state machine transitions."""
    if target_status in {"Approved", "Rejected"}:
        raise BusinessRuleViolationError(
            "Approvals and rejections must be recorded via the formal decision endpoint."
        )
    if target_status == "Disbursed":
        raise BusinessRuleViolationError(
            "Disbursement must be recorded via the formal disbursement endpoint."
        )

    allowed = VALID_STATUS_TRANSITIONS.get(application.status, set())
    if target_status not in allowed:
        raise BusinessRuleViolationError(
            f"Invalid status transition from '{application.status}' to '{target_status}'"
        )

    previous_status = application.status
    application.status = target_status
    if target_status == "Submitted" and application.submitted_at is None:
        application.submitted_at = datetime.now(timezone.utc)

    _record_status_history(
        db,
        application_id=application.id,
        from_status=previous_status,
        to_status=target_status,
        user_id=current_user.id,
        reason=reason,
    )

    log_audit_event(
        db,
        action="LOAN_STATUS_CHANGED",
        resource_type="loan_application",
        resource_id=str(application.id),
        user_id=current_user.id,
        username=current_user.username,
        metadata={
            "from_status": previous_status,
            "to_status": target_status,
            "reason": reason,
        },
    )
    db.commit()
    db.refresh(application)
    return application


def assign_loan_application(
    db: Session,
    *,
    application: LoanApplication,
    assigned_to_user_id: int,
    role_context: str,
    notes: Optional[str],
    current_user: AuthenticatedUser,
) -> LoanAssignment:
    """Assign a loan application to a loan officer or analyst."""
    existing_active = db.scalars(
        select(LoanAssignment).where(
            LoanAssignment.application_id == application.id,
            LoanAssignment.is_active.is_(True),
        )
    ).all()
    for item in existing_active:
        item.is_active = False

    assignment = LoanAssignment(
        application_id=application.id,
        assigned_to_user_id=assigned_to_user_id,
        assigned_by_user_id=current_user.id,
        role_context=role_context,
        is_active=True,
        notes=notes,
    )
    application.assigned_officer_id = assigned_to_user_id
    db.add(assignment)

    log_audit_event(
        db,
        action="LOAN_APPLICATION_ASSIGNED",
        resource_type="loan_application",
        resource_id=str(application.id),
        user_id=current_user.id,
        username=current_user.username,
        metadata={"assigned_to_user_id": assigned_to_user_id, "role_context": role_context},
    )
    db.commit()
    db.refresh(assignment)
    return assignment


def record_loan_decision(
    db: Session,
    *,
    application: LoanApplication,
    payload: LoanDecisionRequest,
    current_user: AuthenticatedUser,
) -> LoanApproval:
    """Record a formal approval or rejection decision with segregation-of-duties enforcement."""
    if application.status not in {"Under Review", "Risk Assessment"}:
        raise BusinessRuleViolationError(
            f"Application must be in 'Under Review' or 'Risk Assessment' to record a decision (current: '{application.status}')"
        )

    prevent_self_approval(current_user, application)

    now = datetime.now(timezone.utc)
    previous_status = application.status
    approved_amount = (
        payload.approved_amount or application.requested_amount
        if payload.decision == "Approved"
        else None
    )

    approval = LoanApproval(
        application_id=application.id,
        decision=payload.decision,
        approved_amount=approved_amount,
        approved_interest_rate=payload.approved_interest_rate or application.interest_rate,
        approved_tenure_months=payload.approved_tenure_months or application.tenure_months,
        decided_by_user_id=current_user.id,
        decision_timestamp=now,
        rationale=payload.rationale,
        conditions=payload.conditions,
    )
    db.add(approval)

    application.status = payload.decision
    application.approved_amount = approved_amount
    application.decided_at = now
    application.decided_by = current_user.id
    application.decision_reason = payload.rationale

    _record_status_history(
        db,
        application_id=application.id,
        from_status=previous_status,
        to_status=payload.decision,
        user_id=current_user.id,
        reason=payload.rationale,
    )

    log_audit_event(
        db,
        action=f"LOAN_DECISION_{payload.decision.upper()}",
        resource_type="loan_application",
        resource_id=str(application.id),
        user_id=current_user.id,
        username=current_user.username,
        metadata={
            "decision": payload.decision,
            "approved_amount": str(approved_amount) if approved_amount else None,
        },
    )
    db.commit()
    db.refresh(approval)
    return approval


def disburse_loan(
    db: Session,
    *,
    application: LoanApplication,
    payload: LoanDisbursementRequest,
    current_user: AuthenticatedUser,
) -> LoanDisbursement:
    """Disburse an approved loan and initialize its reconciled LoanBalance."""
    if application.status != "Approved":
        raise BusinessRuleViolationError(
            f"Only 'Approved' applications can be disbursed (current: '{application.status}')"
        )

    amount = payload.disbursed_amount or application.approved_amount or application.requested_amount
    if application.approved_amount and amount > application.approved_amount:
        raise BusinessRuleViolationError(
            "Disbursed amount cannot exceed approved amount"
        )

    disbursement = LoanDisbursement(
        application_id=application.id,
        disbursement_reference=f"DISB-{uuid.uuid4().hex[:10].upper()}",
        disbursed_amount=amount,
        disbursement_date=payload.disbursement_date or date.today(),
        payment_mode=payload.payment_mode,
        destination_account_last4=payload.destination_account_last4[-4:],
        disbursed_by_user_id=current_user.id,
        status="Completed",
    )
    db.add(disbursement)

    balance = LoanBalance(
        application_id=application.id,
        disbursed_principal=amount,
        repaid_principal=Decimal("0.00"),
        outstanding_principal=amount,
        interest_collected=Decimal("0.00"),
        overdue_amount=Decimal("0.00"),
        days_past_due=0,
        is_npa=False,
        is_defaulted=False,
    )
    db.add(balance)

    application.status = "Disbursed"
    _record_status_history(
        db,
        application_id=application.id,
        from_status="Approved",
        to_status="Disbursed",
        user_id=current_user.id,
        reason=f"Disbursed {amount} via {payload.payment_mode}",
    )

    log_audit_event(
        db,
        action="LOAN_DISBURSED",
        resource_type="loan_application",
        resource_id=str(application.id),
        user_id=current_user.id,
        username=current_user.username,
        metadata={
            "disbursement_reference": disbursement.disbursement_reference,
            "disbursed_amount": str(amount),
        },
    )
    db.commit()
    db.refresh(disbursement)
    return disbursement


def record_repayment(
    db: Session,
    *,
    application: LoanApplication,
    payload: LoanRepaymentRequest,
    current_user: AuthenticatedUser,
) -> LoanRepayment:
    """Record a loan repayment and update LoanBalance atomically."""
    if application.status != "Disbursed":
        raise BusinessRuleViolationError(
            "Repayments can only be recorded for 'Disbursed' loans"
        )

    balance = db.scalar(
        select(LoanBalance).where(LoanBalance.application_id == application.id)
    )
    if balance is None:
        raise BusinessRuleViolationError("Loan balance record not initialized")

    if payload.principal_paid > balance.outstanding_principal:
        raise BusinessRuleViolationError(
            "Principal paid cannot exceed current outstanding principal"
        )

    total_amount = payload.principal_paid + payload.interest_paid + payload.penalty_paid
    if total_amount <= Decimal("0.00"):
        raise BusinessRuleViolationError("Total repayment amount must be positive")

    existing_count = len(application.repayments)
    installment_no = payload.installment_number or (existing_count + 1)

    repayment = LoanRepayment(
        application_id=application.id,
        installment_number=installment_no,
        due_date=payload.due_date or date.today(),
        payment_date=payload.payment_date or date.today(),
        principal_paid=payload.principal_paid,
        interest_paid=payload.interest_paid,
        penalty_paid=payload.penalty_paid,
        total_amount=total_amount,
        payment_status=payload.payment_status,
        days_past_due=payload.days_past_due,
        payment_reference=f"PAY-{uuid.uuid4().hex[:10].upper()}",
        recorded_by=current_user.id,
    )
    db.add(repayment)

    balance.repaid_principal += payload.principal_paid
    balance.outstanding_principal -= payload.principal_paid
    balance.interest_collected += payload.interest_paid
    balance.days_past_due = payload.days_past_due
    balance.is_npa = payload.days_past_due >= 90
    balance.is_defaulted = payload.days_past_due >= 180 or payload.payment_status == "Missed"
    balance.last_payment_date = repayment.payment_date
    if payload.payment_status in {"Overdue", "Missed"}:
        balance.overdue_amount += total_amount
    elif balance.overdue_amount > Decimal("0.00"):
        balance.overdue_amount = max(Decimal("0.00"), balance.overdue_amount - total_amount)

    if balance.outstanding_principal == Decimal("0.00"):
        application.status = "Closed"
        _record_status_history(
            db,
            application_id=application.id,
            from_status="Disbursed",
            to_status="Closed",
            user_id=current_user.id,
            reason="Full principal repaid",
        )

    log_audit_event(
        db,
        action="LOAN_REPAYMENT_RECORDED",
        resource_type="loan_application",
        resource_id=str(application.id),
        user_id=current_user.id,
        username=current_user.username,
        metadata={
            "payment_reference": repayment.payment_reference,
            "principal_paid": str(payload.principal_paid),
            "outstanding_principal": str(balance.outstanding_principal),
        },
    )
    db.commit()
    db.refresh(repayment)
    return repayment


def add_application_note(
    db: Session,
    *,
    application: LoanApplication,
    note_type: str,
    content: str,
    current_user: AuthenticatedUser,
) -> LoanApplicationNote:
    note = LoanApplicationNote(
        application_id=application.id,
        author_user_id=current_user.id,
        note_type=note_type,
        content=content.strip(),
    )
    db.add(note)
    log_audit_event(
        db,
        action="LOAN_NOTE_ADDED",
        resource_type="loan_application",
        resource_id=str(application.id),
        user_id=current_user.id,
        username=current_user.username,
        metadata={"note_type": note_type},
    )
    db.commit()
    db.refresh(note)
    return note
# PR 047: Add loan application status workflow
