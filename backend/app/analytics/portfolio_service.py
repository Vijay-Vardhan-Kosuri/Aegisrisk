"""Database-backed executive dashboard and loan portfolio analytics calculations."""

from collections import defaultdict
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.auth import Branch
from app.models.customer import Customer
from app.models.fraud_portfolio import FraudAlert, PortfolioSnapshot
from app.models.loan import (
    LoanApplication,
    LoanBalance,
    LoanProduct,
    LoanRepayment,
)
from app.models.risk_ml import DefaultPrediction


def compute_dashboard_analytics(
    db: Session,
    *,
    branch_id: Optional[int] = None,
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    loan_category: Optional[str] = None,
    risk_level: Optional[str] = None,
) -> Dict[str, Any]:
    """Compute all Executive Dashboard KPIs and chart series from live DB records."""
    app_stmt = select(LoanApplication)
    if branch_id is not None:
        app_stmt = app_stmt.where(LoanApplication.branch_id == branch_id)
    if start_date is not None:
        app_stmt = app_stmt.where(LoanApplication.application_date >= start_date)
    if end_date is not None:
        app_stmt = app_stmt.where(LoanApplication.application_date <= end_date)

    applications = db.scalars(app_stmt).all()
    products = {p.id: p for p in db.scalars(select(LoanProduct)).all()}
    customers = {c.id: c for c in db.scalars(select(Customer)).all()}

    if loan_category:
        applications = [
            a
            for a in applications
            if products.get(a.product_id) and products[a.product_id].category == loan_category
        ]
    if risk_level:
        applications = [
            a
            for a in applications
            if customers.get(a.customer_id)
            and customers[a.customer_id].risk_classification == risk_level
        ]

    app_ids = {a.id for a in applications}
    balances = {
        b.application_id: b
        for b in db.scalars(select(LoanBalance)).all()
        if b.application_id in app_ids
    }

    total_apps = len(applications)
    approved_apps = sum(
        1 for a in applications if a.status in {"Approved", "Disbursed", "Closed"}
    )
    rejected_apps = sum(1 for a in applications if a.status == "Rejected")
    pending_apps = sum(
        1
        for a in applications
        if a.status in {"Draft", "Submitted", "Under Review", "Documents Required", "Risk Assessment"}
    )
    disbursed_apps = sum(1 for a in applications if a.status in {"Disbursed", "Closed"})

    total_disbursed = sum(
        (b.disbursed_principal for b in balances.values()), Decimal("0.00")
    )
    outstanding_balance = sum(
        (b.outstanding_principal for b in balances.values()), Decimal("0.00")
    )
    repaid_principal = sum(
        (b.repaid_principal for b in balances.values()), Decimal("0.00")
    )
    overdue_amount = sum(
        (b.overdue_amount for b in balances.values()), Decimal("0.00")
    )
    npa_amount = sum(
        (b.outstanding_principal for b in balances.values() if b.is_npa),
        Decimal("0.00"),
    )

    npa_ratio_pct = (
        round(float(npa_amount / outstanding_balance * 100), 2)
        if outstanding_balance > 0
        else 0.0
    )
    recovery_rate_pct = (
        round(float(repaid_principal / total_disbursed * 100), 2)
        if total_disbursed > 0
        else 0.0
    )

    preds = [
        p
        for p in db.scalars(select(DefaultPrediction)).all()
        if p.application_id in app_ids
    ]
    predicted_default_rate_pct = (
        round((sum(p.default_probability for p in preds) / len(preds)) * 100.0, 2)
        if preds
        else 0.0
    )

    # Portfolio risk exposure = outstanding balance of High Risk / Very High Risk customers
    portfolio_risk_exposure = Decimal("0.00")
    for a in applications:
        bal = balances.get(a.id)
        cust = customers.get(a.customer_id)
        if bal and cust and cust.risk_classification in {"High Risk", "Very High Risk"}:
            portfolio_risk_exposure += bal.outstanding_principal

    fraud_stmt = select(FraudAlert).where(
        FraudAlert.status.in_(["New", "Under Investigation", "Escalated"])
    )
    if branch_id is not None:
        fraud_stmt = fraud_stmt.where(FraudAlert.branch_id == branch_id)
    open_fraud_alerts = len(db.scalars(fraud_stmt).all())

    # Monthly trends
    monthly_map: Dict[str, Dict[str, Any]] = defaultdict(
        lambda: {"month": "", "total": 0, "approved": 0, "rejected": 0, "pending": 0}
    )
    for a in applications:
        m = a.application_date.strftime("%Y-%m")
        monthly_map[m]["month"] = m
        monthly_map[m]["total"] += 1
        if a.status in {"Approved", "Disbursed", "Closed"}:
            monthly_map[m]["approved"] += 1
        elif a.status == "Rejected":
            monthly_map[m]["rejected"] += 1
        else:
            monthly_map[m]["pending"] += 1
    monthly_trends = [monthly_map[k] for k in sorted(monthly_map.keys())]

    # Portfolio distribution by product category
    cat_map: Dict[str, Dict[str, Any]] = defaultdict(
        lambda: {"category": "", "count": 0, "outstanding": 0.0, "disbursed": 0.0}
    )
    for a in applications:
        prod = products.get(a.product_id)
        cat = prod.category if prod else "Other"
        bal = balances.get(a.id)
        cat_map[cat]["category"] = cat
        cat_map[cat]["count"] += 1
        if bal:
            cat_map[cat]["outstanding"] += float(bal.outstanding_principal)
            cat_map[cat]["disbursed"] += float(bal.disbursed_principal)

    # Risk category distribution
    risk_counts: Dict[str, int] = defaultdict(int)
    for a in applications:
        cust = customers.get(a.customer_id)
        rc = cust.risk_classification if cust else "Moderate Risk"
        risk_counts[rc] += 1
    risk_dist = [{"risk_category": k, "count": v} for k, v in risk_counts.items()]

    # Default prediction trends by month
    pred_month_map: Dict[str, List[float]] = defaultdict(list)
    for p in preds:
        m = p.predicted_at.strftime("%Y-%m")
        pred_month_map[m].append(p.default_probability * 100.0)
    pred_trends = [
        {
            "month": m,
            "avg_default_probability_pct": round(sum(vals) / len(vals), 2),
            "predictions_count": len(vals),
        }
        for m, vals in sorted(pred_month_map.items())
    ]

    # Repayment performance by month
    rep_stmt = select(LoanRepayment)
    repayments = [
        r for r in db.scalars(rep_stmt).all() if r.application_id in app_ids
    ]
    rep_month_map: Dict[str, Dict[str, Any]] = defaultdict(
        lambda: {"month": "", "principal_paid": 0.0, "interest_paid": 0.0, "total": 0.0}
    )
    for r in repayments:
        ref_d = r.payment_date or r.due_date
        m = ref_d.strftime("%Y-%m")
        rep_month_map[m]["month"] = m
        rep_month_map[m]["principal_paid"] += float(r.principal_paid)
        rep_month_map[m]["interest_paid"] += float(r.interest_paid)
        rep_month_map[m]["total"] += float(r.total_amount)
    repayment_performance = [rep_month_map[k] for k in sorted(rep_month_map.keys())]

    # High-risk customers list
    cust_ids_in_scope = {a.customer_id for a in applications}
    high_risk_customers = [
        {
            "id": c.id,
            "customer_code": c.customer_code,
            "name": c.full_name,
            "internal_credit_score": c.internal_credit_score,
            "risk_classification": c.risk_classification,
            "segment": c.segment,
        }
        for c in customers.values()
        if c.id in cust_ids_in_scope
        and c.risk_classification in {"High Risk", "Very High Risk"}
    ][:10]

    # Product performance
    prod_perf = [
        {
            "category": v["category"],
            "applications": v["count"],
            "disbursed": round(v["disbursed"], 2),
            "outstanding": round(v["outstanding"], 2),
        }
        for v in cat_map.values()
    ]

    return {
        "kpis": {
            "total_applications": total_apps,
            "approved_applications": approved_apps,
            "rejected_applications": rejected_apps,
            "pending_applications": pending_apps,
            "disbursed_applications": disbursed_apps,
            "total_disbursements": total_disbursed,
            "outstanding_loan_balance": outstanding_balance,
            "repaid_principal": repaid_principal,
            "overdue_amount": overdue_amount,
            "npa_amount": npa_amount,
            "npa_ratio_pct": npa_ratio_pct,
            "predicted_default_rate_pct": predicted_default_rate_pct,
            "portfolio_risk_exposure": portfolio_risk_exposure,
            "open_fraud_alerts": open_fraud_alerts,
            "recovery_rate_pct": recovery_rate_pct,
        },
        "monthly_application_trends": monthly_trends,
        "approval_rejection_trends": monthly_trends,
        "portfolio_distribution": prod_perf,
        "risk_category_distribution": risk_dist,
        "default_prediction_trends": pred_trends,
        "repayment_performance": repayment_performance,
        "high_risk_customers": high_risk_customers,
        "loan_product_performance": prod_perf,
    }


