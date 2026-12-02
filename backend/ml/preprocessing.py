"""Load the Telco dataset and prepare model features and churn labels."""

from pathlib import Path

import pandas as pd

BACKEND_DIR = Path(__file__).resolve().parents[1]
DATASET_PATH = (
    BACKEND_DIR.parent / "dataset" / "WA_Fn-UseC_-Telco-Customer-Churn.csv"
)


def load_and_preprocess_data(
    dataset_path: Path = DATASET_PATH,
) -> tuple[pd.DataFrame, pd.Series]:
    """Return features without IDs and a numeric churn target.

    Blank TotalCharges entries are converted to NaN here and imputed inside
    each model's training pipeline, keeping learned preprocessing out of the
    held-out test data.
    """
    path = Path(dataset_path)
    if not path.is_file():
        raise FileNotFoundError(
            f"Telco churn dataset not found: {path}. Place the authorized CSV at "
            "this path; see dataset/README.md for instructions."
        )

    data = pd.read_csv(path)
    required_columns = {"customerID", "TotalCharges", "Churn"}
    missing_columns = required_columns.difference(data.columns)
    if missing_columns:
        raise ValueError(
            "Dataset is missing required columns: "
            + ", ".join(sorted(missing_columns))
        )

    data["TotalCharges"] = pd.to_numeric(data["TotalCharges"], errors="coerce")
    target = data["Churn"].map({"No": 0, "Yes": 1})
    if target.isna().any():
        raise ValueError("Churn must contain only 'Yes' and 'No' values.")

    features = data.drop(columns=["customerID", "Churn"])
    return features, target.astype(int)
