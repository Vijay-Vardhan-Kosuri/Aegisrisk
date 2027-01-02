"""Feature engineering and synthetic training dataset generation for loan default prediction."""

from datetime import date
from typing import Any, Dict, List

import numpy as np
import pandas as pd

NUMERIC_FEATURES: List[str] = [
    "age",
    "annual_income",
    "loan_amount",
    "tenure_months",
    "interest_rate",
    "dti_ratio",
    "credit_utilization_ratio",
    "employment_duration_months",
    "existing_liabilities",
    "previous_defaults",
    "late_payments_12m",
    "on_time_payment_ratio",
    "internal_credit_score",
]

CATEGORICAL_FEATURES: List[str] = [
    "employment_type",
]

ALL_MODEL_FEATURES: List[str] = NUMERIC_FEATURES + CATEGORICAL_FEATURES


def generate_synthetic_loan_dataset(
    n_samples: int = 1800,
    seed: int = 42,
) -> pd.DataFrame:
    """Generate a realistic, reproducible synthetic loan default dataset for training."""
    rng = np.random.default_rng(seed)

    age = rng.integers(21, 66, size=n_samples)
    employment_type = rng.choice(
        ["Salaried", "Self-Employed", "Business Owner", "Professional"],
        size=n_samples,
        p=[0.52, 0.22, 0.16, 0.10],
    )
    annual_income = np.round(
        rng.lognormal(mean=13.5, sigma=0.55, size=n_samples).clip(180_000, 6_000_000),
        2,
    )
    loan_amount = np.round(
        (annual_income * rng.uniform(0.3, 4.8, size=n_samples)).clip(50_000, 15_000_000),
        2,
    )
    tenure_months = rng.choice([12, 24, 36, 48, 60, 84, 120, 180, 240], size=n_samples)
    interest_rate = np.round(rng.uniform(8.2, 21.5, size=n_samples), 2)
    dti_ratio = np.round(rng.beta(2.3, 4.2, size=n_samples) * 85.0, 2)
    credit_utilization_ratio = np.round(rng.beta(2.0, 3.0, size=n_samples) * 100.0, 2)
    employment_duration_months = rng.integers(1, 240, size=n_samples)
    existing_liabilities = np.round(
        annual_income * rng.uniform(0.0, 1.8, size=n_samples), 2
    )
    previous_defaults = rng.choice([0, 1, 2], size=n_samples, p=[0.84, 0.12, 0.04])
    late_payments_12m = rng.poisson(lam=0.65, size=n_samples).clip(0, 8)
    on_time_payment_ratio = np.round(
        (100.0 - late_payments_12m * 6.5 - previous_defaults * 18.0 + rng.normal(0, 3, size=n_samples)).clip(30.0, 100.0),
        2,
    )
    internal_credit_score = np.round(
        (
            770
            - dti_ratio * 1.8
            - credit_utilization_ratio * 0.9
            - previous_defaults * 95
            - late_payments_12m * 16
            + np.minimum(employment_duration_months, 60) * 0.45
            + rng.normal(0, 20, size=n_samples)
        ).clip(320, 890)
    ).astype(int)

    # Structural log-odds of default driven by banking risk fundamentals
    logit = (
        -3.1
        + 0.038 * (dti_ratio - 30.0)
        + 0.022 * (credit_utilization_ratio - 40.0)
        + 0.35 * (loan_amount / np.maximum(annual_income, 1.0) - 1.5)
        + 1.35 * previous_defaults
        + 0.38 * late_payments_12m
        + 0.09 * (interest_rate - 11.0)
        - 0.008 * (internal_credit_score - 650)
        - 0.006 * np.minimum(employment_duration_months, 120)
        + np.where(employment_type == "Business Owner", 0.25, 0.0)
        + rng.normal(0, 0.35, size=n_samples)
    )
    prob = 1.0 / (1.0 + np.exp(-logit))
    defaulted = (rng.uniform(0.0, 1.0, size=n_samples) < prob).astype(int)

    return pd.DataFrame(
        {
            "age": age,
            "annual_income": annual_income,
            "loan_amount": loan_amount,
            "tenure_months": tenure_months,
            "interest_rate": interest_rate,
            "dti_ratio": dti_ratio,
            "credit_utilization_ratio": credit_utilization_ratio,
            "employment_duration_months": employment_duration_months,
            "existing_liabilities": existing_liabilities,
            "previous_defaults": previous_defaults,
            "late_payments_12m": late_payments_12m,
            "on_time_payment_ratio": on_time_payment_ratio,
            "internal_credit_score": internal_credit_score,
            "employment_type": employment_type,
            "defaulted": defaulted,
        }
    )


def compute_age_years(dob: date, ref_date: date | None = None) -> int:
    today = ref_date or date.today()
    return today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))


def build_application_feature_dict(
    *,
    date_of_birth: date,
    annual_income: float,
    monthly_income: float,
    loan_amount: float,
    tenure_months: int,
    interest_rate: float,
    existing_liabilities: float,
    existing_credit_obligations: float,
    employment_duration_months: int,
    employment_type: str,
    outstanding_credit: float,
    total_available_credit: float,
    previous_defaults: int,
    late_payments_12m: int,
    on_time_payment_ratio: float,
    internal_credit_score: int,
) -> Dict[str, Any]:
    """Build a single-row feature dictionary matching ALL_MODEL_FEATURES."""
    dti_ratio = (
        round((existing_credit_obligations / monthly_income) * 100.0, 2)
        if monthly_income > 0
        else 100.0
    )
    util_ratio = (
        round((outstanding_credit / total_available_credit) * 100.0, 2)
        if total_available_credit > 0
        else (0.0 if outstanding_credit <= 0 else 100.0)
    )
    return {
        "age": compute_age_years(date_of_birth),
        "annual_income": float(annual_income),
        "loan_amount": float(loan_amount),
        "tenure_months": int(tenure_months),
        "interest_rate": float(interest_rate),
        "dti_ratio": dti_ratio,
        "credit_utilization_ratio": util_ratio,
        "employment_duration_months": int(employment_duration_months),
        "existing_liabilities": float(existing_liabilities),
        "previous_defaults": int(previous_defaults),
        "late_payments_12m": int(late_payments_12m),
        "on_time_payment_ratio": float(on_time_payment_ratio),
        "internal_credit_score": int(internal_credit_score),
        "employment_type": employment_type,
    }
