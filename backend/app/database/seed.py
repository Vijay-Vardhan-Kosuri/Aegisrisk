"""Reproducible synthetic demonstration data seeder for the Banking & Credit Risk Platform."""

import random
import uuid
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.database.base import Base
from app.database.session import SessionLocal, engine
from app.fraud_detection.engine import DEFAULT_FRAUD_RULES, run_fraud_detection_scan
from app.ml.predictor import predict_default_for_application
from app.ml.trainer import train_and_register_model
from app.models.auth import Branch, Permission, Role, RolePermission, User, UserRole
from app.models.customer import (
    CreditHistory,
    CreditScoreHistory,
    Customer,
    CustomerEmployment,
    CustomerFinancialProfile,
)
from app.models.loan import (
    LoanApplication,
    LoanApproval,
    LoanBalance,
    LoanDisbursement,
    LoanProduct,
    LoanRepayment,
    LoanStatusHistory,
)
from app.models.risk_ml import MLModel
from app.models.system import Notification, SystemSetting
from app.permissions.catalog import PERMISSION_DEFINITIONS, ROLE_DEFINITIONS
from app.permissions.dependencies import AuthenticatedUser
from app.services.credit_risk_service import DEFAULT_RISK_THRESHOLDS, evaluate_credit_risk
from app.services.credit_score_service import INTERNAL_SCORE_DISCLAIMER, classify_score_band

DEMO_PASSWORD = "BankRisk@2026"


def seed_rbac_and_branches(db: Session) -> dict:
    """Seed permissions, 8 roles, branches, and sample users."""
    perm_map: dict[str, Permission] = {}
    for code, module, action, desc in PERMISSION_DEFINITIONS:
        p = db.scalar(select(Permission).where(Permission.code == code))
        if p is None:
            p = Permission(code=code, module=module, action=action, description=desc)
            db.add(p)
            db.flush()
        perm_map[code] = p

    role_map: dict[str, Role] = {}
    for role_name, cfg in ROLE_DEFINITIONS.items():
        r = db.scalar(select(Role).where(Role.name == role_name))
        if r is None:
            r = Role(
                name=role_name,
                slug=str(cfg["slug"]),
                description=str(cfg["description"]),
                is_system=True,
            )
            db.add(r)
            db.flush()
            for pcode in cfg["permissions"]:  # type: ignore[attr-defined]
                if pcode in perm_map:
                    db.add(RolePermission(role_id=r.id, permission_id=perm_map[pcode].id))
        role_map[role_name] = r

    branch_specs = [
        ("MUM-HQ", "Mumbai Corporate HQ", "Mumbai", "Maharashtra", "West", "AEGS0000001"),
        ("DEL-NCR", "Delhi Connaught Place", "New Delhi", "Delhi", "North", "AEGS0000002"),
        ("BLR-TECH", "Bengaluru Koramangala", "Bengaluru", "Karnataka", "South", "AEGS0000003"),
        ("CHN-MAIN", "Chennai Anna Salai", "Chennai", "Tamil Nadu", "South", "AEGS0000004"),
    ]
    branches: list[Branch] = []
    for code, name, city, state, region, ifsc in branch_specs:
        b = db.scalar(select(Branch).where(Branch.code == code))
        if b is None:
            b = Branch(
                code=code,
                name=name,
                city=city,
                state=state,
                region=region,
                ifsc_code=ifsc,
                address=f"Financial District, {city}",
                phone="+91-22-40001000",
                is_active=True,
            )
            db.add(b)
            db.flush()
        branches.append(b)

    user_specs = [
        ("superadmin", "superadmin@aegisrisk.demo", "Arjun Mehta", "Super Admin", branches[0].id, True),
        ("bankadmin", "bankadmin@aegisrisk.demo", "Priya Nair", "Bank Administrator", branches[0].id, False),
        ("riskmanager", "riskmanager@aegisrisk.demo", "Vikramaditya Rao", "Risk Manager", branches[0].id, False),
        ("loanofficer", "loanofficer@aegisrisk.demo", "Sneha Kulkarni", "Loan Officer", branches[0].id, False),
        ("loanofficer_del", "loanofficer.del@aegisrisk.demo", "Rohan Sharma", "Loan Officer", branches[1].id, False),
        ("creditanalyst", "creditanalyst@aegisrisk.demo", "Ananya Iyer", "Credit Analyst", branches[0].id, False),
        ("fraudinvestigator", "fraud@aegisrisk.demo", "Karthik Verma", "Fraud Investigator", branches[0].id, False),
        ("auditor", "auditor@aegisrisk.demo", "Meera Deshmukh", "Auditor", branches[0].id, False),
        ("executive", "executive@aegisrisk.demo", "Siddharth Kapoor", "Management / Executive", branches[0].id, False),
    ]
    users: dict[str, User] = {}
    hashed_pw = hash_password(DEMO_PASSWORD)
    for idx, (uname, email, fname, rname, bid, is_su) in enumerate(user_specs, start=1):
        u = db.scalar(select(User).where(User.username == uname))
        if u is None:
            u = User(
                username=uname,
                email=email,
                full_name=fname,
                hashed_password=hashed_pw,
                employee_id=f"EMP-{1000 + idx}",
                phone=f"+91-98200{10000 + idx}",
                branch_id=bid,
                is_active=True,
                is_superuser=is_su,
            )
            db.add(u)
            db.flush()
            db.add(UserRole(user_id=u.id, role_id=role_map[rname].id, branch_id=bid))
        users[uname] = u

    # System Settings
    for key, cat, val, desc in [
        ("risk_thresholds", "credit_risk", DEFAULT_RISK_THRESHOLDS, "Credit risk scoring thresholds"),
        ("fraud_rules", "fraud", DEFAULT_FRAUD_RULES, "Configurable fraud detection thresholds"),
    ]:
        if db.scalar(select(SystemSetting).where(SystemSetting.key == key)) is None:
            db.add(SystemSetting(key=key, category=cat, value_json=val, description=desc))

    db.commit()
    return {"branches": branches, "users": users}


