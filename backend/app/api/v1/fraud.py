"""Fraud alerts, pattern scanning, and investigation workflow APIs."""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.exceptions import ResourceNotFoundError
from app.database.session import get_db
from app.fraud_detection.engine import (
    assign_fraud_alert,
    get_fraud_rules_config,
    run_fraud_detection_scan,
    update_fraud_alert_status,
)
from app.models.fraud_portfolio import FraudAlert, FraudInvestigation
from app.models.system import SystemSetting
from app.permissions.dependencies import (
    AuthenticatedUser,
    enforce_branch_access,
    require_permissions,
    resolve_branch_filter,
)
from app.schemas.common import PaginatedResponse
from app.schemas.fraud_portfolio import (
    FraudAlertDetailOut,
    FraudAlertOut,
    FraudAssignRequest,
    FraudInvestigationOut,
    FraudRulesConfig,
    FraudScanRequest,
    FraudStatusUpdateRequest,
)
from app.services.audit_service import log_audit_event

fraud_alerts_router = APIRouter(prefix="/fraud-alerts", tags=["Fraud Alerts"])
investigations_router = APIRouter(prefix="/investigations", tags=["Fraud Investigations"])


@fraud_alerts_router.get("", response_model=PaginatedResponse[FraudAlertOut])
def list_fraud_alerts(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[str] = None,
    severity: Optional[str] = None,
    branch_id: Optional[int] = None,
    current_user: AuthenticatedUser = Depends(require_permissions("fraud_alerts:read")),
    db: Session = Depends(get_db),
) -> PaginatedResponse[FraudAlertOut]:
    effective_branch = resolve_branch_filter(current_user, branch_id)
    stmt = select(FraudAlert).order_by(FraudAlert.fraud_score.desc(), FraudAlert.detected_at.desc())
    if effective_branch is not None:
        stmt = stmt.where(FraudAlert.branch_id == effective_branch)
    if status:
        stmt = stmt.where(FraudAlert.status == status)
    if severity:
        stmt = stmt.where(FraudAlert.severity == severity)

    rows = db.scalars(stmt).all()
    total = len(rows)
    start = (page - 1) * page_size
    return PaginatedResponse(
        items=[FraudAlertOut.model_validate(a) for a in rows[start : start + page_size]],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=max(1, (total + page_size - 1) // page_size),
    )


@fraud_alerts_router.post("/scan", response_model=List[FraudAlertOut], status_code=201)
def trigger_fraud_scan(
    payload: FraudScanRequest,
    current_user: AuthenticatedUser = Depends(require_permissions("fraud_alerts:detect")),
    db: Session = Depends(get_db),
) -> List[FraudAlertOut]:
    alerts = run_fraud_detection_scan(
        db,
        application_id=payload.application_id,
        customer_id=payload.customer_id,
        current_user=current_user,
    )
    return [FraudAlertOut.model_validate(a) for a in alerts]


@fraud_alerts_router.get("/rules", response_model=FraudRulesConfig)
def get_fraud_rules(
    current_user: AuthenticatedUser = Depends(require_permissions("fraud_alerts:read")),
    db: Session = Depends(get_db),
) -> FraudRulesConfig:
    return FraudRulesConfig(**get_fraud_rules_config(db))


@fraud_alerts_router.put("/rules", response_model=FraudRulesConfig)
def update_fraud_rules(
    payload: FraudRulesConfig,
    current_user: AuthenticatedUser = Depends(require_permissions("fraud_rules:configure")),
    db: Session = Depends(get_db),
) -> FraudRulesConfig:
    setting = db.scalar(select(SystemSetting).where(SystemSetting.key == "fraud_rules"))
    if setting is None:
        setting = SystemSetting(
            key="fraud_rules",
            category="fraud",
            value_json=payload.model_dump(),
            description="Configurable fraud detection rule thresholds",
            updated_by_user_id=current_user.id,
        )
        db.add(setting)
    else:
        setting.value_json = payload.model_dump()
        setting.updated_by_user_id = current_user.id

    log_audit_event(
        db,
        action="FRAUD_RULES_UPDATED",
        resource_type="system_setting",
        resource_id="fraud_rules",
        user_id=current_user.id,
        username=current_user.username,
        metadata=payload.model_dump(),
    )
    db.commit()
    return payload


@fraud_alerts_router.get("/{alert_id}", response_model=FraudAlertDetailOut)
def get_fraud_alert(
    alert_id: int,
    current_user: AuthenticatedUser = Depends(require_permissions("fraud_alerts:read")),
    db: Session = Depends(get_db),
) -> FraudAlertDetailOut:
    alert = db.scalars(
        select(FraudAlert)
        .options(joinedload(FraudAlert.investigations))
        .where(FraudAlert.id == alert_id)
    ).unique().first()
    if alert is None:
        raise ResourceNotFoundError("Fraud alert not found")
    enforce_branch_access(current_user, alert.branch_id)
    return FraudAlertDetailOut.model_validate(alert)


@fraud_alerts_router.post("/{alert_id}/assign", response_model=FraudAlertOut)
def assign_alert(
    alert_id: int,
    payload: FraudAssignRequest,
    current_user: AuthenticatedUser = Depends(require_permissions("fraud_alerts:investigate")),
    db: Session = Depends(get_db),
) -> FraudAlertOut:
    alert = db.get(FraudAlert, alert_id)
    if alert is None:
        raise ResourceNotFoundError("Fraud alert not found")
    enforce_branch_access(current_user, alert.branch_id)
    updated = assign_fraud_alert(
        db,
        alert_id=alert_id,
        investigator_id=payload.investigator_id,
        notes=payload.notes,
        current_user=current_user,
    )
    return FraudAlertOut.model_validate(updated)


@fraud_alerts_router.post("/{alert_id}/status", response_model=FraudAlertOut)
def update_alert_status(
    alert_id: int,
    payload: FraudStatusUpdateRequest,
    current_user: AuthenticatedUser = Depends(require_permissions("fraud_alerts:investigate")),
    db: Session = Depends(get_db),
) -> FraudAlertOut:
    alert = db.get(FraudAlert, alert_id)
    if alert is None:
        raise ResourceNotFoundError("Fraud alert not found")
    enforce_branch_access(current_user, alert.branch_id)
    updated = update_fraud_alert_status(
        db,
        alert_id=alert_id,
        new_status=payload.new_status,
        findings=payload.findings,
        current_user=current_user,
    )
    return FraudAlertOut.model_validate(updated)


@investigations_router.get("", response_model=List[FraudInvestigationOut])
def list_investigations(
    alert_id: Optional[int] = None,
    current_user: AuthenticatedUser = Depends(require_permissions("fraud_alerts:read")),
    db: Session = Depends(get_db),
) -> List[FraudInvestigationOut]:
    stmt = select(FraudInvestigation).order_by(FraudInvestigation.action_timestamp.desc())
    if alert_id is not None:
        stmt = stmt.where(FraudInvestigation.alert_id == alert_id)
    return [FraudInvestigationOut.model_validate(i) for i in db.scalars(stmt).all()]
