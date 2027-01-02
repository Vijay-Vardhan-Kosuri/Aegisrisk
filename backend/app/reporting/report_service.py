"""Financial risk reporting and PDF / CSV / Excel export service."""

import csv
import io
import uuid
from datetime import date, datetime, timezone
from typing import Any, Dict, List, Optional

from openpyxl import Workbook
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.analytics.portfolio_service import compute_portfolio_analytics
from app.models.customer import Customer
from app.models.fraud_portfolio import FraudAlert, RiskReport
from app.models.loan import LoanApplication, LoanBalance, LoanRepayment
from app.models.risk_ml import CreditRiskAssessment, DefaultPrediction
from app.permissions.dependencies import AuthenticatedUser
from app.schemas.fraud_portfolio import ReportGenerateRequest
from app.services.audit_service import log_audit_event


def _build_report_dataset(
    db: Session,
    *,
    report_type: str,
    branch_id: Optional[int],
    period_start: Optional[date],
    period_end: Optional[date],
    risk_level: Optional[str],
    loan_category: Optional[str],
) -> tuple[Dict[str, Any], List[Dict[str, Any]]]:
    """Build KPI summary and tabular records directly from database records."""
    rows: List[Dict[str, Any]] = []
    kpis: Dict[str, Any] = {}

    if report_type == "loan_default_prediction":
        preds = db.scalars(select(DefaultPrediction).order_by(DefaultPrediction.predicted_at.desc())).all()
        apps = {a.id: a for a in db.scalars(select(LoanApplication)).all()}
        for p in preds:
            app = apps.get(p.application_id)
            if branch_id and app and app.branch_id != branch_id:
                continue
            if risk_level and p.risk_classification != risk_level:
                continue
            rows.append({
                "application_number": app.application_number if app else str(p.application_id),
                "applicant_name": app.applicant_name if app else "",
                "model_version": p.model_version,
                "default_probability_pct": round(p.default_probability * 100, 2),
                "predicted_category": p.predicted_category,
                "risk_classification": p.risk_classification,
                "predicted_at": p.predicted_at.isoformat(),
            })
        avg_prob = round(sum(r["default_probability_pct"] for r in rows) / len(rows), 2) if rows else 0.0
        kpis = {"total_predictions": len(rows), "avg_default_probability_pct": avg_prob}

    elif report_type == "customer_credit_risk":
        assessments = db.scalars(select(CreditRiskAssessment).order_by(CreditRiskAssessment.assessed_at.desc())).all()
        customers = {c.id: c for c in db.scalars(select(Customer)).all()}
        for a in assessments:
            cust = customers.get(a.customer_id)
            if branch_id and cust and cust.branch_id != branch_id:
                continue
            if risk_level and a.risk_category != risk_level:
                continue
            rows.append({
                "customer_code": cust.customer_code if cust else str(a.customer_id),
                "customer_name": cust.full_name if cust else "",
                "dti_ratio_pct": float(a.dti_ratio),
                "credit_utilization_pct": float(a.credit_utilization_ratio),
                "risk_score": float(a.risk_score),
                "risk_category": a.risk_category,
                "grade": a.creditworthiness_grade,
                "assessed_at": a.assessed_at.isoformat(),
            })
        kpis = {
            "total_assessments": len(rows),
            "high_risk_count": sum(1 for r in rows if r["risk_category"] in {"High Risk", "Very High Risk"}),
        }

    elif report_type == "fraud_monitoring":
        stmt = select(FraudAlert).order_by(FraudAlert.detected_at.desc())
        if branch_id:
            stmt = stmt.where(FraudAlert.branch_id == branch_id)
        alerts = db.scalars(stmt).all()
        for al in alerts:
            rows.append({
                "alert_code": al.alert_code,
                "rule_name": al.rule_name,
                "severity": al.severity,
                "fraud_score": al.fraud_score,
                "status": al.status,
                "description": al.description,
                "detected_at": al.detected_at.isoformat(),
            })
        kpis = {
            "total_alerts": len(rows),
            "open_alerts": sum(1 for r in rows if r["status"] in {"New", "Under Investigation", "Escalated"}),
            "confirmed_fraud": sum(1 for r in rows if r["status"] == "Confirmed"),
        }

    elif report_type in {"loan_portfolio_performance", "branch_wise_risk", "non_performing_asset"}:
        analytics = compute_portfolio_analytics(
            db,
            branch_id=branch_id,
            loan_category=loan_category,
            period_start=period_start,
            period_end=period_end,
        )
        kpis = analytics["summary"]
        if report_type == "branch_wise_risk":
            rows = analytics["by_branch"]
        elif report_type == "non_performing_asset":
            balances = db.scalars(select(LoanBalance).where(LoanBalance.is_npa.is_(True))).all()
            apps = {a.id: a for a in db.scalars(select(LoanApplication)).all()}
            for b in balances:
                app = apps.get(b.application_id)
                if branch_id and app and app.branch_id != branch_id:
                    continue
                rows.append({
                    "application_number": app.application_number if app else str(b.application_id),
                    "applicant_name": app.applicant_name if app else "",
                    "disbursed_principal": float(b.disbursed_principal),
                    "outstanding_principal": float(b.outstanding_principal),
                    "overdue_amount": float(b.overdue_amount),
                    "days_past_due": b.days_past_due,
                })
        else:
            rows = analytics["by_category"]

    elif report_type == "loan_approval":
        stmt = select(LoanApplication).order_by(LoanApplication.application_date.desc())
        if branch_id:
            stmt = stmt.where(LoanApplication.branch_id == branch_id)
        if period_start:
            stmt = stmt.where(LoanApplication.application_date >= period_start)
        if period_end:
            stmt = stmt.where(LoanApplication.application_date <= period_end)
        apps = db.scalars(stmt).all()
        for app in apps:
            rows.append({
                "application_number": app.application_number,
                "applicant_name": app.applicant_name,
                "requested_amount": float(app.requested_amount),
                "approved_amount": float(app.approved_amount) if app.approved_amount else 0.0,
                "status": app.status,
                "application_date": app.application_date.isoformat(),
            })
        kpis = {
            "total_applications": len(rows),
            "approved": sum(1 for r in rows if r["status"] in {"Approved", "Disbursed", "Closed"}),
            "rejected": sum(1 for r in rows if r["status"] == "Rejected"),
        }

    elif report_type == "repayment_analysis":
        repayments = db.scalars(select(LoanRepayment).order_by(LoanRepayment.due_date.desc())).all()
        apps = {a.id: a for a in db.scalars(select(LoanApplication)).all()}
        for rep in repayments:
            app = apps.get(rep.application_id)
            if branch_id and app and app.branch_id != branch_id:
                continue
            rows.append({
                "application_number": app.application_number if app else str(rep.application_id),
                "installment_number": rep.installment_number,
                "due_date": rep.due_date.isoformat(),
                "principal_paid": float(rep.principal_paid),
                "interest_paid": float(rep.interest_paid),
                "total_amount": float(rep.total_amount),
                "payment_status": rep.payment_status,
                "days_past_due": rep.days_past_due,
            })
        kpis = {
            "total_repayments": len(rows),
            "total_collected": round(sum(r["total_amount"] for r in rows), 2),
        }

    return kpis, rows


