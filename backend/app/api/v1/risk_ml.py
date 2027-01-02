"""Credit risk assessment, ML default prediction, and ML model registry APIs."""

from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.exceptions import ResourceNotFoundError
from app.database.session import get_db
from app.ml.predictor import predict_default_for_application
from app.ml.trainer import train_and_register_model
from app.models.customer import Customer
from app.models.loan import LoanApplication
from app.models.risk_ml import CreditRiskAssessment, DefaultPrediction, MLModel
from app.models.system import SystemSetting
from app.permissions.dependencies import (
    AuthenticatedUser,
    enforce_branch_access,
    require_permissions,
)
from app.schemas.risk_ml import (
    CreditRiskAssessmentOut,
    DefaultPredictionOut,
    DefaultPredictionRequest,
    MLModelOut,
    RiskAssessmentRequest,
    RiskThresholdsConfig,
    TrainModelRequest,
)
from app.services.audit_service import log_audit_event
from app.services.credit_risk_service import evaluate_credit_risk, get_risk_thresholds

credit_risk_router = APIRouter(prefix="/credit-risk", tags=["Credit Risk"])
default_prediction_router = APIRouter(prefix="/default-prediction", tags=["Default Prediction"])
ml_models_router = APIRouter(prefix="/ml-models", tags=["ML Models"])


@credit_risk_router.get("/assessments", response_model=List[CreditRiskAssessmentOut])
def list_risk_assessments(
    customer_id: Optional[int] = None,
    application_id: Optional[int] = None,
    risk_category: Optional[str] = None,
    limit: int = Query(50, ge=1, le=200),
    current_user: AuthenticatedUser = Depends(require_permissions("credit_risk:read")),
    db: Session = Depends(get_db),
) -> List[CreditRiskAssessmentOut]:
    stmt = select(CreditRiskAssessment).order_by(CreditRiskAssessment.assessed_at.desc())
    if customer_id is not None:
        stmt = stmt.where(CreditRiskAssessment.customer_id == customer_id)
    if application_id is not None:
        stmt = stmt.where(CreditRiskAssessment.application_id == application_id)
    if risk_category:
        stmt = stmt.where(CreditRiskAssessment.risk_category == risk_category)
    rows = db.scalars(stmt.limit(limit)).all()
    if not current_user.has_global_branch_scope:
        cust_branches = {
            c.id: c.branch_id for c in db.scalars(select(Customer)).all()
        }
        rows = [r for r in rows if cust_branches.get(r.customer_id) == current_user.branch_id]
    return [CreditRiskAssessmentOut.model_validate(r) for r in rows]


@credit_risk_router.post("/assess", response_model=CreditRiskAssessmentOut, status_code=201)
def run_risk_assessment(
    payload: RiskAssessmentRequest,
    current_user: AuthenticatedUser = Depends(require_permissions("credit_risk:assess")),
    db: Session = Depends(get_db),
) -> CreditRiskAssessmentOut:
    customer = db.get(Customer, payload.customer_id)
    if customer is None:
        raise ResourceNotFoundError("Customer not found")
    enforce_branch_access(current_user, customer.branch_id)
    assessment = evaluate_credit_risk(
        db,
        customer_id=payload.customer_id,
        application_id=payload.application_id,
        current_user=current_user,
        analyst_notes=payload.analyst_notes,
    )
    return CreditRiskAssessmentOut.model_validate(assessment)


@credit_risk_router.get("/thresholds", response_model=RiskThresholdsConfig)
def get_thresholds(
    current_user: AuthenticatedUser = Depends(require_permissions("credit_risk:read")),
    db: Session = Depends(get_db),
) -> RiskThresholdsConfig:
    return RiskThresholdsConfig(**get_risk_thresholds(db))


@credit_risk_router.put("/thresholds", response_model=RiskThresholdsConfig)
def update_thresholds(
    payload: RiskThresholdsConfig,
    current_user: AuthenticatedUser = Depends(require_permissions("credit_risk:configure")),
    db: Session = Depends(get_db),
) -> RiskThresholdsConfig:
    setting = db.scalar(select(SystemSetting).where(SystemSetting.key == "risk_thresholds"))
    if setting is None:
        setting = SystemSetting(
            key="risk_thresholds",
            category="credit_risk",
            value_json=payload.model_dump(),
            description="Configurable credit risk scoring thresholds",
            updated_by_user_id=current_user.id,
        )
        db.add(setting)
    else:
        setting.value_json = payload.model_dump()
        setting.updated_by_user_id = current_user.id

    log_audit_event(
        db,
        action="RISK_THRESHOLDS_UPDATED",
        resource_type="system_setting",
        resource_id="risk_thresholds",
        user_id=current_user.id,
        username=current_user.username,
        metadata=payload.model_dump(),
    )
    db.commit()
    return payload


