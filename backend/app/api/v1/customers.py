"""Customer profiles, credit history, and internal analytical credit score APIs."""

import uuid
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.exceptions import ResourceNotFoundError
from app.core.security import mask_email, mask_pan, mask_phone
from app.database.session import get_db
from app.models.customer import (
    CreditHistory,
    CreditScoreHistory,
    Customer,
    CustomerEmployment,
    CustomerFinancialProfile,
)
from app.permissions.dependencies import (
    AuthenticatedUser,
    enforce_branch_access,
    require_permissions,
    resolve_branch_filter,
)
from app.schemas.common import PaginatedResponse
from app.schemas.customer import (
    CreditHistoryCreate,
    CreditHistoryOut,
    CreditScoreHistoryOut,
    CustomerCreate,
    CustomerCreditSummaryOut,
    CustomerOut,
    CustomerUpdate,
)
from app.services.audit_service import log_audit_event
from app.services.credit_risk_service import calculate_credit_utilization, calculate_dti
from app.services.credit_score_service import (
    INTERNAL_SCORE_DISCLAIMER,
    classify_score_band,
    recalculate_internal_credit_score,
)

customers_router = APIRouter(prefix="/customers", tags=["Customers"])
credit_history_router = APIRouter(prefix="/credit-history", tags=["Credit History"])


def _apply_pii_masking(customer: Customer, current_user: AuthenticatedUser) -> CustomerOut:
    out = CustomerOut.model_validate(customer)
    if not current_user.has_permission("customers:read_sensitive") and not current_user.is_super_admin:
        out.pan_number = mask_pan(out.pan_number)
        out.phone = mask_phone(out.phone) or ""
        out.email = mask_email(out.email) or ""
    return out


@customers_router.get("", response_model=PaginatedResponse[CustomerOut])
def list_customers(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    branch_id: Optional[int] = None,
    risk_classification: Optional[str] = None,
    segment: Optional[str] = None,
    current_user: AuthenticatedUser = Depends(require_permissions("customers:read")),
    db: Session = Depends(get_db),
) -> PaginatedResponse[CustomerOut]:
    effective_branch = resolve_branch_filter(current_user, branch_id)
    stmt = select(Customer).options(
        joinedload(Customer.employment),
        joinedload(Customer.financial_profile),
    )
    if effective_branch is not None:
        stmt = stmt.where(Customer.branch_id == effective_branch)
    if risk_classification:
        stmt = stmt.where(Customer.risk_classification == risk_classification)
    if segment:
        stmt = stmt.where(Customer.segment == segment)
    if search:
        like = f"%{search.strip()}%"
        stmt = stmt.where(
            (Customer.customer_code.ilike(like))
            | (Customer.first_name.ilike(like))
            | (Customer.last_name.ilike(like))
            | (Customer.email.ilike(like))
        )

    rows = db.scalars(stmt.order_by(Customer.id.desc())).unique().all()
    total = len(rows)
    start = (page - 1) * page_size
    items = [_apply_pii_masking(c, current_user) for c in rows[start : start + page_size]]
    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=max(1, (total + page_size - 1) // page_size),
    )


