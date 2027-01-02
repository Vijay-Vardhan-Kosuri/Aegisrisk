"""Scikit-learn model training, hyperparameter tuning, evaluation, and Joblib persistence."""

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import calibration_curve
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import GridSearchCV, StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import BusinessRuleViolationError
from app.ml.features import (
    ALL_MODEL_FEATURES,
    CATEGORICAL_FEATURES,
    NUMERIC_FEATURES,
    generate_synthetic_loan_dataset,
)
from app.models.risk_ml import MLModel, MLModelMetric
from app.services.audit_service import log_audit_event


def _build_preprocessor() -> ColumnTransformer:
    numeric_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    categorical_transformer = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore")),
        ]
    )
    return ColumnTransformer(
        transformers=[
            ("num", numeric_transformer, NUMERIC_FEATURES),
            ("cat", categorical_transformer, CATEGORICAL_FEATURES),
        ]
    )


def _get_estimator_and_grid(algorithm: str):
    if algorithm == "logistic_regression":
        estimator = LogisticRegression(
            class_weight="balanced", max_iter=1000, random_state=42
        )
        grid = {"classifier__C": [0.1, 1.0, 5.0]}
    elif algorithm == "decision_tree":
        estimator = DecisionTreeClassifier(
            class_weight="balanced", random_state=42
        )
        grid = {"classifier__max_depth": [4, 6, 8], "classifier__min_samples_leaf": [10, 20]}
    elif algorithm == "random_forest":
        estimator = RandomForestClassifier(
            class_weight="balanced", random_state=42, n_jobs=1
        )
        grid = {"classifier__n_estimators": [80, 140], "classifier__max_depth": [6, 10]}
    elif algorithm == "gradient_boosting":
        estimator = GradientBoostingClassifier(random_state=42)
        grid = {"classifier__n_estimators": [80, 120], "classifier__learning_rate": [0.05, 0.1]}
    else:
        raise BusinessRuleViolationError(f"Unsupported ML algorithm: {algorithm}")
    return estimator, grid


def _extract_feature_importances(pipeline: Pipeline) -> List[Dict[str, Any]]:
    preprocessor: ColumnTransformer = pipeline.named_steps["preprocessor"]
    classifier = pipeline.named_steps["classifier"]

    feature_names: List[str] = []
    feature_names.extend(NUMERIC_FEATURES)
    cat_encoder = preprocessor.named_transformers_["cat"].named_steps["encoder"]
    if hasattr(cat_encoder, "get_feature_names_out"):
        feature_names.extend(list(cat_encoder.get_feature_names_out(CATEGORICAL_FEATURES)))

    if hasattr(classifier, "feature_importances_"):
        raw = classifier.feature_importances_
    elif hasattr(classifier, "coef_"):
        raw = np.abs(classifier.coef_[0])
    else:
        raw = np.zeros(len(feature_names))

    total = float(np.sum(raw)) or 1.0
    items = [
        {"feature": name, "importance": round(float(val) / total, 4)}
        for name, val in zip(feature_names, raw)
    ]
    items.sort(key=lambda x: x["importance"], reverse=True)
    return items[:10]


