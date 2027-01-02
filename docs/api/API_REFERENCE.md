# API Reference (`/api/v1`)

Interactive OpenAPI / Swagger UI is served at `http://localhost:8000/docs`.

## Endpoint Groups

- **Authentication**: `POST /api/v1/auth/login`, `POST /api/v1/auth/refresh`, `POST /api/v1/auth/logout`, `GET /api/v1/auth/me`, `POST /api/v1/auth/forgot-password`, `POST /api/v1/auth/reset-password`, `POST /api/v1/auth/change-password`
- **Users & RBAC**: `GET/POST /api/v1/users`, `PATCH /api/v1/users/{id}`, `GET/POST /api/v1/roles`, `PUT /api/v1/roles/{id}/permissions`, `GET /api/v1/permissions`, `GET/POST /api/v1/branches`
- **Customers & Credit Score**: `GET/POST /api/v1/customers`, `GET/PATCH /api/v1/customers/{id}`, `GET /api/v1/customers/{id}/credit-summary`, `POST /api/v1/customers/{id}/credit-score/recalculate`, `GET/POST /api/v1/credit-history`
- **Loans**: `GET/POST /api/v1/loan-products`, `GET/POST /api/v1/loan-applications`, `GET/PATCH /api/v1/loan-applications/{id}`, `POST /api/v1/loan-applications/{id}/status`, `POST /api/v1/loan-applications/{id}/assign`, `POST /api/v1/loan-applications/{id}/decision`, `POST /api/v1/loan-applications/{id}/disburse`, `POST /api/v1/loan-applications/{id}/repayments`, `POST /api/v1/loan-applications/{id}/notes`, `POST /api/v1/loan-applications/{id}/documents`
- **Credit Risk & ML**: `GET /api/v1/credit-risk/assessments`, `POST /api/v1/credit-risk/assess`, `GET/PUT /api/v1/credit-risk/thresholds`, `GET /api/v1/default-prediction`, `POST /api/v1/default-prediction/predict`, `GET /api/v1/ml-models`, `POST /api/v1/ml-models/train`, `POST /api/v1/ml-models/{id}/activate`
- **Fraud Monitoring**: `GET /api/v1/fraud-alerts`, `POST /api/v1/fraud-alerts/scan`, `GET/PUT /api/v1/fraud-alerts/rules`, `GET /api/v1/fraud-alerts/{id}`, `POST /api/v1/fraud-alerts/{id}/assign`, `POST /api/v1/fraud-alerts/{id}/status`, `GET /api/v1/investigations`
- **Dashboard, Portfolio & Reports**: `GET /api/v1/dashboard`, `GET /api/v1/portfolio`, `POST /api/v1/portfolio/snapshots`, `GET /api/v1/reports`, `POST /api/v1/reports/generate`, `GET /api/v1/reports/{id}/export?format=pdf|csv|xlsx`
- **Compliance & Settings**: `GET /api/v1/audit-logs`, `GET /api/v1/notifications`, `POST /api/v1/notifications/{id}/read`, `GET /api/v1/settings`, `PUT /api/v1/settings/{key}`
<!-- PR 077: Add customer credit analytics API -->
<!-- PR 077 (feature/credit-analytics-api): feat: add customer credit analytics api -->
