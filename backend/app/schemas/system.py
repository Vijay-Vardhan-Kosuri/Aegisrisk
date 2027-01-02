"""Audit logs, notifications, and system settings schemas."""

from datetime import datetime
from typing import Any, Dict, Optional

from pydantic import BaseModel


class AuditLogOut(BaseModel):
    id: int
    event_id: str
    user_id: Optional[int] = None
    username: Optional[str] = None
    action: str
    resource_type: str
    resource_id: Optional[str] = None
    status: str
    ip_address: Optional[str] = None
    correlation_id: Optional[str] = None
    metadata_json: Dict[str, Any]
    timestamp: datetime

    model_config = {"from_attributes": True}


class NotificationOut(BaseModel):
    id: int
    user_id: int
    title: str
    message: str
    category: str
    severity: str
    resource_type: Optional[str] = None
    resource_id: Optional[str] = None
    is_read: bool
    read_at: Optional[datetime] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class SystemSettingOut(BaseModel):
    id: int
    key: str
    category: str
    value_json: Dict[str, Any]
    description: Optional[str] = None
    updated_at: datetime

    model_config = {"from_attributes": True}


class SystemSettingUpdate(BaseModel):
    value_json: Dict[str, Any]
    description: Optional[str] = None
