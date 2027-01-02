# System Architecture

```mermaid
flowchart LR
    UI["React + TypeScript SPA (Vite)"] -->|HTTPS / Bearer JWT| API["FastAPI REST API (/api/v1)"]
    API --> RBAC["RBAC & Branch Isolation Middleware"]
    RBAC --> SVC["Core Banking & Risk Services"]
    SVC --> ML["Scikit-learn ML Pipeline & Joblib Registry"]
    SVC --> FRAUD["Configurable Fraud Rule Engine"]
    SVC --> RPT["PDF / CSV / Excel Report Engine"]
    SVC --> DB[("PostgreSQL 16 (30 Normalized Tables)")]
    RBAC --> AUDIT[("Append-Only Audit Logs")]
```
