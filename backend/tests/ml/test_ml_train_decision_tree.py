from app.ml.features import generate_synthetic_loan_dataset
from app.ml.trainer import train_and_register_model


def test_train_decision_tree_model(db_session):
    df = generate_synthetic_loan_dataset(n_samples=300, seed=12)
    model = train_and_register_model(
        db_session,
        algorithm="decision_tree",
        tune_hyperparameters=False,
        activate_on_completion=False,
        dataset=df,
    )
    assert model.algorithm == "decision_tree"
    assert 0.0 <= model.metrics[0].accuracy <= 1.0
