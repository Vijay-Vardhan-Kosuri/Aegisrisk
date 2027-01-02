"""Audit logs, user notifications, and system settings APIs."""

from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ResourceNotFoundError
from app.database.session import get_db
from app.models.system import AuditLog, Notification, SystemSetting
from app.permissions.dependencies import (
    AuthenticatedUser,
    get_current_user,
    require_permissions,
)
from app.schemas.common import PaginatedResponse
from app.schemas.system import (
    AuditLogOut,
    NotificationOut,
    SystemSettingOut,
    SystemSettingUpdate,
)
from app.services.audit_service import log_audit_event

audit_router = APIRouter(prefix="/audit-logs", tags=["Audit Logs"])
notifications_router = APIRouter(prefix="/notifications", tags=["Notifications"])
settings_router = APIRouter(prefix="/settings", tags=["System Settings"])


@audit_router.get("", response_model=PaginatedResponse[AuditLogOut])
def list_audit_logs(
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    action: Optional[str] = None,
    resource_type: Optional[str] = None,
    username: Optional[str] = None,
    current_user: AuthenticatedUser = Depends(require_permissions("audit_logs:read")),
    db: Session = Depends(get_db),
) -> PaginatedResponse[AuditLogOut]:
    stmt = select(AuditLog).order_by(AuditLog.timestamp.desc(), AuditLog.id.desc())
    if action:
        stmt = stmt.where(AuditLog.action.ilike(f"%{action.strip()}%"))
    if resource_type:
        stmt = stmt.where(AuditLog.resource_type == resource_type)
    if username:
        stmt = stmt.where(AuditLog.username == username)

    rows = db.scalars(stmt).all()
    total = len(rows)
    start = (page - 1) * page_size
    return PaginatedResponse(
        items=[AuditLogOut.model_validate(a) for a in rows[start : start + page_size]],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=max(1, (total + page_size - 1) // page_size),
    )


@notifications_router.get("", response_model=List[NotificationOut])
def list_my_notifications(
    unread_only: bool = False,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> List[NotificationOut]:
    stmt = (
        select(Notification)
        .where(Notification.user_id == current_user.id)
        .order_by(Notification.created_at.desc())
    )
    if unread_only:
        stmt = stmt.where(Notification.is_read.is_(False))
    return [NotificationOut.model_validate(n) for n in db.scalars(stmt.limit(50)).all()]


@notifications_router.post("/{notification_id}/read", response_model=NotificationOut)
def mark_notification_read(
    notification_id: int,
    current_user: AuthenticatedUser = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> NotificationOut:
    notif = db.scalar(
        select(Notification).where(
            Notification.id == notification_id,
            Notification.user_id == current_user.id,
        )
    )
    if notif is None:
        raise ResourceNotFoundError("Notification not found")
    notif.is_read = True
    notif.read_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(notif)
    return NotificationOut.model_validate(notif)


@settings_router.get("", response_model=List[SystemSettingOut])
def list_settings(
    current_user: AuthenticatedUser = Depends(require_permissions("settings:read")),
    db: Session = Depends(get_db),
) -> List[SystemSettingOut]:
    return [
        SystemSettingOut.model_validate(s)
        for s in db.scalars(select(SystemSetting).order_by(SystemSetting.category, SystemSetting.key)).all()
    ]


@settings_router.put("/{key}", response_model=SystemSettingOut)
def update_setting(
    key: str,
    payload: SystemSettingUpdate,
    current_user: AuthenticatedUser = Depends(require_permissions("settings:manage")),
    db: Session = Depends(get_db),
) -> SystemSettingOut:
    setting = db.scalar(select(SystemSetting).where(SystemSetting.key == key))
    if setting is None:
        setting = SystemSetting(
            key=key,
            category="general",
            value_json=payload.value_json,
            description=payload.description,
            updated_by_user_id=current_user.id,
        )
        db.add(setting)
    else:
        setting.value_json = payload.value_json
        if payload.description is not None:
            setting.description = payload.description
        setting.updated_by_user_id = current_user.id

    log_audit_event(
        db,
        action="SYSTEM_SETTING_UPDATED",
        resource_type="system_setting",
        resource_id=key,
        user_id=current_user.id,
        username=current_user.username,
        metadata={"key": key},
    )
    db.commit()
    db.refresh(setting)
    return SystemSettingOut.model_validate(setting)
