"""Customer, employment, financial profile, and credit history models."""

from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING, List, Optional

if TYPE_CHECKING:
    from app.models.loan import LoanApplication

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
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin


class Customer(Base, TimestampMixin):
    """Borrower/customer master profile with branch ownership."""

    __tablename__ = "customers"
    __table_args__ = (
        Index("ix_customers_branch_risk", "branch_id", "risk_classification"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    customer_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False, index=True)
    branch_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("branches.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    first_name: Mapped[str] = mapped_column(String(100), nullable=False)
    last_name: Mapped[str] = mapped_column(String(100), nullable=False)
    date_of_birth: Mapped[date] = mapped_column(Date, nullable=False)
    gender: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)
    email: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    phone: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    pan_number: Mapped[Optional[str]] = mapped_column(String(20), nullable=True, index=True)
    national_id_last4: Mapped[Optional[str]] = mapped_column(String(8), nullable=True)
    address_line1: Mapped[str] = mapped_column(String(255), nullable=False)
    city: Mapped[str] = mapped_column(String(100), nullable=False)
    state: Mapped[str] = mapped_column(String(100), nullable=False)
    postal_code: Mapped[str] = mapped_column(String(20), nullable=False)
    country: Mapped[str] = mapped_column(String(60), default="India", nullable=False)
    segment: Mapped[str] = mapped_column(
        String(40), default="Retail", nullable=False
    )  # Retail, SME, HNI, Salaried
    internal_credit_score: Mapped[int] = mapped_column(Integer, default=650, nullable=False)
    risk_classification: Mapped[str] = mapped_column(
        String(30), default="Moderate Risk", nullable=False
    )
    kyc_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_by: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    employment: Mapped[Optional["CustomerEmployment"]] = relationship(
        "CustomerEmployment", back_populates="customer", uselist=False, cascade="all, delete-orphan"
    )
    financial_profile: Mapped[Optional["CustomerFinancialProfile"]] = relationship(
        "CustomerFinancialProfile",
        back_populates="customer",
        uselist=False,
        cascade="all, delete-orphan",
    )
    credit_histories: Mapped[List["CreditHistory"]] = relationship(
        "CreditHistory", back_populates="customer", cascade="all, delete-orphan"
    )
    credit_score_histories: Mapped[List["CreditScoreHistory"]] = relationship(
        "CreditScoreHistory", back_populates="customer", cascade="all, delete-orphan"
    )
    loan_applications: Mapped[List["LoanApplication"]] = relationship(
        "LoanApplication", back_populates="customer"
    )

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}".strip()


class CustomerEmployment(Base, TimestampMixin):
    """Customer employment and income stability details."""

    __tablename__ = "customer_employment"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    customer_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("customers.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    employment_type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # Salaried, Self-Employed, Business Owner, Professional
    employer_name: Mapped[Optional[str]] = mapped_column(String(180), nullable=True)
    industry: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    designation: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    employment_duration_months: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    annual_income: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    monthly_income: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    other_income_monthly: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), default=Decimal("0.00"), nullable=False
    )
    income_verified: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    customer: Mapped["Customer"] = relationship("Customer", back_populates="employment")


class CustomerFinancialProfile(Base, TimestampMixin):
    """Customer liabilities, credit lines, and asset snapshot."""

    __tablename__ = "customer_financial_profiles"
    __table_args__ = (
        CheckConstraint("total_available_credit >= 0", name="non_negative_total_credit"),
        CheckConstraint("outstanding_credit >= 0", name="non_negative_outstanding_credit"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    customer_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("customers.id", ondelete="CASCADE"), unique=True, nullable=False
    )
    monthly_debt_obligations: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), default=Decimal("0.00"), nullable=False
    )
    existing_liabilities: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), default=Decimal("0.00"), nullable=False
    )
    total_available_credit: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), default=Decimal("0.00"), nullable=False
    )
    outstanding_credit: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), default=Decimal("0.00"), nullable=False
    )
    liquid_assets: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), default=Decimal("0.00"), nullable=False
    )
    dependents_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    home_ownership: Mapped[str] = mapped_column(
        String(30), default="Rented", nullable=False
    )  # Owned, Mortgaged, Rented

    customer: Mapped["Customer"] = relationship("Customer", back_populates="financial_profile")


class CreditHistory(Base, TimestampMixin):
    """Historical and active credit facility records for a customer."""

    __tablename__ = "credit_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    customer_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    account_type: Mapped[str] = mapped_column(
        String(60), nullable=False
    )  # Home Loan, Personal Loan, Credit Card, Auto Loan, Business Line
    institution_name: Mapped[str] = mapped_column(String(150), nullable=False)
    credit_limit: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    current_balance: Mapped[Decimal] = mapped_column(Numeric(15, 2), nullable=False)
    monthly_emi: Mapped[Decimal] = mapped_column(
        Numeric(15, 2), default=Decimal("0.00"), nullable=False
    )
    opened_date: Mapped[date] = mapped_column(Date, nullable=False)
    closed_date: Mapped[Optional[date]] = mapped_column(Date, nullable=True)
    account_status: Mapped[str] = mapped_column(
        String(30), default="Active", nullable=False
    )  # Active, Closed, Delinquent, Defaulted, Settled
    days_past_due: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    late_payments_12m: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    on_time_payment_ratio: Mapped[Decimal] = mapped_column(
        Numeric(5, 2), default=Decimal("100.00"), nullable=False
    )
    has_defaulted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    customer: Mapped["Customer"] = relationship("Customer", back_populates="credit_histories")


class CreditScoreHistory(Base):
    """Append-only internal analytical credit score history for trend tracking."""

    __tablename__ = "credit_score_history"
    __table_args__ = (
        Index("ix_credit_score_customer_date", "customer_id", "recorded_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    customer_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    internal_score: Mapped[int] = mapped_column(Integer, nullable=False)
    previous_score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    score_band: Mapped[str] = mapped_column(String(30), nullable=False)
    change_reason: Mapped[str] = mapped_column(String(255), nullable=False)
    disclaimer: Mapped[str] = mapped_column(
        String(255),
        default="Internal analytical score for demonstration only; not an official bureau score.",
        nullable=False,
    )
    recorded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    recorded_by: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    customer: Mapped["Customer"] = relationship(
        "Customer", back_populates="credit_score_histories"
    )
# PR 032: Add customer database models
