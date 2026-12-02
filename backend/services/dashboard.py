from functools import lru_cache
from pathlib import Path

import pandas as pd

DATASET_PATH = (
    Path(__file__).resolve().parents[2]
    / "dataset"
    / "WA_Fn-UseC_-Telco-Customer-Churn.csv"
)


@lru_cache(maxsize=1)
def get_dashboard_statistics() -> dict:
    if not DATASET_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found at {DATASET_PATH}. Place the authorized CSV there; "
            "see dataset/README.md for instructions."
        )
    data = pd.read_csv(DATASET_PATH)
    data["Churn"] = data["Churn"].eq("Yes")
    data["tenure_group"] = pd.cut(
        data["tenure"],
        bins=[-1, 12, 24, 48, 72],
        labels=["0-12 months", "13-24 months", "25-48 months", "49-72 months"],
    )
    contract_summary = (
        data.groupby("Contract", observed=False)["Churn"]
        .agg(["count", "sum"])
        .reset_index()
    )
    tenure_summary = (
        data.groupby("tenure_group", observed=False)["Churn"]
        .agg(["count", "sum"])
        .reset_index()
    )
    payment_summary = (
        data.groupby("PaymentMethod", observed=False)["Churn"]
        .agg(["count", "sum"])
        .reset_index()
    )
    contract_rates = contract_summary.assign(
        churn_rate=contract_summary["sum"] / contract_summary["count"]
    )
    tenure_rates = tenure_summary.assign(
        churn_rate=tenure_summary["sum"] / tenure_summary["count"]
    )
    highest_contract = contract_rates.loc[contract_rates["churn_rate"].idxmax()]
    highest_tenure = tenure_rates.loc[tenure_rates["churn_rate"].idxmax()]
    return {
        "total_customers": int(len(data)),
        "churned_customers": int(data["Churn"].sum()),
        "churn_rate": float(data["Churn"].mean()),
        "retained_customers": int((~data["Churn"]).sum()),
        "monthly_recurring_revenue": round(
            float(pd.to_numeric(data.loc[~data["Churn"], "MonthlyCharges"]).sum()), 2
        ),
        "insights": {
            "highest_churn_contract": {
                "name": highest_contract["Contract"],
                "rate": float(highest_contract["churn_rate"]),
            },
            "highest_churn_tenure": {
                "name": str(highest_tenure["tenure_group"]),
                "rate": float(highest_tenure["churn_rate"]),
            },
        },
        "charts": {
            "churn_distribution": [
                {"name": "Retained", "value": int((~data["Churn"]).sum())},
                {"name": "Churned", "value": int(data["Churn"].sum())},
            ],
            "contracts": [
                {
                    "name": row["Contract"],
                    "customers": int(row["count"]),
                    "churned": int(row["sum"]),
                }
                for _, row in contract_summary.iterrows()
            ],
            "tenure": [
                {
                    "name": str(row["tenure_group"]),
                    "customers": int(row["count"]),
                    "churned": int(row["sum"]),
                }
                for _, row in tenure_summary.iterrows()
            ],
            "payment_methods": [
                {
                    "name": row["PaymentMethod"],
                    "customers": int(row["count"]),
                    "churned": int(row["sum"]),
                }
                for _, row in payment_summary.iterrows()
            ],
        },
    }
