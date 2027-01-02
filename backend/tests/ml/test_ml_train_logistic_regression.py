from app.ml.features import generate_synthetic_loan_dataset
from app.ml.trainer import train_and_register_model


def test_train_logistic_regression_model(db_session):
    df = generate_synthetic_loan_dataset(n_samples=300, seed=11)
    model = train_and_register_model(
        db_session,
        algorithm="logistic_regression",
        tune_hyperparameters=False,
        activate_on_completion=False,
        dataset=df,
    )
    assert model.algorithm == "logistic_regression"
    assert model.metrics[0].roc_auc > 0.5