@customers_router.post("", response_model=CustomerOut, status_code=201)
def create_customer(
    payload: CustomerCreate,
    current_user: AuthenticatedUser = Depends(require_permissions("customers:create")),
    db: Session = Depends(get_db),
) -> CustomerOut:
    enforce_branch_access(current_user, payload.branch_id)
    code = f"CUST-{uuid.uuid4().hex[:8].upper()}"

    customer = Customer(
        customer_code=code,
        branch_id=payload.branch_id,
        first_name=payload.first_name.strip(),
        last_name=payload.last_name.strip(),
        date_of_birth=payload.date_of_birth,
        gender=payload.gender,
        email=payload.email.strip().lower(),
        phone=payload.phone.strip(),
        pan_number=payload.pan_number.strip().upper() if payload.pan_number else None,
        national_id_last4=payload.national_id_last4,
        address_line1=payload.address_line1.strip(),
        city=payload.city.strip(),
        state=payload.state.strip(),
        postal_code=payload.postal_code.strip(),
        country=payload.country,
        segment=payload.segment,
        kyc_verified=payload.kyc_verified,
        created_by=current_user.id,
    )
    db.add(customer)
    db.flush()

    if payload.employment:
        db.add(
            CustomerEmployment(
                customer_id=customer.id,
                **payload.employment.model_dump(),
            )
        )
    if payload.financial_profile:
        db.add(
            CustomerFinancialProfile(
                customer_id=customer.id,
                **payload.financial_profile.model_dump(),
            )
        )

    db.add(
        CreditScoreHistory(
            customer_id=customer.id,
            internal_score=customer.internal_credit_score,
            previous_score=None,
            score_band=classify_score_band(customer.internal_credit_score),
            change_reason="Initial onboarding score",
            disclaimer=INTERNAL_SCORE_DISCLAIMER,
            recorded_at=datetime.now(timezone.utc),
            recorded_by=current_user.id,
        )
    )

    log_audit_event(
        db,
        action="CUSTOMER_CREATED",
        resource_type="customer",
        resource_id=str(customer.id),
        user_id=current_user.id,
        username=current_user.username,
        metadata={"customer_code": code, "branch_id": payload.branch_id},
    )
    db.commit()
    db.refresh(customer)
    return _apply_pii_masking(customer, current_user)


@customers_router.get("/{customer_id}", response_model=CustomerOut)
def get_customer(
    customer_id: int,
    current_user: AuthenticatedUser = Depends(require_permissions("customers:read")),
    db: Session = Depends(get_db),
) -> CustomerOut:
    customer = db.scalars(
        select(Customer)
        .options(
            joinedload(Customer.employment),
            joinedload(Customer.financial_profile),
        )
        .where(Customer.id == customer_id)
    ).unique().first()
    if customer is None:
        raise ResourceNotFoundError("Customer not found")
    enforce_branch_access(current_user, customer.branch_id)
    return _apply_pii_masking(customer, current_user)


@customers_router.patch("/{customer_id}", response_model=CustomerOut)
def update_customer(
    customer_id: int,
    payload: CustomerUpdate,
    current_user: AuthenticatedUser = Depends(require_permissions("customers:update")),
    db: Session = Depends(get_db),
) -> CustomerOut:
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise ResourceNotFoundError("Customer not found")
    enforce_branch_access(current_user, customer.branch_id)

    data = payload.model_dump(exclude_unset=True, exclude={"employment", "financial_profile"})
    for field, val in data.items():
        setattr(customer, field, val)

    if payload.employment:
        if customer.employment:
            for k, v in payload.employment.model_dump().items():
                setattr(customer.employment, k, v)
        else:
            db.add(CustomerEmployment(customer_id=customer.id, **payload.employment.model_dump()))

    if payload.financial_profile:
        if customer.financial_profile:
            for k, v in payload.financial_profile.model_dump().items():
                setattr(customer.financial_profile, k, v)
        else:
            db.add(
                CustomerFinancialProfile(
                    customer_id=customer.id, **payload.financial_profile.model_dump()
                )
            )

    log_audit_event(
        db,
        action="CUSTOMER_UPDATED",
        resource_type="customer",
        resource_id=str(customer.id),
        user_id=current_user.id,
        username=current_user.username,
        metadata={"updated_fields": list(payload.model_dump(exclude_unset=True).keys())},
    )
    db.commit()
    db.refresh(customer)
    return _apply_pii_masking(customer, current_user)


