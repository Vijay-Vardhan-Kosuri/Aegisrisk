"""Loan products, applications, documents, approvals, disbursements, repayments, and balances."""

from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING, List, Optional

if TYPE_CHECKING:
    from app.models.customer import Customer

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin


class LoanProduct(Base, TimestampMixin):
    """Configurable lending product catalog."""

    __tablename__ = "loan_products"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(30), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    category: Mapped[str] = mapped_column(
        String(60), nullable=False
    )  # Personal, Home, Auto, Business, Education, Working Capital
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    min_amount: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    max_amount: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    min_tenure_months: Mapped[int] = mapped_column(Integer, nullable=False)
    max_tenure_months: Mapped[int] = mapped_column(Integer, nullable=False)
    base_interest_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    processing_fee_pct: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), default=Decimal("1.00"), nullable=False
    )
    collateral_required: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class LoanApplication(Base, TimestampMixin):
    """Core loan application entity with strict workflow state machine."""

    __tablename__ = "loan_applications"
    __table_args__ = (
        CheckConstraint("requested_amount > 0", name="positive_requested_amount"),
        CheckConstraint("tenure_months > 0", name="positive_tenure_months"),
        CheckConstraint("interest_rate >= 0", name="non_negative_interest_rate"),
        Index("ix_loan_app_branch_status", "branch_id", "status"),
        Index("ix_loan_app_customer_date", "customer_id", "application_date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    application_number: Mapped[str] = mapped_column(
        String(32), unique=True, nullable=False, index=True
    )
    customer_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("customers.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    branch_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("branches.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    product_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("loan_products.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    applicant_name: Mapped[str] = mapped_column(String(200), nullable=False)
    date_of_birth: Mapped[date] = mapped_column(Date, nullable=False)
    employment_type: Mapped[str] = mapped_column(String(60), nullable=False)
    annual_income: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    monthly_income: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    existing_liabilities: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), default=Decimal("0.00"), nullable=False
    )
    existing_credit_obligations: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), default=Decimal("0.00"), nullable=False
    )
    employment_duration_months: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    requested_amount: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    approved_amount: Mapped[Optional[Decimal]] = mapped_column(Numeric(15, 2), nullable=True)
    tenure_months: Mapped[int] = mapped_column(Integer, nullable=False)
    interest_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    loan_purpose: Mapped[str] = mapped_column(String(255), nullable=False)
    application_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    status: Mapped[str] = mapped_column(
        String(40), default="Draft", nullable=False, index=True
    )
    assigned_officer_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    created_by: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    submitted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    decided_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    decided_by: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    decision_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    customer: Mapped["Customer"] = relationship("Customer", back_populates="loan_applications")
    product: Mapped["LoanProduct"] = relationship("LoanProduct")
    documents: Mapped[List["LoanDocument"]] = relationship(
        "LoanDocument", back_populates="application", cascade="all, delete-orphan"
    )
    assignments: Mapped[List["LoanAssignment"]] = relationship(
        "LoanAssignment", back_populates="application", cascade="all, delete-orphan"
    )
    approvals: Mapped[List["LoanApproval"]] = relationship(
        "LoanApproval", back_populates="application", cascade="all, delete-orphan"
    )
    disbursements: Mapped[List["LoanDisbursement"]] = relationship(
        "LoanDisbursement", back_populates="application", cascade="all, delete-orphan"
    )
    repayments: Mapped[List["LoanRepayment"]] = relationship(
        "LoanRepayment", back_populates="application", cascade="all, delete-orphan"
    )
    balance: Mapped[Optional["LoanBalance"]] = relationship(
        "LoanBalance", back_populates="application", uselist=False, cascade="all, delete-orphan"
    )
    notes: Mapped[List["LoanApplicationNote"]] = relationship(
        "LoanApplicationNote", back_populates="application", cascade="all, delete-orphan"
    )
    status_history: Mapped[List["LoanStatusHistory"]] = relationship(
        "LoanStatusHistory", back_populates="application", cascade="all, delete-orphan"
    )


