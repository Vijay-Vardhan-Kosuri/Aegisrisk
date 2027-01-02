"""Fraud monitoring, portfolio analytics, dashboard, and financial reporting schemas."""

from datetime import date, datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class FraudAlertOut(BaseModel):
    id: int
    alert_code: str
    customer_id: Optional[int] = None
    application_id: Optional[int] = None
    branch_id: Optional[int] = None
    rule_code: str
    rule_name: str
    severity: str
    fraud_score: float
    status: str
    description: str
    evidence: Dict[str, Any]
    assigned_investigator_id: Optional[int] = None
    detected_at: datetime
    resolved_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class FraudInvestigationOut(BaseModel):
    id: int
    alert_id: int
    investigator_id: int
    action: str
    previous_status: Optional[str] = None
    new_status: str
    findings: str
    action_timestamp: datetime

    model_config = {"from_attributes": True}


class FraudAlertDetailOut(FraudAlertOut):
    investigations: List[FraudInvestigationOut] = []


class FraudAssignRequest(BaseModel):
    investigator_id: int
    notes: Optional[str] = None


class FraudStatusUpdateRequest(BaseModel):
    new_status: str = Field(
        ...,
        pattern="^(New|Under Investigation|Escalated|Confirmed|False Positive|Resolved)$",
    )
    findings: str = Field(..., min_length=3)


class FraudScanRequest(BaseModel):
    application_id: Optional[int] = None
    customer_id: Optional[int] = None


class FraudRulesConfig(BaseModel):
    max_applications_30d: int = Field(default=3, ge=2, le=20)
    high_loan_to_annual_income_ratio: float = Field(default=5.0, ge=1.5, le=20.0)
    income_discrepancy_pct: float = Field(default=25.0, ge=5.0, le=80.0)
    max_failed_apps_90d: int = Field(default=2, ge=1, le=10)


class DashboardKPIsOut(BaseModel):
    total_applications: int
    approved_applications: int
    rejected_applications: int
    pending_applications: int
    disbursed_applications: int
    total_disbursements: Decimal
    outstanding_loan_balance: Decimal
    repaid_principal: Decimal
    overdue_amount: Decimal
    npa_amount: Decimal
    npa_ratio_pct: float
    predicted_default_rate_pct: float
    portfolio_risk_exposure: Decimal
    open_fraud_alerts: int
    recovery_rate_pct: float


class DashboardResponseOut(BaseModel):
    kpis: DashboardKPIsOut
    monthly_application_trends: List[Dict[str, Any]]
    approval_rejection_trends: List[Dict[str, Any]]
    portfolio_distribution: List[Dict[str, Any]]
    risk_category_distribution: List[Dict[str, Any]]
    default_prediction_trends: List[Dict[str, Any]]
    repayment_performance: List[Dict[str, Any]]
    high_risk_customers: List[Dict[str, Any]]
    loan_product_performance: List[Dict[str, Any]]


class PortfolioAnalyticsOut(BaseModel):
    summary: Dict[str, Any]
    performing_vs_npa: List[Dict[str, Any]]
    by_category: List[Dict[str, Any]]
    by_risk_level: List[Dict[str, Any]]
    by_branch: List[Dict[str, Any]]
    by_customer_segment: List[Dict[str, Any]]
    monthly_repayment_trends: List[Dict[str, Any]]
    maturity_distribution: List[Dict[str, Any]]


class ReportGenerateRequest(BaseModel):
    report_type: str = Field(
        ...,
        pattern="^(loan_default_prediction|customer_credit_risk|loan_portfolio_performance|fraud_monitoring|branch_wise_risk|loan_approval|repayment_analysis|non_performing_asset)$",
    )
    title: Optional[str] = None
    period_start: Optional[date] = None
    period_end: Optional[date] = None
    branch_id: Optional[int] = None
    risk_level: Optional[str] = None
    loan_category: Optional[str] = None


class RiskReportOut(BaseModel):
    id: int
    report_code: str
    report_type: str
    title: str
    period_start: Optional[date] = None
    period_end: Optional[date] = None
    branch_id: Optional[int] = None
    filters_json: Dict[str, Any]
    summary_kpis: Dict[str, Any]
    export_format: str
    generated_by_user_id: int
    generated_at: datetime

    model_config = {"from_attributes": True}
