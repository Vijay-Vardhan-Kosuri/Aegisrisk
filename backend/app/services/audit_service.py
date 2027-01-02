"""Append-only compliance audit logging service."""

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from sqlalchemy.orm import Session

from app.core.logging import correlation_id_ctx, get_logger
from app.models.system import AuditLog

logger = get_logger(__name__)


def log_audit_event(
    db: Session,
    *,
    action: str,
    resource_type: str,
    resource_id: Optional[str] = None,
    user_id: Optional[int] = None,
    username: Optional[str] = None,
    status: str = "SUCCESS",
    ip_address: Optional[str] = None,
    metadata: Optional[Dict[str, Any]] = None,
    commit: bool = False,
) -> AuditLog:
    """Record an immutable audit event in the audit_logs table."""
    event = AuditLog(
        event_id=f"EVT-{uuid.uuid4().hex[:16].upper()}",
        user_id=user_id,
        username=username,
        action=action,
        resource_type=resource_type,
        resource_id=str(resource_id) if resource_id is not None else None,
        status=status,
        ip_address=ip_address,
        correlation_id=correlation_id_ctx.get("-"),
        metadata_json=metadata or {},
        timestamp=datetime.now(timezone.utc),
    )
    db.add(event)
    if commit:
        db.commit()
        db.refresh(event)
    else:
        db.flush()

    logger.info(
        "audit_event_recorded",
        event_id=event.event_id,
        action=action,
        resource_type=resource_type,
        resource_id=event.resource_id,
        status=status,
        user_id=user_id,
    )
    return event
# PR 103: Implement centralized application audit logging