def generate_risk_report(
    db: Session,
    *,
    payload: ReportGenerateRequest,
    current_user: AuthenticatedUser,
) -> Dict[str, Any]:
    """Generate and persist a RiskReport record with live KPIs and rows."""
    kpis, rows = _build_report_dataset(
        db,
        report_type=payload.report_type,
        branch_id=payload.branch_id,
        period_start=payload.period_start,
        period_end=payload.period_end,
        risk_level=payload.risk_level,
        loan_category=payload.loan_category,
    )

    now = datetime.now(timezone.utc)
    report_code = f"RPT-{now.strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
    title = payload.title or f"{payload.report_type.replace('_', ' ').title()} Report"

    report = RiskReport(
        report_code=report_code,
        report_type=payload.report_type,
        title=title,
        period_start=payload.period_start,
        period_end=payload.period_end,
        branch_id=payload.branch_id,
        filters_json={
            "risk_level": payload.risk_level,
            "loan_category": payload.loan_category,
        },
        summary_kpis=kpis,
        export_format="json",
        generated_by_user_id=current_user.id,
        generated_at=now,
    )
    db.add(report)
    log_audit_event(
        db,
        action="RISK_REPORT_GENERATED",
        resource_type="risk_report",
        resource_id=report_code,
        user_id=current_user.id,
        username=current_user.username,
        metadata={"report_type": payload.report_type, "row_count": len(rows)},
    )
    db.commit()
    db.refresh(report)
    return {"report": report, "kpis": kpis, "rows": rows}


def export_report_bytes(
    db: Session,
    *,
    report: RiskReport,
    export_format: str,
    current_user: AuthenticatedUser,
) -> tuple[bytes, str, str]:
    """Export a generated RiskReport into CSV, Excel (.xlsx), or PDF bytes."""
    kpis, rows = _build_report_dataset(
        db,
        report_type=report.report_type,
        branch_id=report.branch_id,
        period_start=report.period_start,
        period_end=report.period_end,
        risk_level=report.filters_json.get("risk_level"),
        loan_category=report.filters_json.get("loan_category"),
    )

    log_audit_event(
        db,
        action="RISK_REPORT_EXPORTED",
        resource_type="risk_report",
        resource_id=report.report_code,
        user_id=current_user.id,
        username=current_user.username,
        metadata={"export_format": export_format},
        commit=True,
    )

    headers = list(rows[0].keys()) if rows else ["message"]
    data_rows = [list(r.values()) for r in rows] if rows else [["No records matched filters"]]

    if export_format == "csv":
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["Report Code", report.report_code, "Generated At", report.generated_at.isoformat()])
        writer.writerow([])
        writer.writerow(headers)
        writer.writerows(data_rows)
        return buf.getvalue().encode("utf-8"), "text/csv", f"{report.report_code}.csv"

    if export_format == "xlsx":
        wb = Workbook()
        ws = wb.active
        ws.title = "Report"
        ws.append(["Title", report.title])
        ws.append(["Report Code", report.report_code])
        ws.append(["Generated At", report.generated_at.isoformat()])
        ws.append([])
        ws.append(headers)
        for r in data_rows:
            ws.append(r)
        out = io.BytesIO()
        wb.save(out)
        return (
            out.getvalue(),
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            f"{report.report_code}.xlsx",
        )

    # PDF export via ReportLab
    out = io.BytesIO()
    doc = SimpleDocTemplate(out, pagesize=landscape(A4))
    styles = getSampleStyleSheet()
    elements = [
        Paragraph(f"<b>{report.title}</b> ({report.report_code})", styles["Title"]),
        Paragraph(f"Generated: {report.generated_at.strftime('%Y-%m-%d %H:%M UTC')}", styles["Normal"]),
        Spacer(1, 12),
    ]
    table_data = [headers] + [[str(cell)[:32] for cell in r] for r in data_rows[:40]]
    table = Table(table_data, repeatRows=1)
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
            ]
        )
    )
    elements.append(table)
    doc.build(elements)
    return out.getvalue(), "application/pdf", f"{report.report_code}.pdf"
# PR 097: Implement financial risk reporting service
