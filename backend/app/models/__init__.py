"""Centralized export of all SQLAlchemy ORM models."""

from app.models.auth import (
    Branch,
    Permission,
    RevokedToken,
    Role,
    RolePermission,
    User,
    UserRole,
)
from app.models.customer import (
    CreditHistory,
    CreditScoreHistory,
    Customer,
    CustomerEmployment,
    CustomerFinancialProfile,
)
from app.models.fraud_portfolio import (
    FraudAlert,
    FraudInvestigation,
    PortfolioSnapshot,
    RiskReport,
)
from app.models.loan import (
    LoanApplication,
    LoanApplicationNote,
    LoanApproval,
    LoanAssignment,
    LoanBalance,
    LoanDisbursement,
    LoanDocument,
    LoanProduct,
    LoanRepayment,
    LoanStatusHistory,
)
from app.models.risk_ml import (
    CreditRiskAssessment,
    DefaultPrediction,
    MLModel,
    MLModelMetric,
)
from app.models.system import AuditLog, Notification, SystemSetting

__all__ = [
    "AuditLog",
    "Branch",
    "CreditHistory",
    "CreditRiskAssessment",
    "CreditScoreHistory",
    "Customer",
    "CustomerEmployment",
    "CustomerFinancialProfile",
    "DefaultPrediction",
    "FraudAlert",
    "FraudInvestigation",
    "LoanApplication",
    "LoanApplicationNote",
    "LoanApproval",
    "LoanAssignment",
    "LoanBalance",
    "LoanDisbursement",
    "LoanDocument",
    "LoanProduct",
    "LoanRepayment",
    "LoanStatusHistory",
    "MLModel",
    "MLModelMetric",
    "Notification",
    "Permission",
    "PortfolioSnapshot",
    "RevokedToken",
    "RiskReport",
    "Role",
    "RolePermission",
    "SystemSetting",
    "User",
    "UserRole",
]
