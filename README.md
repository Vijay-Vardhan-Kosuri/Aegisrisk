# AegisRisk — Banking & Credit Risk Analytics Platform

A production-oriented **Banking & Credit Risk Analytics Platform** built with **FastAPI**, **PostgreSQL / SQLAlchemy**, **Scikit-learn**, and **React + TypeScript** to evaluate loan applications, assess borrower creditworthiness, identify fraud patterns, predict loan defaults, monitor portfolio health, and generate regulatory-ready financial risk reports.

---

## Problem Statement

Banks, Non-Banking Financial Companies (NBFCs), and digital lenders require a unified, auditable platform that enforces strict segregation of duties (RBAC), deterministic financial risk calculations, explainable machine learning default predictions, and real-time portfolio reconciliation rather than disconnected spreadsheets or static dashboards.

## Key Features

1. **Executive Risk Dashboard**: Real-time KPIs (applications, approvals, disbursements, outstanding balance, NPA ratio, predicted default rate, risk exposure, fraud alerts, recovery rate) with interactive Recharts visualizations and branch/category/date/risk filters.
2. **Loan Application Management**: End-to-end lifecycle (`Draft` → `Submitted` → `Under Review` → `Documents Required` → `Risk Assessment` → `Approved`/`Rejected` → `Disbursed` → `Closed`), document uploads, officer assignment, internal review notes, and transactional repayment ledger.
3. **Credit Risk Assessment Engine**: Deterministic evaluation of DTI (`(Monthly Debt Obligations / Gross Monthly Income) × 100`), Credit Utilization (`(Outstanding Credit / Total Available Credit) × 100`), payment history, employment stability, and previous defaults with configurable thresholds.
4. **ML Loan Default Prediction**: Scikit-learn classification pipelines (Logistic Regression, Decision Tree, Random Forest, Gradient Boosting) with preprocessing, cross-validation, hyperparameter tuning, calibration metrics, Joblib persistence, and model version registry.
5. **Customer Credit Score Analysis**: Internal analytical credit score (300–900, explicitly labeled for demonstration only) with historical trend tracking and credit line breakdowns.
6. **Fraud Pattern Identification**: Configurable rule engine detecting repeated applications, duplicate PAN/tax IDs, shared contact info, income discrepancies, unusual loan-to-income ratios, repeated rejections, and missed repayments with full investigation workflows.
7. **Loan Portfolio Performance**: Reconciled principal/interest/overdue/NPA analytics across branches, loan products, customer segments, and maturity buckets.
8. **Financial Risk Reporting**: 8 report categories with database-backed filtering and PDF, CSV, and Excel (`.xlsx`) exports.
9. **Enterprise RBAC & Compliance Audit Trail**: 8 roles, 55+ granular permissions, branch-level data isolation, segregation of duties (preventing self-approval), PII masking, and append-only `audit_logs`.

---

## Technology Stack

- **Frontend**: React 18, TypeScript, Vite, React Router, Tailwind CSS, Recharts, React Hook Form, Zod, TanStack Query, Axios
- **Backend**: Python, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic, Pandas, NumPy, Scikit-learn, Joblib, ReportLab, OpenPyXL, Structlog
- **Database**: PostgreSQL 16 (with SQLite supported for local quickstart & isolated tests)
- **Testing**: Pytest, HTTPX, Vitest, React Testing Library (120 executable test files)
- **Infrastructure**: Docker, Docker Compose, GitHub Actions CI/CD

---

## Local Host Installation & Startup Commands

### 1. Backend Setup (Windows PowerShell)

```powershell
cd banking-credit-risk-platform
python -m venv backend\.venv
backend\.venv\Scripts\pip.exe install --prefer-binary -r backend\requirements.txt
copy .env.example .env
```

### 2. Database Migration & Synthetic Data Seeding

```powershell
cd backend
.\.venv\Scripts\python.exe -m alembic upgrade head
.\.venv\Scripts\python.exe -m app.database.seed
```

### 3. Train an Additional ML Model via CLI (Optional)

```powershell
python ml\training\train_cli.py --algorithm gradient_boosting
```

### 4. Start Backend API Server

```powershell
cd backend
.\.venv\Scripts\uvicorn.exe app.main:app --host 0.0.0.0 --port 8000 --reload
```

API docs available at: `http://localhost:8000/docs`

### 5. Start Frontend Development Server

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

Frontend UI available at: `http://localhost:5173`

---

## Docker Compose Deployment

```bash
docker compose up --build
```

- Frontend: `http://localhost:3000`
- Backend API: `http://localhost:8000/docs`
- PostgreSQL: `localhost:5432`

---

## Running the 120-File Test Suite

```powershell
# Backend (115 test files)
cd backend
.\.venv\Scripts\pytest.exe --cov=app --cov-report=term-missing

# Frontend (5 test files)
cd frontend
npm.cmd run test
```

---

## Sample Demonstration Credentials

All seeded accounts use password: **`BankRisk@2026`** (for local demonstration only):

| Role | Username | Scope |
|---|---|---|
| Super Admin | `superadmin` | Global (All Branches) |
| Bank Administrator | `bankadmin` | Mumbai HQ |
| Risk Manager | `riskmanager` | Global |
| Loan Officer | `loanofficer` | Mumbai HQ |
| Loan Officer (Delhi) | `loanofficer_del` | Delhi NCR |
| Credit Analyst | `creditanalyst` | Mumbai HQ |
| Fraud Investigator | `fraudinvestigator` | Mumbai HQ |
| Auditor | `auditor` | Global (Read-Only) |
| Management / Executive | `executive` | Global |

---

## Known Limitations

- The demonstration environment uses reproducible synthetic borrower and loan data.
- Internal analytical credit scores (300–900) are for demonstration only and do not represent official CIBIL, Experian, Equifax, or CRIF bureau scores.
- In-memory rate limiting is single-process; multi-worker production deployments should back rate limiting with Redis.
