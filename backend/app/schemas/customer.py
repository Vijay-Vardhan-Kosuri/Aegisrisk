"""Customer, employment, financial profile, and credit history schemas."""

from datetime import date, datetime
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, EmailStr, Field


class CustomerEmploymentIn(BaseModel):
    employment_type: str = Field(..., max_length=50)
    employer_name: Optional[str] = Field(default=None, max_length=180)
    industry: Optional[str] = Field(default=None, max_length=100)
    designation: Optional[str] = Field(default=None, max_length=100)
    employment_duration_months: int = Field(default=0, ge=0, le=720)
    annual_income: Decimal = Field(..., gt=0)
    monthly_income: Decimal = Field(..., gt=0)
    other_income_monthly: Decimal = Field(default=Decimal("0.00"), ge=0)
    income_verified: bool = False


class CustomerEmploymentOut(CustomerEmploymentIn):
    id: int
    customer_id: int

    model_config = {"from_attributes": True}


class CustomerFinancialProfileIn(BaseModel):
    monthly_debt_obligations: Decimal = Field(default=Decimal("0.00"), ge=0)
    existing_liabilities: Decimal = Field(default=Decimal("0.00"), ge=0)
    total_available_credit: Decimal = Field(default=Decimal("0.00"), ge=0)
    outstanding_credit: Decimal = Field(default=Decimal("0.00"), ge=0)
    liquid_assets: Decimal = Field(default=Decimal("0.00"), ge=0)
    dependents_count: int = Field(default=0, ge=0, le=20)
    home_ownership: str = Field(default="Rented", max_length=30)


class CustomerFinancialProfileOut(CustomerFinancialProfileIn):
    id: int
    customer_id: int

    model_config = {"from_attributes": True}


class CustomerCreate(BaseModel):
    branch_id: int
    first_name: str = Field(..., min_length=1, max_length=100)
    last_name: str = Field(..., min_length=1, max_length=100)
    date_of_birth: date
    gender: Optional[str] = None
    email: EmailStr
    phone: str = Field(..., min_length=7, max_length=20)
    pan_number: Optional[str] = Field(default=None, max_length=20)
    national_id_last4: Optional[str] = Field(default=None, max_length=8)
    address_line1: str = Field(..., min_length=3, max_length=255)
    city: str = Field(..., min_length=2, max_length=100)
    state: str = Field(..., min_length=2, max_length=100)
    postal_code: str = Field(..., min_length=3, max_length=20)
    country: str = Field(default="India", max_length=60)
    segment: str = Field(default="Retail", max_length=40)
    kyc_verified: bool = False
    employment: Optional[CustomerEmploymentIn] = None
    financial_profile: Optional[CustomerFinancialProfileIn] = None


class CustomerUpdate(BaseModel):
    first_name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    last_name: Optional[str] = Field(default=None, min_length=1, max_length=100)
    email: Optional[EmailStr] = None
    phone: Optional[str] = Field(default=None, min_length=7, max_length=20)
    address_line1: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    postal_code: Optional[str] = None
    segment: Optional[str] = None
    kyc_verified: Optional[bool] = None
    is_active: Optional[bool] = None
    employment: Optional[CustomerEmploymentIn] = None
    financial_profile: Optional[CustomerFinancialProfileIn] = None


class CustomerOut(BaseModel):
    id: int
    customer_code: str
    branch_id: int
    first_name: str
    last_name: str
    full_name: str
    date_of_birth: date
    gender: Optional[str] = None
    email: str
    phone: str
    pan_number: Optional[str] = None
    national_id_last4: Optional[str] = None
    address_line1: str
    city: str
    state: str
    postal_code: str
    country: str
    segment: str
    internal_credit_score: int
    risk_classification: str
    kyc_verified: bool
    is_active: bool
    created_at: datetime
    employment: Optional[CustomerEmploymentOut] = None
    financial_profile: Optional[CustomerFinancialProfileOut] = None

    model_config = {"from_attributes": True}


class CreditHistoryCreate(BaseModel):
    customer_id: int
    account_type: str = Field(..., max_length=60)
    institution_name: str = Field(..., max_length=150)
    credit_limit: Decimal = Field(..., ge=0)
    current_balance: Decimal = Field(..., ge=0)
    monthly_emi: Decimal = Field(default=Decimal("0.00"), ge=0)
    opened_date: date
    closed_date: Optional[date] = None
    account_status: str = Field(default="Active", max_length=30)
    days_past_due: int = Field(default=0, ge=0)
    late_payments_12m: int = Field(default=0, ge=0)
    on_time_payment_ratio: Decimal = Field(default=Decimal("100.00"), ge=0, le=100)
    has_defaulted: bool = False


class CreditHistoryOut(CreditHistoryCreate):
    id: int
    created_at: datetime

    model_config = {"from_attributes": True}


class CreditScoreHistoryOut(BaseModel):
    id: int
    customer_id: int
    internal_score: int
    previous_score: Optional[int] = None
    score_band: str
    change_reason: str
    disclaimer: str
    recorded_at: datetime

    model_config = {"from_attributes": True}


class CustomerCreditSummaryOut(BaseModel):
    customer: CustomerOut
    score_band: str
    score_disclaimer: str
    dti_ratio: float
    credit_utilization_ratio: float
    total_credit_limit: Decimal
    total_current_balance: Decimal
    active_accounts_count: int
    delinquent_accounts_count: int
    defaulted_accounts_count: int
    avg_on_time_payment_ratio: float
    credit_histories: List[CreditHistoryOut]
    score_history: List[CreditScoreHistoryOut]
# PR 033: Implement customer registration API
