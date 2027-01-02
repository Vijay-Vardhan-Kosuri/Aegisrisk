from app.ml.features import generate_synthetic_loan_dataset
from app.ml.trainer import train_and_register_model


def test_train_gradient_boosting_model(db_session):
    df = generate_synthetic_loan_dataset(n_samples=300, seed=14)
    model = train_and_register_model(
        db_session,
        algorithm="gradient_boosting",
        tune_hyperparameters=False,
        activate_on_completion=False,
        dataset=df,
    )
    assert model.algorithm == "gradient_boosting"
    assert model.metrics[0].brier_score >= 0.0