def compute_portfolio_analytics(
    db: Session,
    *,
    branch_id: Optional[int] = None,
    loan_category: Optional[str] = None,
    period_start: Optional[date] = None,
    period_end: Optional[date] = None,
) -> Dict[str, Any]:
    """Compute reconciled portfolio analytics across branches, products, segments, and maturity."""
    dash = compute_dashboard_analytics(
        db,
        branch_id=branch_id,
        start_date=period_start,
        end_date=period_end,
        loan_category=loan_category,
    )

    app_stmt = select(LoanApplication)
    if branch_id is not None:
        app_stmt = app_stmt.where(LoanApplication.branch_id == branch_id)
    apps = db.scalars(app_stmt).all()
    products = {p.id: p for p in db.scalars(select(LoanProduct)).all()}
    branches = {b.id: b for b in db.scalars(select(Branch)).all()}
    customers = {c.id: c for c in db.scalars(select(Customer)).all()}
    balances = {b.application_id: b for b in db.scalars(select(LoanBalance)).all()}

    if loan_category:
        apps = [
            a
            for a in apps
            if products.get(a.product_id) and products[a.product_id].category == loan_category
        ]

    performing_amt = 0.0
    npa_amt = 0.0
    defaulted_amt = 0.0

    by_branch_map: Dict[int, Dict[str, Any]] = defaultdict(
        lambda: {"branch_name": "", "loans": 0, "disbursed": 0.0, "outstanding": 0.0, "npa": 0.0}
    )
    by_seg_map: Dict[str, Dict[str, Any]] = defaultdict(
        lambda: {"segment": "", "loans": 0, "outstanding": 0.0}
    )
    by_risk_map: Dict[str, Dict[str, Any]] = defaultdict(
        lambda: {"risk_level": "", "loans": 0, "outstanding": 0.0}
    )
    maturity_map: Dict[str, int] = {
        "<= 12 Months": 0,
        "13 - 36 Months": 0,
        "37 - 60 Months": 0,
        "> 60 Months": 0,
    }

    for a in apps:
        bal = balances.get(a.id)
        if bal is None:
            continue
        out_f = float(bal.outstanding_principal)
        disb_f = float(bal.disbursed_principal)

        if bal.is_npa:
            npa_amt += out_f
        else:
            performing_amt += out_f
        if bal.is_defaulted:
            defaulted_amt += out_f

        br = branches.get(a.branch_id)
        by_branch_map[a.branch_id]["branch_name"] = br.name if br else f"Branch {a.branch_id}"
        by_branch_map[a.branch_id]["loans"] += 1
        by_branch_map[a.branch_id]["disbursed"] += disb_f
        by_branch_map[a.branch_id]["outstanding"] += out_f
        if bal.is_npa:
            by_branch_map[a.branch_id]["npa"] += out_f

        cust = customers.get(a.customer_id)
        seg = cust.segment if cust else "Retail"
        by_seg_map[seg]["segment"] = seg
        by_seg_map[seg]["loans"] += 1
        by_seg_map[seg]["outstanding"] += out_f

        rc = cust.risk_classification if cust else "Moderate Risk"
        by_risk_map[rc]["risk_level"] = rc
        by_risk_map[rc]["loans"] += 1
        by_risk_map[rc]["outstanding"] += out_f

        if a.tenure_months <= 12:
            maturity_map["<= 12 Months"] += 1
        elif a.tenure_months <= 36:
            maturity_map["13 - 36 Months"] += 1
        elif a.tenure_months <= 60:
            maturity_map["37 - 60 Months"] += 1
        else:
            maturity_map["> 60 Months"] += 1

    kpis = dash["kpis"]
    summary = {
        "total_portfolio_loans": kpis["disbursed_applications"],
        "total_disbursed": float(kpis["total_disbursements"]),
        "outstanding_principal": float(kpis["outstanding_loan_balance"]),
        "repaid_principal": float(kpis["repaid_principal"]),
        "overdue_amount": float(kpis["overdue_amount"]),
        "defaulted_amount": round(defaulted_amt, 2),
        "npa_amount": float(kpis["npa_amount"]),
        "npa_ratio_pct": kpis["npa_ratio_pct"],
    }

    return {
        "summary": summary,
        "performing_vs_npa": [
            {"status": "Performing", "amount": round(performing_amt, 2)},
            {"status": "Non-Performing (NPA)", "amount": round(npa_amt, 2)},
        ],
        "by_category": dash["portfolio_distribution"],
        "by_risk_level": list(by_risk_map.values()),
        "by_branch": list(by_branch_map.values()),
        "by_customer_segment": list(by_seg_map.values()),
        "monthly_repayment_trends": dash["repayment_performance"],
        "maturity_distribution": [
            {"bucket": k, "count": v} for k, v in maturity_map.items()
        ],
    }


def create_portfolio_snapshot(
    db: Session,
    *,
    branch_id: Optional[int] = None,
) -> PortfolioSnapshot:
    """Persist a point-in-time portfolio snapshot."""
    analytics = compute_portfolio_analytics(db, branch_id=branch_id)
    s = analytics["summary"]
    total_disb = Decimal(str(s["total_disbursed"]))
    default_rate = (
        round((s["defaulted_amount"] / s["total_disbursed"]) * 100.0, 2)
        if s["total_disbursed"] > 0
        else 0.0
    )
    snap = PortfolioSnapshot(
        snapshot_date=date.today(),
        branch_id=branch_id,
        total_loans=s["total_portfolio_loans"],
        total_disbursed=total_disb,
        outstanding_principal=Decimal(str(s["outstanding_principal"])),
        repaid_principal=Decimal(str(s["repaid_principal"])),
        overdue_amount=Decimal(str(s["overdue_amount"])),
        npa_amount=Decimal(str(s["npa_amount"])),
        npa_ratio=s["npa_ratio_pct"],
        default_rate=default_rate,
        created_at=datetime.now(timezone.utc),
    )
    db.add(snap)
    db.commit()
    db.refresh(snap)
    return snap
# PR 096: Implement portfolio analytics API
