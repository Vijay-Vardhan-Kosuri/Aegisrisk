"""Credit risk assessment and ML default prediction Pydantic schemas."""

from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class RiskAssessmentRequest(BaseModel):
    customer_id: int
    application_id: Optional[int] = None
    analyst_notes: Optional[str] = None


class RiskFactorItem(BaseModel):
    factor: str
    value: Any
    weight: float
    impact_score: float
    status: str
    explanation: str


class CreditRiskAssessmentOut(BaseModel):
    id: int
    application_id: Optional[int] = None
    customer_id: int
    assessed_by_user_id: Optional[int] = None
    assessed_at: datetime
    dti_ratio: Decimal
    credit_utilization_ratio: Decimal
    risk_score: Decimal
    risk_category: str
    creditworthiness_grade: str
    engine_version: str
    inputs_snapshot: Dict[str, Any]
    factor_breakdown: List[Dict[str, Any]]
    thresholds_snapshot: Dict[str, Any]
    analyst_notes: Optional[str] = None

    model_config = {"from_attributes": True}


class RiskThresholdsConfig(BaseModel):
    low_risk_max_score: float = Field(default=30.0, ge=5.0, le=50.0)
    moderate_risk_max_score: float = Field(default=55.0, ge=20.0, le=75.0)
    high_risk_max_score: float = Field(default=78.0, ge=40.0, le=95.0)
    dti_warning_pct: float = Field(default=40.0, ge=10.0, le=80.0)
    dti_critical_pct: float = Field(default=55.0, ge=20.0, le=95.0)
    utilization_warning_pct: float = Field(default=50.0, ge=10.0, le=90.0)
    utilization_critical_pct: float = Field(default=75.0, ge=20.0, le=100.0)


class TrainModelRequest(BaseModel):
    algorithm: str = Field(
        default="random_forest",
        pattern="^(logistic_regression|decision_tree|random_forest|gradient_boosting)$",
    )
    model_name: Optional[str] = None
    test_size: float = Field(default=0.2, ge=0.1, le=0.4)
    cv_folds: int = Field(default=5, ge=3, le=10)
    tune_hyperparameters: bool = True
    activate_on_completion: bool = True
    notes: Optional[str] = None


class MLModelMetricOut(BaseModel):
    id: int
    evaluation_type: str
    accuracy: float
    precision: float
    recall: float
    f1_score: float
    roc_auc: float
    pr_auc: float
    brier_score: float
    confusion_matrix: List[List[int]]
    calibration_curve: Dict[str, Any]
    feature_importances: List[Dict[str, Any]]
    evaluated_at: datetime

    model_config = {"from_attributes": True}


class MLModelOut(BaseModel):
    id: int
    name: str
    version: str
    algorithm: str
    artifact_path: str
    feature_columns: List[str]
    hyperparameters: Dict[str, Any]
    training_rows: int
    validation_rows: int
    is_active: bool
    status: str
    trained_at: datetime
    notes: Optional[str] = None
    metrics: List[MLModelMetricOut] = []

    model_config = {"from_attributes": True}


class DefaultPredictionRequest(BaseModel):
    application_id: int
    model_version: Optional[str] = None


class DefaultPredictionOut(BaseModel):
    id: int
    application_id: int
    customer_id: int
    model_id: int
    model_version: str
    default_probability: float
    predicted_default: bool
    predicted_category: str
    risk_classification: str
    top_contributing_features: List[Dict[str, Any]]
    input_features: Dict[str, Any]
    disclaimer: str
    predicted_at: datetime

    model_config = {"from_attributes": True}
# PR 056: Implement credit risk assessment API
