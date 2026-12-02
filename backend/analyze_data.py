
from pathlib import Path

import pandas as pd

# Load dataset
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
df = pd.read_csv(file_path)

# 1. Check missing values
print("\n--- MISSING VALUES ---")
print(df.isnull().sum())

# 2. Check duplicate records
print("\n--- DUPLICATE RECORDS ---")
print(df.duplicated().sum())

# 3. Check churn distribution
print("\n--- CHURN DISTRIBUTION ---")
print(df["Churn"].value_counts())

# 4. Check churn percentage
print("\n--- CHURN PERCENTAGE ---")
print(df["Churn"].value_counts(normalize=True) * 100)

# 5. Check numeric columns
print("\n--- NUMERIC SUMMARY ---")
print(df[["tenure", "MonthlyCharges", "TotalCharges"]].describe())

# 6. Check TotalCharges conversion
df["TotalCharges"] = pd.to_numeric(
    df["TotalCharges"], errors="coerce"
)

print("\n--- TOTAL CHARGES AFTER CONVERSION ---")
print("Missing values:", df["TotalCharges"].isnull().sum())
