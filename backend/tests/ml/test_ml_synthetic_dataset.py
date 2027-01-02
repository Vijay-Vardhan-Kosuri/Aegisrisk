from app.ml.features import ALL_MODEL_FEATURES, generate_synthetic_loan_dataset


def test_synthetic_dataset_is_reproducible_and_valid():
    df1 = generate_synthetic_loan_dataset(n_samples=200, seed=42)
    df2 = generate_synthetic_loan_dataset(n_samples=200, seed=42)
    assert df1.equals(df2)
    for col in ALL_MODEL_FEATURES:
        assert col in df1.columns
    assert set(df1["defaulted"].unique()).issubset({0, 1})
