import app.models  # noqa: F401
from app.database.base import Base


def test_all_required_tables_exist_in_metadata():
    expected = {
        "users", "roles", "permissions", "role_permissions", "user_roles",
        "branches", "customers", "customer_employment", "customer_financial_profiles",
        "credit_history", "credit_score_history", "loan_products", "loan_applications",
        "loan_documents", "loan_assignments", "loan_approvals", "loan_disbursements",
        "loan_repayments", "loan_balances", "credit_risk_assessments", "default_predictions",
        "ml_models", "ml_model_metrics", "fraud_alerts", "fraud_investigations",
        "portfolio_snapshots", "risk_reports", "notifications", "audit_logs", "system_settings",
    }
    assert expected.issubset(set(Base.metadata.tables.keys()))
# PR 106: Add database and financial calculation tests
