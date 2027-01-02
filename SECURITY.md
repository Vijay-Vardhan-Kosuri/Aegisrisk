# Security Policy

## Reporting a Vulnerability
Please report security issues privately to the platform security maintainers rather than opening a public issue.

## Security Controls Implemented
- **Authentication**: Bcrypt password hashing (12 rounds), JWT access/refresh tokens with JTI revocation on logout and password reset, and account lockout after 5 failed attempts.
- **Authorization**: Granular RBAC (8 roles, 55+ permissions), branch-level isolation, and segregation-of-duties checks preventing self-approval of loans.
- **Data Protection**: PII masking for non-privileged roles, sensitive key redaction in structured logs, file upload extension/size validation, and SQLAlchemy parameterized queries.
- **Auditability**: Append-only `audit_logs` table with correlation IDs (`X-Correlation-ID`).
