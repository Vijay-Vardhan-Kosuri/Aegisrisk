"""Loan products, loan applications, documents, approvals, disbursements, and repayments APIs."""

import hashlib
import uuid
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.config import settings
from app.core.exceptions import (
    AuthorizationError,
    BusinessRuleViolationError,
    ConflictError,
    ResourceNotFoundError,
)
from app.database.session import get_db
from app.models.customer import Customer
from app.models.loan import (
    LoanApplication,
    LoanApproval,
    LoanDocument,
    LoanProduct,
    LoanRepayment,
)
from app.permissions.dependencies import (
    AuthenticatedUser,
    enforce_branch_access,
    require_permissions,
    resolve_branch_filter,
)
from app.schemas.common import PaginatedResponse
from app.schemas.loan import (
    LoanApplicationCreate,
    LoanApplicationDetailOut,
    LoanApplicationOut,
    LoanApplicationUpdate,
    LoanApprovalOut,
    LoanAssignRequest,
    LoanDecisionRequest,
    LoanDisbursementRequest,
    LoanDocumentOut,
    LoanNoteCreate,
    LoanNoteOut,
    LoanProductCreate,
    LoanProductOut,
    LoanRepaymentOut,
    LoanRepaymentRequest,
    LoanStatusTransitionRequest,
)
from app.services.audit_service import log_audit_event
from app.services.loan_service import (
    add_application_note,
    assign_loan_application,
    create_loan_application,
    disburse_loan,
    record_loan_decision,
    record_repayment,
    transition_loan_status,
    update_loan_application,
)

products_router = APIRouter(prefix="/loan-products", tags=["Loan Products"])
applications_router = APIRouter(prefix="/loan-applications", tags=["Loan Applications"])
approvals_router = APIRouter(prefix="/loan-approvals", tags=["Loan Approvals"])
repayments_router = APIRouter(prefix="/loan-repayments", tags=["Loan Repayments"])


@products_router.get("", response_model=List[LoanProductOut])
def list_loan_products(
    current_user: AuthenticatedUser = Depends(require_permissions("loan_products:read")),
    db: Session = Depends(get_db),
) -> List[LoanProductOut]:
    return db.scalars(select(LoanProduct).order_by(LoanProduct.id)).all()


@products_router.post("", response_model=LoanProductOut, status_code=201)
def create_loan_product(
    payload: LoanProductCreate,
    current_user: AuthenticatedUser = Depends(require_permissions("loan_products:manage")),
    db: Session = Depends(get_db),
) -> LoanProductOut:
    if db.scalar(select(LoanProduct).where(LoanProduct.code == payload.code)):
        raise ConflictError("Loan product code already exists")
    product = LoanProduct(**payload.model_dump())
    db.add(product)
    log_audit_event(
        db,
        action="LOAN_PRODUCT_CREATED",
        resource_type="loan_product",
        resource_id=payload.code,
        user_id=current_user.id,
        username=current_user.username,
    )
    db.commit()
    db.refresh(product)
    return product


