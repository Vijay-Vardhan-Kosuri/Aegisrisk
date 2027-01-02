"""Credit risk assessment and ML default prediction / model registry models."""

from datetime import datetime
from decimal import Decimal
from typing import List, Optional

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base, TimestampMixin


class CreditRiskAssessment(Base, TimestampMixin):
    """Stores deterministic credit risk evaluations with full input snapshots."""

    __tablename__ = "credit_risk_assessments"
    __table_args__ = (
        Index("ix_risk_assessment_customer_date", "customer_id", "assessed_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    application_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("loan_applications.id", ondelete="SET NULL"), nullable=True, index=True
    )
    customer_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    assessed_by_user_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    assessed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    dti_ratio: Mapped[Decimal] = mapped_column(Numeric(7, 2), nullable=False)
    credit_utilization_ratio: Mapped[Decimal] = mapped_column(Numeric(7, 2), nullable=False)
    risk_score: Mapped[Decimal] = mapped_column(Numeric(6, 2), nullable=False)  # 0 to 100
    risk_category: Mapped[str] = mapped_column(
        String(30), nullable=False, index=True
    )  # Low Risk, Moderate Risk, High Risk, Very High Risk
    creditworthiness_grade: Mapped[str] = mapped_column(String(10), nullable=False)
    engine_version: Mapped[str] = mapped_column(String(40), default="risk-engine-v1.0", nullable=False)
    inputs_snapshot: Mapped[dict] = mapped_column(JSON, nullable=False)
    factor_breakdown: Mapped[list] = mapped_column(JSON, nullable=False)
    thresholds_snapshot: Mapped[dict] = mapped_column(JSON, nullable=False)
    analyst_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class MLModel(Base, TimestampMixin):
    """Registry of trained Scikit-learn default prediction model versions."""

    __tablename__ = "ml_models"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    version: Mapped[str] = mapped_column(String(40), unique=True, nullable=False, index=True)
    algorithm: Mapped[str] = mapped_column(String(80), nullable=False)
    artifact_path: Mapped[str] = mapped_column(String(500), nullable=False)
    feature_columns: Mapped[list] = mapped_column(JSON, nullable=False)
    hyperparameters: Mapped[dict] = mapped_column(JSON, nullable=False)
    training_rows: Mapped[int] = mapped_column(Integer, nullable=False)
    validation_rows: Mapped[int] = mapped_column(Integer, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    status: Mapped[str] = mapped_column(
        String(30), default="Evaluated", nullable=False
    )  # Training, Evaluated, Active, Archived, Degraded
    trained_by_user_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    trained_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    metrics: Mapped[List["MLModelMetric"]] = relationship(
        "MLModelMetric", back_populates="model", cascade="all, delete-orphan"
    )
    predictions: Mapped[List["DefaultPrediction"]] = relationship(
        "DefaultPrediction", back_populates="model"
    )


class MLModelMetric(Base):
    """Evaluation and monitoring metrics for a trained ML model version."""

    __tablename__ = "ml_model_metrics"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    model_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("ml_models.id", ondelete="CASCADE"), nullable=False, index=True
    )
    evaluation_type: Mapped[str] = mapped_column(
        String(40), default="validation", nullable=False
    )  # validation, cross_validation, monitoring
    accuracy: Mapped[float] = mapped_column(Float, nullable=False)
    precision: Mapped[float] = mapped_column(Float, nullable=False)
    recall: Mapped[float] = mapped_column(Float, nullable=False)
    f1_score: Mapped[float] = mapped_column(Float, nullable=False)
    roc_auc: Mapped[float] = mapped_column(Float, nullable=False)
    pr_auc: Mapped[float] = mapped_column(Float, nullable=False)
    brier_score: Mapped[float] = mapped_column(Float, nullable=False)
    confusion_matrix: Mapped[list] = mapped_column(JSON, nullable=False)
    calibration_curve: Mapped[dict] = mapped_column(JSON, nullable=False)
    feature_importances: Mapped[list] = mapped_column(JSON, nullable=False)
    evaluated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    model: Mapped["MLModel"] = relationship("MLModel", back_populates="metrics")


class DefaultPrediction(Base):
    """Persisted loan default probability prediction generated by a trained ML model."""

    __tablename__ = "default_predictions"
    __table_args__ = (
        Index("ix_prediction_app_date", "application_id", "predicted_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    application_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("loan_applications.id", ondelete="CASCADE"), nullable=False, index=True
    )
    customer_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("customers.id", ondelete="CASCADE"), nullable=False, index=True
    )
    model_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("ml_models.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    model_version: Mapped[str] = mapped_column(String(40), nullable=False)
    default_probability: Mapped[float] = mapped_column(Float, nullable=False)
    predicted_default: Mapped[bool] = mapped_column(Boolean, nullable=False)
    predicted_category: Mapped[str] = mapped_column(
        String(40), nullable=False
    )  # Low Default Risk, Moderate Default Risk, High Default Risk, Severe Default Risk
    risk_classification: Mapped[str] = mapped_column(String(30), nullable=False)
    top_contributing_features: Mapped[list] = mapped_column(JSON, nullable=False)
    input_features: Mapped[dict] = mapped_column(JSON, nullable=False)
    disclaimer: Mapped[str] = mapped_column(
        String(255),
        default="Probabilistic ML estimate; not a guaranteed outcome or automated approval/rejection.",
        nullable=False,
    )
    predicted_by_user_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    predicted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    model: Mapped["MLModel"] = relationship("MLModel", back_populates="predictions")
# PR 053: Add credit risk assessment data models
