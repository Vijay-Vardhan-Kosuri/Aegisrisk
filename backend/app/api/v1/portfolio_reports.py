"""Executive dashboard, loan portfolio analytics, and financial risk reporting APIs."""

from datetime import date
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, Query
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.analytics.portfolio_service import (
    compute_dashboard_analytics,
    compute_portfolio_analytics,
    create_portfolio_snapshot,
)
from app.core.exceptions import ResourceNotFoundError
from app.database.session import get_db
from app.models.fraud_portfolio import RiskReport
from app.permissions.dependencies import (
    AuthenticatedUser,
    enforce_branch_access,
    require_permissions,
    resolve_branch_filter,
)
from app.reporting.report_service import export_report_bytes, generate_risk_report
from app.schemas.fraud_portfolio import (
    DashboardResponseOut,
    PortfolioAnalyticsOut,
    ReportGenerateRequest,
    RiskReportOut,
)

dashboard_router = APIRouter(prefix="/dashboard", tags=["Executive Dashboard"])
portfolio_router = APIRouter(prefix="/portfolio", tags=["Loan Portfolio"])
reports_router = APIRouter(prefix="/reports", tags=["Financial Reports"])


@dashboard_router.get("", response_model=DashboardResponseOut)
def get_executive_dashboard(
    branch_id: Optional[int] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    loan_category: Optional[str] = None,
    risk_level: Optional[str] = None,
    current_user: AuthenticatedUser = Depends(require_permissions("dashboard:read")),
    db: Session = Depends(get_db),
) -> DashboardResponseOut:
    effective_branch = resolve_branch_filter(current_user, branch_id)
    data = compute_dashboard_analytics(
        db,
        branch_id=effective_branch,
        start_date=start_date,
        end_date=end_date,
        loan_category=loan_category,
        risk_level=risk_level,
    )
    return DashboardResponseOut(**data)


@portfolio_router.get("", response_model=PortfolioAnalyticsOut)
def get_portfolio_analytics(
    branch_id: Optional[int] = None,
    loan_category: Optional[str] = None,
    period_start: Optional[date] = None,
    period_end: Optional[date] = None,
    current_user: AuthenticatedUser = Depends(require_permissions("portfolio:read")),
    db: Session = Depends(get_db),
) -> PortfolioAnalyticsOut:
    effective_branch = resolve_branch_filter(current_user, branch_id)
    data = compute_portfolio_analytics(
        db,
        branch_id=effective_branch,
        loan_category=loan_category,
        period_start=period_start,
        period_end=period_end,
    )
    return PortfolioAnalyticsOut(**data)


@portfolio_router.post("/snapshots", status_code=201)
def capture_portfolio_snapshot(
    branch_id: Optional[int] = None,
    current_user: AuthenticatedUser = Depends(require_permissions("portfolio:snapshot")),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    effective_branch = resolve_branch_filter(current_user, branch_id)
    snap = create_portfolio_snapshot(db, branch_id=effective_branch)
    return {
        "id": snap.id,
        "snapshot_date": snap.snapshot_date.isoformat(),
        "total_loans": snap.total_loans,
        "outstanding_principal": str(snap.outstanding_principal),
        "npa_ratio": snap.npa_ratio,
    }


@reports_router.get("", response_model=List[RiskReportOut])
def list_reports(
    report_type: Optional[str] = None,
    current_user: AuthenticatedUser = Depends(require_permissions("reports:read")),
    db: Session = Depends(get_db),
) -> List[RiskReportOut]:
    stmt = select(RiskReport).order_by(RiskReport.generated_at.desc())
    if not current_user.has_global_branch_scope:
        stmt = stmt.where(RiskReport.branch_id == current_user.branch_id)
    if report_type:
        stmt = stmt.where(RiskReport.report_type == report_type)
    return [RiskReportOut.model_validate(r) for r in db.scalars(stmt.limit(100)).all()]


@reports_router.post("/generate", status_code=201)
def generate_report(
    payload: ReportGenerateRequest,
    current_user: AuthenticatedUser = Depends(require_permissions("reports:generate")),
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    effective_branch = resolve_branch_filter(current_user, payload.branch_id)
    payload_scoped = payload.model_copy(update={"branch_id": effective_branch})
    result = generate_risk_report(db, payload=payload_scoped, current_user=current_user)
    return {
        "report": RiskReportOut.model_validate(result["report"]),
        "kpis": result["kpis"],
        "rows": result["rows"],
    }


@reports_router.get("/{report_id}/export")
def export_report(
    report_id: int,
    format: str = Query("csv", pattern="^(csv|xlsx|pdf)$"),
    current_user: AuthenticatedUser = Depends(require_permissions("reports:export")),
    db: Session = Depends(get_db),
) -> Response:
    report = db.get(RiskReport, report_id)
    if report is None:
        raise ResourceNotFoundError("Report not found")
    enforce_branch_access(current_user, report.branch_id)

    data, media_type, filename = export_report_bytes(
        db, report=report, export_format=format, current_user=current_user
    )
    return Response(
        content=data,
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