def seed_demo_banking_data(db: Session) -> None:
    """Seed synthetic loan products, customers, loans, repayments, ML model, and fraud alerts."""
    if db.scalar(select(Customer)) is not None:
        return

    rng = random.Random(2026)
    ctx = seed_rbac_and_branches(db)
    branches: list[Branch] = ctx["branches"]
    users: dict[str, User] = ctx["users"]
    admin_user = users["superadmin"]
    analyst_user = users["creditanalyst"]
    officer_user = users["loanofficer"]

    # Loan Products
    product_specs = [
        ("HL-STD", "Home Advantage Loan", "Home", Decimal("500000"), Decimal("50000000"), 24, 360, Decimal("8.65"), True),
        ("PL-EXP", "Personal Express Loan", "Personal", Decimal("50000"), Decimal("4000000"), 6, 72, Decimal("12.40"), False),
        ("BL-SME", "SME Business Term Loan", "Business", Decimal("200000"), Decimal("25000000"), 12, 120, Decimal("13.50"), True),
        ("AL-PRM", "Auto Prime Loan", "Auto", Decimal("150000"), Decimal("7500000"), 12, 84, Decimal("9.50"), True),
        ("WC-FIN", "Working Capital Line", "Working Capital", Decimal("300000"), Decimal("20000000"), 6, 60, Decimal("14.20"), False),
    ]
    products: list[LoanProduct] = []
    for code, name, cat, min_a, max_a, min_t, max_t, rate, col in product_specs:
        p = LoanProduct(
            code=code,
            name=name,
            category=cat,
            description=f"Standard {cat} lending facility",
            min_amount=min_a,
            max_amount=max_a,
            min_tenure_months=min_t,
            max_tenure_months=max_t,
            base_interest_rate=rate,
            processing_fee_pct=Decimal("1.00"),
            collateral_required=col,
            is_active=True,
        )
        db.add(p)
        db.flush()
        products.append(p)

    # 24 Synthetic Customers
    first_names = ["Aarav", "Vivaan", "Aditya", "Diya", "Isha", "Neha", "Rohan", "Kavya", "Manish", "Pooja", "Nikhil", "Tanvi"]
    last_names = ["Patel", "Sharma", "Reddy", "Nair", "Joshi", "Verma", "Gupta", "Bose", "Menon", "Rao", "Kapoor", "Sinha"]
    emp_types = ["Salaried", "Self-Employed", "Business Owner", "Professional"]
    segments = ["Retail", "Salaried", "SME", "HNI"]

    customers: list[Customer] = []
    for i in range(24):
        branch = branches[i % len(branches)]
        fn = first_names[i % len(first_names)]
        ln = last_names[(i * 3) % len(last_names)]
        score = rng.choice([795, 760, 725, 690, 645, 585, 520])
        risk_cls = (
            "Low Risk" if score >= 750 else ("Moderate Risk" if score >= 660 else ("High Risk" if score >= 560 else "Very High Risk"))
        )
        pan = f"ABCDE{1000 + i}F"
        # Introduce 1 intentional duplicate PAN/phone anomaly for fraud detection demonstration
        phone = "+91-9811100001" if i in (20, 21) else f"+91-98111{10000 + i}"
        if i == 22:
            pan = "ABCDE1002F"

        cust = Customer(
            customer_code=f"CUST-{1001 + i}",
            branch_id=branch.id,
            first_name=fn,
            last_name=ln,
            date_of_birth=date(1975 + (i % 22), (i % 12) + 1, (i % 25) + 1),
            gender="Female" if i % 2 == 1 else "Male",
            email=f"{fn.lower()}.{ln.lower()}.{i}@synthetic.demo",
            phone=phone,
            pan_number=pan,
            national_id_last4=f"{4000 + i}",
            address_line1=f"{100 + i} MG Road",
            city=branch.city,
            state=branch.state,
            postal_code=f"4000{10 + i}",
            country="India",
            segment=segments[i % len(segments)],
            internal_credit_score=score,
            risk_classification=risk_cls,
            kyc_verified=True,
            is_active=True,
            created_by=officer_user.id,
        )
        db.add(cust)
        db.flush()

        annual_inc = Decimal(str(rng.choice([480000, 750000, 1200000, 1850000, 3200000])))
        monthly_inc = (annual_inc / Decimal("12")).quantize(Decimal("0.01"))
        db.add(
            CustomerEmployment(
                customer_id=cust.id,
                employment_type=emp_types[i % len(emp_types)],
                employer_name=f"SynthCorp {i + 1} Pvt Ltd",
                industry="Financial & Tech Services",
                designation="Senior Specialist",
                employment_duration_months=rng.randint(8, 120),
                annual_income=annual_inc,
                monthly_income=monthly_inc,
                other_income_monthly=Decimal("0.00"),
                income_verified=True,
            )
        )

        avail_credit = Decimal(str(rng.choice([200000, 400000, 800000, 1500000])))
        out_credit = (avail_credit * Decimal(str(round(rng.uniform(0.12, 0.88), 2)))).quantize(Decimal("0.01"))
        debt_obl = (monthly_inc * Decimal(str(round(rng.uniform(0.10, 0.58), 2)))).quantize(Decimal("0.01"))
        db.add(
            CustomerFinancialProfile(
                customer_id=cust.id,
                monthly_debt_obligations=debt_obl,
                existing_liabilities=debt_obl * Decimal("18"),
                total_available_credit=avail_credit,
                outstanding_credit=out_credit,
                liquid_assets=annual_inc * Decimal("0.4"),
                dependents_count=i % 4,
                home_ownership="Owned" if i % 3 == 0 else "Rented",
            )
        )

        has_def = score < 550
        late_12m = 3 if score < 600 else (1 if score < 700 else 0)
        db.add(
            CreditHistory(
                customer_id=cust.id,
                account_type="Personal Loan" if i % 2 == 0 else "Credit Card",
                institution_name="Demo National Bank",
                credit_limit=avail_credit,
                current_balance=out_credit,
                monthly_emi=debt_obl,
                opened_date=date(2022, 3, 15),
                account_status="Delinquent" if has_def else "Active",
                days_past_due=95 if has_def else 0,
                late_payments_12m=late_12m,
                on_time_payment_ratio=Decimal("74.00") if has_def else Decimal("98.50"),
                has_defaulted=has_def,
            )
        )
        db.add(
            CreditScoreHistory(
                customer_id=cust.id,
                internal_score=score,
                previous_score=score - 12,
                score_band=classify_score_band(score),
                change_reason="Initial synthetic baseline",
                disclaimer=INTERNAL_SCORE_DISCLAIMER,
                recorded_at=datetime.now(timezone.utc) - timedelta(days=30),
                recorded_by=analyst_user.id,
            )
        )
        customers.append(cust)

    db.flush()

    # Train initial ML model
    if db.scalar(select(MLModel)) is None:
        train_and_register_model(
            db,
            algorithm="random_forest",
            model_name="Default Predictor RF Baseline",
            tune_hyperparameters=False,
            activate_on_completion=True,
            trained_by_user_id=admin_user.id,
            trained_by_username=admin_user.username,
            notes="Initial seeded baseline model trained on synthetic loan dataset",
        )

    auth_admin = AuthenticatedUser(
        user=admin_user, roles={"Super Admin"}, permissions=set(), branch_id=admin_user.branch_id, jti="seed"
    )

    # Create 28 Loan Applications across statuses & months
    statuses = [
        "Disbursed", "Disbursed", "Disbursed", "Disbursed", "Disbursed",
        "Disbursed", "Disbursed", "Disbursed", "Approved", "Approved",
        "Under Review", "Risk Assessment", "Submitted", "Documents Required",
        "Rejected", "Rejected", "Closed", "Draft",
    ]
    today = date.today()
    created_apps: list[LoanApplication] = []
    for i in range(28):
        cust = customers[i % len(customers)]
        prod = products[i % len(products)]
        status = statuses[i % len(statuses)]
        req_amt = max(prod.min_amount, min(prod.max_amount, Decimal(str(rng.choice([250000, 600000, 1250000, 2800000])))))
        if i == 23:
            # Unusual high loan amount to trigger fraud rule
            req_amt = prod.max_amount
        tenure = max(prod.min_tenure_months, min(prod.max_tenure_months, rng.choice([24, 36, 48, 60, 120])))
        app_date = today - timedelta(days=rng.randint(5, 160))

        app = LoanApplication(
            application_number=f"LN-2026-{1001 + i}",
            customer_id=cust.id,
            branch_id=cust.branch_id,
            product_id=prod.id,
            applicant_name=cust.full_name,
            date_of_birth=cust.date_of_birth,
            employment_type=cust.employment.employment_type,
            annual_income=cust.employment.annual_income,
            monthly_income=cust.employment.monthly_income,
            existing_liabilities=cust.financial_profile.existing_liabilities,
            existing_credit_obligations=cust.financial_profile.monthly_debt_obligations,
            employment_duration_months=cust.employment.employment_duration_months,
            requested_amount=req_amt,
            approved_amount=req_amt if status in {"Approved", "Disbursed", "Closed"} else None,
            tenure_months=tenure,
            interest_rate=prod.base_interest_rate,
            loan_purpose=f"{prod.category} financing",
            application_date=app_date,
            status=status,
            assigned_officer_id=officer_user.id,
            created_by=officer_user.id,
            submitted_at=datetime.now(timezone.utc) - timedelta(days=10),
        )
        db.add(app)
        db.flush()

        db.add(
            LoanStatusHistory(
                application_id=app.id,
                from_status=None,
                to_status=status,
                changed_by_user_id=officer_user.id,
                reason="Seeded demonstration application",
                changed_at=datetime.now(timezone.utc),
            )
        )

        if status in {"Approved", "Disbursed", "Closed", "Rejected"}:
            db.add(
                LoanApproval(
                    application_id=app.id,
                    decision="Rejected" if status == "Rejected" else "Approved",
                    approved_amount=app.approved_amount,
                    approved_interest_rate=app.interest_rate,
                    approved_tenure_months=app.tenure_months,
                    decided_by_user_id=users["riskmanager"].id,
                    decision_timestamp=datetime.now(timezone.utc) - timedelta(days=5),
                    rationale="Credit committee review completed",
                )
            )

        if status in {"Disbursed", "Closed"}:
            disb_amt = app.approved_amount or app.requested_amount
            db.add(
                LoanDisbursement(
                    application_id=app.id,
                    disbursement_reference=f"DISB-SEED-{1001 + i}",
                    disbursed_amount=disb_amt,
                    disbursement_date=app_date + timedelta(days=3),
                    payment_mode="NEFT",
                    destination_account_last4=f"{7000 + i}",
                    disbursed_by_user_id=users["bankadmin"].id,
                    status="Completed",
                )
            )
            is_npa = i in (1, 6)
            is_def = i == 6
            repaid = disb_amt if status == "Closed" else (disb_amt * Decimal("0.22")).quantize(Decimal("0.01"))
            outstanding = disb_amt - repaid
            overdue = (disb_amt * Decimal("0.08")).quantize(Decimal("0.01")) if is_npa else Decimal("0.00")
            db.add(
                LoanBalance(
                    application_id=app.id,
                    disbursed_principal=disb_amt,
                    repaid_principal=repaid,
                    outstanding_principal=outstanding,
                    interest_collected=(repaid * Decimal("0.18")).quantize(Decimal("0.01")),
                    overdue_amount=overdue,
                    days_past_due=120 if is_npa else 0,
                    is_npa=is_npa,
                    is_defaulted=is_def,
                    last_payment_date=today - timedelta(days=15),
                )
            )
            for m in range(1, 4):
                db.add(
                    LoanRepayment(
                        application_id=app.id,
                        installment_number=m,
                        due_date=app_date + timedelta(days=30 * m),
                        payment_date=app_date + timedelta(days=30 * m),
                        principal_paid=(repaid / Decimal("3")).quantize(Decimal("0.01")),
                        interest_paid=(repaid * Decimal("0.05")).quantize(Decimal("0.01")),
                        penalty_paid=Decimal("0.00"),
                        total_amount=(repaid / Decimal("3") + repaid * Decimal("0.05")).quantize(Decimal("0.01")),
                        payment_status="Missed" if (is_npa and m >= 2) else "Paid",
                        days_past_due=120 if (is_npa and m >= 2) else 0,
                        payment_reference=f"PAY-SEED-{i}-{m}-{uuid.uuid4().hex[:4].upper()}",
                        recorded_by=officer_user.id,
                    )
                )

        created_apps.append(app)

    db.commit()

    # Run risk assessments & ML predictions on sample applications
    for app in created_apps[:12]:
        evaluate_credit_risk(
            db,
            customer_id=app.customer_id,
            application_id=app.id,
            current_user=auth_admin,
            analyst_notes="Baseline automated demonstration risk evaluation",
        )
        predict_default_for_application(
            db,
            application_id=app.id,
            predicted_by_user_id=analyst_user.id,
            predicted_by_username=analyst_user.username,
        )

    # Run fraud scan to populate initial alerts
    run_fraud_detection_scan(db, current_user=auth_admin)

    # Seed sample notifications
    db.add(
        Notification(
            user_id=users["fraudinvestigator"].id,
            title="New High-Priority Fraud Alerts",
            message="Automated fraud rules flagged duplicate/shared identifiers requiring review.",
            category="Fraud",
            severity="High",
        )
    )
    db.commit()


def run_seed() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        seed_demo_banking_data(db)
    finally:
        db.close()


if __name__ == "__main__":
    run_seed()
    print("Synthetic banking & credit risk dataset seeded successfully.")
# PR 031: Implement bank branch management
