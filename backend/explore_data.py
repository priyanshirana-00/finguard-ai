
from pathlib import Path

import pandas as pd

# Dataset location
file_path = (
    Path(__file__).resolve().parents[1]
    / "dataset"
    / "WA_Fn-UseC_-Telco-Customer-Churn.csv"
)
if not file_path.is_file():
    raise FileNotFoundError(
        f"Telco churn dataset not found: {file_path}. "
        "See dataset/README.md for download and placement instructions."
    )

# Load dataset
df = pd.read_csv(file_path)

# Display first 5 rows
print(df.head())

# Display dataset dimensions
print("\nDataset Shape:")
print(df.shape)

# Display column names
print("\nColumns:")
print(df.columns.tolist())

# Display dataset information
print("\nDataset Information:")
df.info()