@default_prediction_router.get("", response_model=List[DefaultPredictionOut])
def list_predictions(
    application_id: Optional[int] = None,
    customer_id: Optional[int] = None,
    limit: int = Query(50, ge=1, le=200),
    current_user: AuthenticatedUser = Depends(require_permissions("default_prediction:read")),
    db: Session = Depends(get_db),
) -> List[DefaultPredictionOut]:
    stmt = select(DefaultPrediction).order_by(DefaultPrediction.predicted_at.desc())
    if application_id is not None:
        stmt = stmt.where(DefaultPrediction.application_id == application_id)
    if customer_id is not None:
        stmt = stmt.where(DefaultPrediction.customer_id == customer_id)
    rows = db.scalars(stmt.limit(limit)).all()
    return [DefaultPredictionOut.model_validate(r) for r in rows]


@default_prediction_router.post("/predict", response_model=DefaultPredictionOut, status_code=201)
def generate_prediction(
    payload: DefaultPredictionRequest,
    current_user: AuthenticatedUser = Depends(require_permissions("default_prediction:predict")),
    db: Session = Depends(get_db),
) -> DefaultPredictionOut:
    app = db.get(LoanApplication, payload.application_id)
    if app is None:
        raise ResourceNotFoundError("Loan application not found")
    enforce_branch_access(current_user, app.branch_id)
    pred = predict_default_for_application(
        db,
        application_id=payload.application_id,
        model_version=payload.model_version,
        predicted_by_user_id=current_user.id,
        predicted_by_username=current_user.username,
    )
    return DefaultPredictionOut.model_validate(pred)


@ml_models_router.get("", response_model=List[MLModelOut])
def list_ml_models(
    current_user: AuthenticatedUser = Depends(require_permissions("ml_models:read")),
    db: Session = Depends(get_db),
) -> List[MLModelOut]:
    models = (
        db.scalars(
            select(MLModel)
            .options(joinedload(MLModel.metrics))
            .order_by(MLModel.id.desc())
        )
        .unique()
        .all()
    )
    return [MLModelOut.model_validate(m) for m in models]


@ml_models_router.post("/train", response_model=MLModelOut, status_code=201)
def train_ml_model(
    payload: TrainModelRequest,
    current_user: AuthenticatedUser = Depends(require_permissions("ml_models:train")),
    db: Session = Depends(get_db),
) -> MLModelOut:
    model = train_and_register_model(
        db,
        algorithm=payload.algorithm,
        model_name=payload.model_name,
        test_size=payload.test_size,
        cv_folds=payload.cv_folds,
        tune_hyperparameters=payload.tune_hyperparameters,
        activate_on_completion=payload.activate_on_completion,
        trained_by_user_id=current_user.id,
        trained_by_username=current_user.username,
        notes=payload.notes,
    )
    loaded = db.scalars(
        select(MLModel).options(joinedload(MLModel.metrics)).where(MLModel.id == model.id)
    ).unique().first()
    return MLModelOut.model_validate(loaded)


@ml_models_router.post("/{model_id}/activate", response_model=MLModelOut)
def activate_ml_model(
    model_id: int,
    current_user: AuthenticatedUser = Depends(require_permissions("ml_models:manage")),
    db: Session = Depends(get_db),
) -> MLModelOut:
    target = db.get(MLModel, model_id)
    if target is None:
        raise ResourceNotFoundError("ML model not found")

    all_active = db.scalars(select(MLModel).where(MLModel.is_active.is_(True))).all()
    for m in all_active:
        m.is_active = False
        if m.status == "Active":
            m.status = "Archived"

    target.is_active = True
    target.status = "Active"
    log_audit_event(
        db,
        action="ML_MODEL_ACTIVATED",
        resource_type="ml_model",
        resource_id=target.version,
        user_id=current_user.id,
        username=current_user.username,
    )
    db.commit()
    loaded = db.scalars(
        select(MLModel).options(joinedload(MLModel.metrics)).where(MLModel.id == model_id)
    ).unique().first()
    return MLModelOut.model_validate(loaded)
