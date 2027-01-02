# Contributing Guidelines

1. **Branching Policy**: `main` is the only permanent base branch. Create short-lived feature branches from `main` (e.g., `feature/fraud-velocity-rule`) and open a Pull Request targeting `main`.
2. **Code Quality**:
   - Backend: Follow PEP 8, type hints, `ruff check`, and keep business logic in `app/services/`.
   - Frontend: Strict TypeScript (`npm run typecheck`), React Hook Form + Zod for forms, and reusable components.
3. **Security & Compliance**:
   - Enforce RBAC via `require_permissions(...)` and branch isolation via `enforce_branch_access(...)`.
   - Record state-changing actions in `audit_logs`.
   - Never log PII (PAN, phone, email, account numbers) or secrets.
4. **Testing**: Every PR must pass all 120 test files in CI.