class LoanDocument(Base, TimestampMixin):
    """Supporting document metadata uploaded for a loan application."""

    __tablename__ = "loan_documents"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    application_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("loan_applications.id", ondelete="CASCADE"), nullable=False, index=True
    )
    document_type: Mapped[str] = mapped_column(String(80), nullable=False)
    file_name: Mapped[str] = mapped_column(String(255), nullable=False)
    stored_path: Mapped[str] = mapped_column(String(500), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    checksum_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    verification_status: Mapped[str] = mapped_column(
        String(30), default="Pending", nullable=False
    )
    uploaded_by: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    application: Mapped["LoanApplication"] = relationship(
        "LoanApplication", back_populates="documents"
    )


class LoanAssignment(Base, TimestampMixin):
    """Tracks assignment of loan applications to loan officers or analysts."""

    __tablename__ = "loan_assignments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    application_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("loan_applications.id", ondelete="CASCADE"), nullable=False, index=True
    )
    assigned_to_user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    assigned_by_user_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    role_context: Mapped[str] = mapped_column(String(40), default="Loan Officer", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    application: Mapped["LoanApplication"] = relationship(
        "LoanApplication", back_populates="assignments"
    )


class LoanApproval(Base, TimestampMixin):
    """Formal approval or rejection decision record with user and timestamp."""

    __tablename__ = "loan_approvals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    application_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("loan_applications.id", ondelete="CASCADE"), nullable=False, index=True
    )
    decision: Mapped[str] = mapped_column(String(30), nullable=False)  # Approved, Rejected
    approved_amount: Mapped[Optional[Decimal]] = mapped_column(Numeric(15, 2), nullable=True)
    approved_interest_rate: Mapped[Optional[Decimal]] = mapped_column(Numeric(5, 2), nullable=True)
    approved_tenure_months: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    decided_by_user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    decision_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    rationale: Mapped[str] = mapped_column(Text, nullable=False)
    conditions: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    application: Mapped["LoanApplication"] = relationship(
        "LoanApplication", back_populates="approvals"
    )


class LoanDisbursement(Base, TimestampMixin):
    """Tracks actual fund disbursement for approved loan applications."""

    __tablename__ = "loan_disbursements"
    __table_args__ = (
        CheckConstraint("disbursed_amount > 0", name="positive_disbursed_amount"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    application_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("loan_applications.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    disbursement_reference: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    disbursed_amount: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    disbursement_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    payment_mode: Mapped[str] = mapped_column(String(40), default="NEFT", nullable=False)
    destination_account_last4: Mapped[str] = mapped_column(String(8), nullable=False)
    disbursed_by_user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    status: Mapped[str] = mapped_column(String(30), default="Completed", nullable=False)

    application: Mapped["LoanApplication"] = relationship(
        "LoanApplication", back_populates="disbursements"
    )


class LoanRepayment(Base, TimestampMixin):
    """Individual loan EMI / principal + interest repayment ledger entry."""

    __tablename__ = "loan_repayments"
    __table_args__ = (
        CheckConstraint("total_amount > 0", name="positive_repayment_amount"),
        Index("ix_repayment_app_due", "application_id", "due_date"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    application_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("loan_applications.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    installment_number: Mapped[int] = mapped_column(Integer, nullable=False)
    due_date: Mapped[date] = mapped_column(Date, nullable=False)
    payment_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True, index=True)
    principal_paid: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), default=Decimal("0.00"), nullable=False
    )
    interest_paid: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), default=Decimal("0.00"), nullable=False
    )
    penalty_paid: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), default=Decimal("0.00"), nullable=False
    )
    total_amount: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    payment_status: Mapped[str] = mapped_column(
        String(30), default="Paid", nullable=False
    )  # Paid, Partial, Overdue, Missed
    days_past_due: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    payment_reference: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    recorded_by: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    application: Mapped["LoanApplication"] = relationship(
        "LoanApplication", back_populates="repayments"
    )


class LoanBalance(Base, TimestampMixin):
    """Reconciled loan balance snapshot maintained transactionally."""

    __tablename__ = "loan_balances"
    __table_args__ = (
        CheckConstraint("outstanding_principal >= 0", name="non_negative_outstanding_principal"),
        CheckConstraint("repaid_principal >= 0", name="non_negative_repaid_principal"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    application_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("loan_applications.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    disbursed_principal: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), default=Decimal("0.00"), nullable=False
    )
    repaid_principal: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), default=Decimal("0.00"), nullable=False
    )
    outstanding_principal: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), default=Decimal("0.00"), nullable=False
    )
    interest_collected: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), default=Decimal("0.00"), nullable=False
    )
    overdue_amount: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), default=Decimal("0.00"), nullable=False
    )
    days_past_due: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    is_npa: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    is_defaulted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    last_payment_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)

    application: Mapped["LoanApplication"] = relationship(
        "LoanApplication", back_populates="balance"
    )


class LoanApplicationNote(Base, TimestampMixin):
    """Internal review notes attached to a loan application."""

    __tablename__ = "loan_application_notes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    application_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("loan_applications.id", ondelete="CASCADE"), nullable=False, index=True
    )
    author_user_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    note_type: Mapped[str] = mapped_column(String(40), default="Review", nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)

    application: Mapped["LoanApplication"] = relationship(
        "LoanApplication", back_populates="notes"
    )


class LoanStatusHistory(Base):
    """Immutable state transition history for loan applications."""

    __tablename__ = "loan_status_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    application_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("loan_applications.id", ondelete="CASCADE"), nullable=False, index=True
    )
    from_status: Mapped[Optional[str]] = mapped_column(String(40), nullable=True)
    to_status: Mapped[str] = mapped_column(String(40), nullable=False)
    changed_by_user_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    application: Mapped["LoanApplication"] = relationship(
        "LoanApplication", back_populates="status_history"
    )
# PR 042: Create loan application database models
