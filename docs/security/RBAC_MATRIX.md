# Role-Based Access Control (RBAC) Matrix

| Role | Branch Scope | Core Capabilities | Explicit Restrictions |
|---|---|---|---|
| **Super Admin** | Global | Full access to users, roles, permissions, branches, ML models, thresholds, audit logs, and all modules | Cannot self-deactivate |
| **Bank Administrator** | Assigned Branch | Manage branch users/officers, customers, loan assignments, approvals, disbursements, portfolio, reports | Cannot assign Super Admin role or access other branches |
| **Risk Manager** | Global | Credit risk assessments, ML default predictions, model management, loan approvals/rejections, portfolio analytics | Cannot manage users or system-wide RBAC |
| **Loan Officer** | Assigned Branch | Register customers, create/update/submit loan applications, upload documents, record repayments | Cannot approve/reject own applications; branch-isolated |
| **Credit Analyst** | Assigned Branch | Analyze credit profiles, recalculate internal scores, run risk assessments, generate ML predictions | Cannot disburse loans or modify RBAC |
| **Fraud Investigator** | Assigned Branch | Run fraud pattern scans, investigate alerts, escalate/confirm/resolve/mark false positive | Cannot modify loan approvals or system settings |
| **Auditor** | Global | Read-only access to audit logs, applications, risk assessments, fraud alerts, and report exports | Strictly read-only; cannot mutate financial records |
| **Management / Executive** | Global | Executive dashboard, portfolio KPIs, and financial risk reports | Cannot create/edit loans or customers |
<!-- PR 024: Configure banking operational roles -->
<!-- PR 024 (feature/banking-roles): feat: configure banking operational roles -->
