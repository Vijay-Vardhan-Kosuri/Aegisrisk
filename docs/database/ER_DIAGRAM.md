# Database Entity-Relationship Overview

```mermaid
erDiagram
    branches ||--o{ users : "scopes"
    branches ||--o{ customers : "owns"
    users ||--o{ user_roles : "assigned"
    roles ||--o{ user_roles : "granted"
    roles ||--o{ role_permissions : "includes"
    permissions ||--o{ role_permissions : "defines"
    customers ||--|| customer_employment : "has"
    customers ||--|| customer_financial_profiles : "has"
    customers ||--o{ credit_history : "maintains"
    customers ||--o{ credit_score_history : "tracks"
    customers ||--o{ loan_applications : "submits"
    loan_products ||--o{ loan_applications : "configures"
    loan_applications ||--o{ loan_documents : "attaches"
    loan_applications ||--o{ loan_approvals : "decides"
    loan_applications ||--o{ loan_disbursements : "disburses"
    loan_applications ||--o{ loan_repayments : "collects"
    loan_applications ||--|| loan_balances : "reconciles"
    loan_applications ||--o{ credit_risk_assessments : "evaluates"
    loan_applications ||--o{ default_predictions : "predicts"
    ml_models ||--o{ ml_model_metrics : "evaluates"
    ml_models ||--o{ default_predictions : "produces"
    fraud_alerts ||--o{ fraud_investigations : "logs"
```
<!-- PR 110: Finalize production readiness and deployment documentation -->
