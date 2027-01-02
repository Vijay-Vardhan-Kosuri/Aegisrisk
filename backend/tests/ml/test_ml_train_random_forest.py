from app.ml.features import generate_synthetic_loan_dataset
from app.ml.trainer import train_and_register_model


def test_train_random_forest_model(db_session):
    df = generate_synthetic_loan_dataset(n_samples=300, seed=13)
    model = train_and_register_model(
        db_session,
        algorithm="random_forest",
        tune_hyperparameters=False,
        activate_on_completion=False,
        dataset=df,
    )
    assert model.algorithm == "random_forest"
    assert len(model.metrics[0].feature_importances) > 0
