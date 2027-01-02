"""Loan product, application, approval, disbursement, and repayment schemas."""

from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, Field


class LoanProductCreate(BaseModel):
    code: str = Field(..., min_length=2, max_length=30)
    name: str = Field(..., min_length=2, max_length=120)
    category: str = Field(..., max_length=60)
    description: Optional[str] = None
    min_amount: Decimal = Field(..., gt=0)
    max_amount: Decimal = Field(..., gt=0)
    min_tenure_months: int = Field(..., ge=1)
    max_tenure_months: int = Field(..., ge=1)
    base_interest_rate: Decimal = Field(..., ge=0, le=50)
    processing_fee_pct: Decimal = Field(default=Decimal("1.00"), ge=0, le=10)
    collateral_required: bool = False


class LoanProductOut(LoanProductCreate):
    id: int
    is_active: bool

    model_config = {"from_attributes": True}


class LoanApplicationCreate(BaseModel):
    customer_id: int
    branch_id: Optional[int] = None
    product_id: int
    applicant_name: str = Field(..., min_length=2, max_length=200)
    date_of_birth: date
    employment_type: str = Field(..., max_length=60)
    annual_income: Decimal = Field(..., gt=0)
    monthly_income: Decimal = Field(..., gt=0)
    existing_liabilities: Decimal = Field(default=Decimal("0.00"), ge=0)
    existing_credit_obligations: Decimal = Field(default=Decimal("0.00"), ge=0)
    employment_duration_months: int = Field(default=0, ge=0)
    requested_amount: Decimal = Field(..., gt=0)
    tenure_months: int = Field(..., ge=1, le=480)
    interest_rate: Decimal = Field(..., ge=0, le=50)
    loan_purpose: str = Field(..., min_length=3, max_length=255)
    application_date: Optional[date] = None
    submit_immediately: bool = False


class LoanApplicationUpdate(BaseModel):
    employment_type: Optional[str] = None
    annual_income: Optional[Decimal] = Field(default=None, gt=0)
    monthly_income: Optional[Decimal] = Field(default=None, gt=0)
    existing_liabilities: Optional[Decimal] = Field(default=None, ge=0)
    existing_credit_obligations: Optional[Decimal] = Field(default=None, ge=0)
    employment_duration_months: Optional[int] = Field(default=None, ge=0)
    requested_amount: Optional[Decimal] = Field(default=None, gt=0)
    tenure_months: Optional[int] = Field(default=None, ge=1, le=480)
    interest_rate: Optional[Decimal] = Field(default=None, ge=0, le=50)
    loan_purpose: Optional[str] = None


class LoanStatusTransitionRequest(BaseModel):
    target_status: str
    reason: Optional[str] = None


class LoanAssignRequest(BaseModel):
    assigned_to_user_id: int
    role_context: str = "Loan Officer"
    notes: Optional[str] = None


class LoanDecisionRequest(BaseModel):
    decision: str = Field(..., pattern="^(Approved|Rejected)$")
    approved_amount: Optional[Decimal] = Field(default=None, gt=0)
    approved_interest_rate: Optional[Decimal] = Field(default=None, ge=0, le=50)
    approved_tenure_months: Optional[int] = Field(default=None, ge=1, le=480)
    rationale: str = Field(..., min_length=5)
    conditions: Optional[str] = None


class LoanDisbursementRequest(BaseModel):
    disbursed_amount: Optional[Decimal] = Field(default=None, gt=0)
    disbursement_date: Optional[date] = None
    payment_mode: str = Field(default="NEFT", max_length=40)
    destination_account_last4: str = Field(..., min_length=4, max_length=8)


class LoanRepaymentRequest(BaseModel):
    installment_number: Optional[int] = Field(default=None, ge=1)
    due_date: Optional[date] = None
    payment_date: Optional[date] = None
    principal_paid: Decimal = Field(..., ge=0)
    interest_paid: Decimal = Field(..., ge=0)
    penalty_paid: Decimal = Field(default=Decimal("0.00"), ge=0)
    payment_status: str = Field(default="Paid", max_length=30)
    days_past_due: int = Field(default=0, ge=0)


class LoanNoteCreate(BaseModel):
    note_type: str = Field(default="Review", max_length=40)
    content: str = Field(..., min_length=2)


class LoanDocumentOut(BaseModel):
    id: int
    application_id: int
    document_type: str
    file_name: str
    mime_type: str
    file_size_bytes: int
    verification_status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class LoanNoteOut(BaseModel):
    id: int
    application_id: int
    author_user_id: int
    note_type: str
    content: str
    created_at: datetime

    model_config = {"from_attributes": True}


class LoanStatusHistoryOut(BaseModel):
    id: int
    from_status: Optional[str] = None
    to_status: str
    changed_by_user_id: Optional[int] = None
    reason: Optional[str] = None
    changed_at: datetime

    model_config = {"from_attributes": True}


class LoanApprovalOut(BaseModel):
    id: int
    decision: str
    approved_amount: Optional[Decimal] = None
    approved_interest_rate: Optional[Decimal] = None
    approved_tenure_months: Optional[int] = None
    decided_by_user_id: int
    decision_timestamp: datetime
    rationale: str
    conditions: Optional[str] = None

    model_config = {"from_attributes": True}


class LoanBalanceOut(BaseModel):
    disbursed_principal: Decimal
    repaid_principal: Decimal
    outstanding_principal: Decimal
    interest_collected: Decimal
    overdue_amount: Decimal
    days_past_due: int
    is_npa: bool
    is_defaulted: bool
    last_payment_date: Optional[date] = None

    model_config = {"from_attributes": True}


class LoanRepaymentOut(BaseModel):
    id: int
    application_id: int
    installment_number: int
    due_date: date
    payment_date: Optional[date] = None
    principal_paid: Decimal
    interest_paid: Decimal
    penalty_paid: Decimal
    total_amount: Decimal
    payment_status: str
    days_past_due: int
    payment_reference: str

    model_config = {"from_attributes": True}


class LoanApplicationOut(BaseModel):
    id: int
    application_number: str
    customer_id: int
    branch_id: int
    product_id: int
    applicant_name: str
    date_of_birth: date
    employment_type: str
    annual_income: Decimal
    monthly_income: Decimal
    existing_liabilities: Decimal
    existing_credit_obligations: Decimal
    employment_duration_months: int
    requested_amount: Decimal
    approved_amount: Optional[Decimal] = None
    tenure_months: int
    interest_rate: Decimal
    loan_purpose: str
    application_date: date
    status: str
    assigned_officer_id: Optional[int] = None
    created_by: Optional[int] = None
    submitted_at: Optional[datetime] = None
    decided_at: Optional[datetime] = None
    decided_by: Optional[int] = None
    decision_reason: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class LoanApplicationDetailOut(LoanApplicationOut):
    documents: List[LoanDocumentOut] = []
    notes: List[LoanNoteOut] = []
    status_history: List[LoanStatusHistoryOut] = []
    approvals: List[LoanApprovalOut] = []
    balance: Optional[LoanBalanceOut] = None
    repayments: List[LoanRepaymentOut] = []
# PR 043: Implement loan application submission API
