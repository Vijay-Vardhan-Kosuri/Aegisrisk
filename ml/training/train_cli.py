"""CLI script to train and register a loan default prediction model."""

import argparse
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[2] / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.database.base import Base  # noqa: E402
from app.database.session import SessionLocal, engine  # noqa: E402
from app.ml.trainer import train_and_register_model  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Train ML loan default prediction model")
    parser.add_argument(
        "--algorithm",
        default="random_forest",
        choices=["logistic_regression", "decision_tree", "random_forest", "gradient_boosting"],
    )
    parser.add_argument("--no-tune", action="store_true")
    args = parser.parse_args()

    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        model = train_and_register_model(
            db,
            algorithm=args.algorithm,
            tune_hyperparameters=not args.no_tune,
            activate_on_completion=True,
        )
        print(f"Trained and registered model {model.version} ({model.algorithm})")
    finally:
        db.close()


if __name__ == "__main__":
    main()