@customers_router.get("/{customer_id}/credit-summary", response_model=CustomerCreditSummaryOut)
def get_customer_credit_summary(
    customer_id: int,
    current_user: AuthenticatedUser = Depends(require_permissions("credit_score:read")),
    db: Session = Depends(get_db),
) -> CustomerCreditSummaryOut:
    customer = db.scalars(
        select(Customer)
        .options(
            joinedload(Customer.employment),
            joinedload(Customer.financial_profile),
            joinedload(Customer.credit_histories),
            joinedload(Customer.credit_score_histories),
        )
        .where(Customer.id == customer_id)
    ).unique().first()
    if customer is None:
        raise ResourceNotFoundError("Customer not found")
    enforce_branch_access(current_user, customer.branch_id)

    histories = customer.credit_histories
    total_limit = sum((h.credit_limit for h in histories), start=0)
    total_balance = sum((h.current_balance for h in histories), start=0)
    active_count = sum(1 for h in histories if h.account_status == "Active")
    delinq_count = sum(1 for h in histories if h.account_status == "Delinquent" or h.days_past_due > 0)
    default_count = sum(1 for h in histories if h.has_defaulted)
    avg_on_time = (
        round(sum(float(h.on_time_payment_ratio) for h in histories) / len(histories), 2)
        if histories
        else 100.0
    )

    dti = 0.0
    util = 0.0
    if customer.employment and customer.financial_profile and float(customer.employment.monthly_income) > 0:
        dti = calculate_dti(
            float(customer.financial_profile.monthly_debt_obligations),
            float(customer.employment.monthly_income),
        )
        util = calculate_credit_utilization(
            float(customer.financial_profile.outstanding_credit),
            float(customer.financial_profile.total_available_credit),
        )

    sorted_scores = sorted(
        customer.credit_score_histories, key=lambda s: s.recorded_at, reverse=True
    )

    return CustomerCreditSummaryOut(
        customer=_apply_pii_masking(customer, current_user),
        score_band=classify_score_band(customer.internal_credit_score),
        score_disclaimer=INTERNAL_SCORE_DISCLAIMER,
        dti_ratio=dti,
        credit_utilization_ratio=util,
        total_credit_limit=total_limit,
        total_current_balance=total_balance,
        active_accounts_count=active_count,
        delinquent_accounts_count=delinq_count,
        defaulted_accounts_count=default_count,
        avg_on_time_payment_ratio=avg_on_time,
        credit_histories=[CreditHistoryOut.model_validate(h) for h in histories],
        score_history=[CreditScoreHistoryOut.model_validate(s) for s in sorted_scores],
    )


@customers_router.post("/{customer_id}/credit-score/recalculate", response_model=CreditScoreHistoryOut)
def recalculate_score(
    customer_id: int,
    current_user: AuthenticatedUser = Depends(require_permissions("credit_score:recalculate")),
    db: Session = Depends(get_db),
) -> CreditScoreHistoryOut:
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise ResourceNotFoundError("Customer not found")
    enforce_branch_access(current_user, customer.branch_id)
    entry = recalculate_internal_credit_score(
        db,
        customer_id=customer_id,
        reason="Analyst-triggered analytical recalculation",
        recorded_by_user_id=current_user.id,
        recorded_by_username=current_user.username,
    )
    return CreditScoreHistoryOut.model_validate(entry)


@credit_history_router.get("", response_model=List[CreditHistoryOut])
def list_credit_history(
    customer_id: int,
    current_user: AuthenticatedUser = Depends(require_permissions("credit_history:read")),
    db: Session = Depends(get_db),
) -> List[CreditHistoryOut]:
    customer = db.get(Customer, customer_id)
    if customer is None:
        raise ResourceNotFoundError("Customer not found")
    enforce_branch_access(current_user, customer.branch_id)
    rows = db.scalars(
        select(CreditHistory)
        .where(CreditHistory.customer_id == customer_id)
        .order_by(CreditHistory.opened_date.desc())
    ).all()
    return [CreditHistoryOut.model_validate(r) for r in rows]


@credit_history_router.post("", response_model=CreditHistoryOut, status_code=201)
def add_credit_history(
    payload: CreditHistoryCreate,
    current_user: AuthenticatedUser = Depends(require_permissions("credit_history:create")),
    db: Session = Depends(get_db),
) -> CreditHistoryOut:
    customer = db.get(Customer, payload.customer_id)
    if customer is None:
        raise ResourceNotFoundError("Customer not found")
    enforce_branch_access(current_user, customer.branch_id)

    entry = CreditHistory(**payload.model_dump())
    db.add(entry)
    log_audit_event(
        db,
        action="CREDIT_HISTORY_ADDED",
        resource_type="credit_history",
        resource_id=str(customer.id),
        user_id=current_user.id,
        username=current_user.username,
        metadata={"account_type": payload.account_type, "institution": payload.institution_name},
    )
    db.commit()
    db.refresh(entry)
    return CreditHistoryOut.model_validate(entry)