@applications_router.get("", response_model=PaginatedResponse[LoanApplicationOut])
def list_loan_applications(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    status: Optional[str] = None,
    branch_id: Optional[int] = None,
    customer_id: Optional[int] = None,
    search: Optional[str] = None,
    sort_by: str = Query("created_at", pattern="^(created_at|requested_amount|application_date|status)$"),
    sort_dir: str = Query("desc", pattern="^(asc|desc)$"),
    current_user: AuthenticatedUser = Depends(require_permissions("loan_applications:read")),
    db: Session = Depends(get_db),
) -> PaginatedResponse[LoanApplicationOut]:
    effective_branch = resolve_branch_filter(current_user, branch_id)
    stmt = select(LoanApplication)
    if effective_branch is not None:
        stmt = stmt.where(LoanApplication.branch_id == effective_branch)
    if status:
        stmt = stmt.where(LoanApplication.status == status)
    if customer_id is not None:
        stmt = stmt.where(LoanApplication.customer_id == customer_id)
    if search:
        like = f"%{search.strip()}%"
        stmt = stmt.where(
            (LoanApplication.application_number.ilike(like))
            | (LoanApplication.applicant_name.ilike(like))
            | (LoanApplication.loan_purpose.ilike(like))
        )

    order_col = getattr(LoanApplication, sort_by)
    stmt = stmt.order_by(order_col.desc() if sort_dir == "desc" else order_col.asc())

    all_apps = db.scalars(stmt).all()
    total = len(all_apps)
    start = (page - 1) * page_size
    items = [LoanApplicationOut.model_validate(a) for a in all_apps[start : start + page_size]]
    return PaginatedResponse(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=max(1, (total + page_size - 1) // page_size),
    )


@applications_router.post("", response_model=LoanApplicationOut, status_code=201)
def register_loan_application(
    payload: LoanApplicationCreate,
    current_user: AuthenticatedUser = Depends(require_permissions("loan_applications:create")),
    db: Session = Depends(get_db),
) -> LoanApplicationOut:
    customer = db.get(Customer, payload.customer_id)
    if customer is None:
        raise ResourceNotFoundError("Customer not found")

    branch_id = payload.branch_id or customer.branch_id
    enforce_branch_access(current_user, branch_id)
    enforce_branch_access(current_user, customer.branch_id)

    app = create_loan_application(
        db, payload=payload, current_user=current_user, branch_id=branch_id
    )
    return LoanApplicationOut.model_validate(app)


@applications_router.get("/{application_id}", response_model=LoanApplicationDetailOut)
def get_loan_application(
    application_id: int,
    current_user: AuthenticatedUser = Depends(require_permissions("loan_applications:read")),
    db: Session = Depends(get_db),
) -> LoanApplicationDetailOut:
    app = db.scalars(
        select(LoanApplication)
        .options(
            joinedload(LoanApplication.documents),
            joinedload(LoanApplication.notes),
            joinedload(LoanApplication.status_history),
            joinedload(LoanApplication.approvals),
            joinedload(LoanApplication.balance),
            joinedload(LoanApplication.repayments),
        )
        .where(LoanApplication.id == application_id)
    ).unique().first()
    if app is None:
        raise ResourceNotFoundError("Loan application not found")
    enforce_branch_access(current_user, app.branch_id)
    return LoanApplicationDetailOut.model_validate(app)


@applications_router.patch("/{application_id}", response_model=LoanApplicationOut)
def patch_loan_application(
    application_id: int,
    payload: LoanApplicationUpdate,
    current_user: AuthenticatedUser = Depends(require_permissions("loan_applications:update")),
    db: Session = Depends(get_db),
) -> LoanApplicationOut:
    app = db.get(LoanApplication, application_id)
    if app is None:
        raise ResourceNotFoundError("Loan application not found")
    enforce_branch_access(current_user, app.branch_id)
    updated = update_loan_application(
        db, application=app, payload=payload, current_user=current_user
    )
    return LoanApplicationOut.model_validate(updated)


@applications_router.post("/{application_id}/status", response_model=LoanApplicationOut)
def change_application_status(
    application_id: int,
    payload: LoanStatusTransitionRequest,
    current_user: AuthenticatedUser = Depends(require_permissions("loan_applications:submit")),
    db: Session = Depends(get_db),
) -> LoanApplicationOut:
    app = db.get(LoanApplication, application_id)
    if app is None:
        raise ResourceNotFoundError("Loan application not found")
    enforce_branch_access(current_user, app.branch_id)
    updated = transition_loan_status(
        db,
        application=app,
        target_status=payload.target_status,
        current_user=current_user,
        reason=payload.reason,
    )
    return LoanApplicationOut.model_validate(updated)


@applications_router.post("/{application_id}/assign", response_model=LoanApplicationOut)
def assign_application(
    application_id: int,
    payload: LoanAssignRequest,
    current_user: AuthenticatedUser = Depends(require_permissions("loan_applications:assign")),
    db: Session = Depends(get_db),
) -> LoanApplicationOut:
    app = db.get(LoanApplication, application_id)
    if app is None:
        raise ResourceNotFoundError("Loan application not found")
    enforce_branch_access(current_user, app.branch_id)
    assign_loan_application(
        db,
        application=app,
        assigned_to_user_id=payload.assigned_to_user_id,
        role_context=payload.role_context,
        notes=payload.notes,
        current_user=current_user,
    )
    db.refresh(app)
    return LoanApplicationOut.model_validate(app)


@applications_router.post("/{application_id}/decision", response_model=LoanApprovalOut)
def decide_loan_application(
    application_id: int,
    payload: LoanDecisionRequest,
    current_user: AuthenticatedUser = Depends(get_current_user_for_decision := require_permissions("loan_applications:approve")),
    db: Session = Depends(get_db),
) -> LoanApprovalOut:
    if payload.decision == "Rejected" and not current_user.has_permission("loan_applications:reject"):
        raise AuthorizationError("Missing permission: loan_applications:reject")
    app = db.get(LoanApplication, application_id)
    if app is None:
        raise ResourceNotFoundError("Loan application not found")
    enforce_branch_access(current_user, app.branch_id)
    approval = record_loan_decision(
        db, application=app, payload=payload, current_user=current_user
    )
    return LoanApprovalOut.model_validate(approval)


@applications_router.post("/{application_id}/disburse", status_code=201)
def disburse_loan_application(
    application_id: int,
    payload: LoanDisbursementRequest,
    current_user: AuthenticatedUser = Depends(require_permissions("loan_applications:disburse")),
    db: Session = Depends(get_db),
):
    app = db.get(LoanApplication, application_id)
    if app is None:
        raise ResourceNotFoundError("Loan application not found")
    enforce_branch_access(current_user, app.branch_id)
    disb = disburse_loan(db, application=app, payload=payload, current_user=current_user)
    return {
        "id": disb.id,
        "disbursement_reference": disb.disbursement_reference,
        "disbursed_amount": str(disb.disbursed_amount),
        "disbursement_date": disb.disbursement_date.isoformat(),
        "status": disb.status,
    }


@applications_router.post("/{application_id}/repayments", response_model=LoanRepaymentOut, status_code=201)
def add_loan_repayment(
    application_id: int,
    payload: LoanRepaymentRequest,
    current_user: AuthenticatedUser = Depends(require_permissions("loan_repayments:create")),
    db: Session = Depends(get_db),
) -> LoanRepaymentOut:
    app = db.get(LoanApplication, application_id)
    if app is None:
        raise ResourceNotFoundError("Loan application not found")
    enforce_branch_access(current_user, app.branch_id)
    rep = record_repayment(db, application=app, payload=payload, current_user=current_user)
    return LoanRepaymentOut.model_validate(rep)


@applications_router.post("/{application_id}/notes", response_model=LoanNoteOut, status_code=201)
def create_application_note(
    application_id: int,
    payload: LoanNoteCreate,
    current_user: AuthenticatedUser = Depends(require_permissions("loan_applications:notes")),
    db: Session = Depends(get_db),
) -> LoanNoteOut:
    app = db.get(LoanApplication, application_id)
    if app is None:
        raise ResourceNotFoundError("Loan application not found")
    enforce_branch_access(current_user, app.branch_id)
    note = add_application_note(
        db,
        application=app,
        note_type=payload.note_type,
        content=payload.content,
        current_user=current_user,
    )
    return LoanNoteOut.model_validate(note)


@applications_router.post("/{application_id}/documents", response_model=LoanDocumentOut, status_code=201)
async def upload_application_document(
    application_id: int,
    document_type: str = Form(...),
    file: UploadFile = File(...),
    current_user: AuthenticatedUser = Depends(require_permissions("loan_applications:documents")),
    db: Session = Depends(get_db),
) -> LoanDocumentOut:
    app = db.get(LoanApplication, application_id)
    if app is None:
        raise ResourceNotFoundError("Loan application not found")
    enforce_branch_access(current_user, app.branch_id)

    filename = Path(file.filename or "document.pdf").name
    ext = Path(filename).suffix.lower().lstrip(".")
    if ext not in settings.allowed_upload_extensions_set:
        raise BusinessRuleViolationError(
            f"Unsupported file extension '.{ext}'. Allowed: {', '.join(sorted(settings.allowed_upload_extensions_set))}"
        )

    content = await file.read()
    if len(content) == 0:
        raise BusinessRuleViolationError("Uploaded file is empty")
    if len(content) > settings.max_upload_size_bytes:
        raise BusinessRuleViolationError(
            f"File exceeds maximum size limit of {settings.MAX_UPLOAD_SIZE_MB} MB"
        )

    upload_dir = Path(settings.UPLOAD_DIR) / f"app_{application_id}"
    upload_dir.mkdir(parents=True, exist_ok=True)
    safe_name = f"{uuid.uuid4().hex[:10]}_{filename}"
    dest = upload_dir / safe_name
    dest.write_bytes(content)

    checksum = hashlib.sha256(content).hexdigest()
    doc = LoanDocument(
        application_id=application_id,
        document_type=document_type,
        file_name=filename,
        stored_path=str(dest),
        mime_type=file.content_type or "application/octet-stream",
        file_size_bytes=len(content),
        checksum_sha256=checksum,
        verification_status="Pending",
        uploaded_by=current_user.id,
    )
    db.add(doc)
    log_audit_event(
        db,
        action="LOAN_DOCUMENT_UPLOADED",
        resource_type="loan_application",
        resource_id=str(application_id),
        user_id=current_user.id,
        username=current_user.username,
        metadata={"document_type": document_type, "file_name": filename, "size": len(content)},
    )
    db.commit()
    db.refresh(doc)
    return LoanDocumentOut.model_validate(doc)


@approvals_router.get("", response_model=List[LoanApprovalOut])
def list_approvals(
    application_id: Optional[int] = None,
    current_user: AuthenticatedUser = Depends(require_permissions("loan_applications:read")),
    db: Session = Depends(get_db),
) -> List[LoanApprovalOut]:
    stmt = select(LoanApproval).order_by(LoanApproval.decision_timestamp.desc())
    if application_id is not None:
        stmt = stmt.where(LoanApproval.application_id == application_id)
    return [LoanApprovalOut.model_validate(a) for a in db.scalars(stmt).all()]


@repayments_router.get("", response_model=List[LoanRepaymentOut])
def list_repayments(
    application_id: Optional[int] = None,
    current_user: AuthenticatedUser = Depends(require_permissions("loan_repayments:read")),
    db: Session = Depends(get_db),
) -> List[LoanRepaymentOut]:
    stmt = select(LoanRepayment).order_by(LoanRepayment.due_date.desc())
    if application_id is not None:
        stmt = stmt.where(LoanRepayment.application_id == application_id)
    return [LoanRepaymentOut.model_validate(r) for r in db.scalars(stmt).all()]