def train_and_register_model(
    db: Session,
    *,
    algorithm: str = "random_forest",
    model_name: Optional[str] = None,
    test_size: float = 0.2,
    cv_folds: int = 5,
    tune_hyperparameters: bool = True,
    activate_on_completion: bool = True,
    trained_by_user_id: Optional[int] = None,
    trained_by_username: Optional[str] = None,
    notes: Optional[str] = None,
    dataset: Optional[pd.DataFrame] = None,
) -> MLModel:
    """Train, cross-validate, evaluate, persist via Joblib, and register an ML model version."""
    df = dataset if dataset is not None else generate_synthetic_loan_dataset(n_samples=1800, seed=42)
    X = df[ALL_MODEL_FEATURES]
    y = df["defaulted"].astype(int)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, stratify=y, random_state=42
    )

    preprocessor = _build_preprocessor()
    estimator, param_grid = _get_estimator_and_grid(algorithm)
    pipeline = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            ("classifier", estimator),
        ]
    )

    cv = StratifiedKFold(n_splits=cv_folds, shuffle=True, random_state=42)
    if tune_hyperparameters:
        search = GridSearchCV(
            pipeline,
            param_grid=param_grid,
            cv=cv,
            scoring="roc_auc",
            n_jobs=1,
        )
        search.fit(X_train, y_train)
        best_pipeline = search.best_estimator_
        best_params = search.best_params_
    else:
        best_pipeline = pipeline.fit(X_train, y_train)
        best_params = {}

    cv_auc_scores = cross_val_score(
        best_pipeline, X_train, y_train, cv=cv, scoring="roc_auc"
    )

    y_pred = best_pipeline.predict(X_test)
    y_prob = best_pipeline.predict_proba(X_test)[:, 1]

    acc = float(accuracy_score(y_test, y_pred))
    prec = float(precision_score(y_test, y_pred, zero_division=0))
    rec = float(recall_score(y_test, y_pred, zero_division=0))
    f1 = float(f1_score(y_test, y_pred, zero_division=0))
    roc = float(roc_auc_score(y_test, y_prob))
    pr_auc = float(average_precision_score(y_test, y_prob))
    brier = float(brier_score_loss(y_test, y_prob))
    cm = confusion_matrix(y_test, y_pred).tolist()

    prob_true, prob_pred = calibration_curve(y_test, y_prob, n_bins=5, strategy="uniform")
    calibration_data = {
        "prob_true": [round(float(x), 4) for x in prob_true],
        "prob_pred": [round(float(x), 4) for x in prob_pred],
        "cv_roc_auc_mean": round(float(np.mean(cv_auc_scores)), 4),
        "cv_roc_auc_std": round(float(np.std(cv_auc_scores)), 4),
    }

    importances = _extract_feature_importances(best_pipeline)

    now = datetime.now(timezone.utc)
    existing_count = len(db.scalars(select(MLModel)).all())
    version = f"v{existing_count + 1}.0.0-{algorithm[:4]}"
    artifacts_dir = Path(settings.ML_MODEL_REGISTRY_DIR)
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    artifact_path = artifacts_dir / f"default_model_{version}.joblib"

    joblib.dump(best_pipeline, artifact_path)

    if activate_on_completion:
        active_models = db.scalars(
            select(MLModel).where(MLModel.is_active.is_(True))
        ).all()
        for m in active_models:
            m.is_active = False
            if m.status == "Active":
                m.status = "Archived"

    ml_model = MLModel(
        name=model_name or f"Loan Default Predictor ({algorithm.replace('_', ' ').title()})",
        version=version,
        algorithm=algorithm,
        artifact_path=str(artifact_path),
        feature_columns=ALL_MODEL_FEATURES,
        hyperparameters={k: str(v) for k, v in best_params.items()},
        training_rows=len(X_train),
        validation_rows=len(X_test),
        is_active=activate_on_completion,
        status="Active" if activate_on_completion else "Evaluated",
        trained_by_user_id=trained_by_user_id,
        trained_at=now,
        notes=notes,
    )
    db.add(ml_model)
    db.flush()

    metric = MLModelMetric(
        model_id=ml_model.id,
        evaluation_type="validation",
        accuracy=round(acc, 4),
        precision=round(prec, 4),
        recall=round(rec, 4),
        f1_score=round(f1, 4),
        roc_auc=round(roc, 4),
        pr_auc=round(pr_auc, 4),
        brier_score=round(brier, 4),
        confusion_matrix=cm,
        calibration_curve=calibration_data,
        feature_importances=importances,
        evaluated_at=now,
    )
    db.add(metric)

    log_audit_event(
        db,
        action="ML_MODEL_TRAINED",
        resource_type="ml_model",
        resource_id=version,
        user_id=trained_by_user_id,
        username=trained_by_username,
        metadata={"algorithm": algorithm, "roc_auc": round(roc, 4), "active": activate_on_completion},
    )
    db.commit()
    db.refresh(ml_model)
    return ml_model
