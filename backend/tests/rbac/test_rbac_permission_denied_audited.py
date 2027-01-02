from sqlalchemy import select

from app.models.system import AuditLog


def test_permission_denied_creates_audit_log_entry(client, auth_headers, db_session):
    resp = client.get("/api/v1/settings", headers=auth_headers["loanofficer"])
    assert resp.status_code == 403

    denied = db_session.scalars(
        select(AuditLog).where(
            AuditLog.action == "PERMISSION_DENIED",
            AuditLog.username == "loanofficer",
        )
    ).all()
    assert len(denied) >= 1
# PR 030: Add RBAC audit tracking
