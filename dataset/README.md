# Local Telco Customer Churn dataset

## Dataset file

- **Dataset name:** Telco Customer Churn (project's expected input file)
- **Expected filename:** `WA_Fn-UseC_-Telco-Customer-Churn.csv`
- **Required location:** `dataset/WA_Fn-UseC_-Telco-Customer-Churn.csv` at the repository root
- **Original source URL:** **UNCONFIRMED**
- **Redistribution license:** **UNCONFIRMED**

The project files do not establish the CSV's original source or whether its terms allow redistribution. No download URL or license is asserted here. Obtain the file from a source you are authorized to use, and confirm its attribution and license before sharing it with others.

## Place and verify your local copy

From the repository root, place the CSV at the exact expected path:

```text
FinGuard_AI/
└── dataset/
    ├── README.md
    └── WA_Fn-UseC_-Telco-Customer-Churn.csv
```

In Windows PowerShell, verify that it is available:

```powershell
Test-Path .\dataset\WA_Fn-UseC_-Telco-Customer-Churn.csv
Get-Item .\dataset\WA_Fn-UseC_-Telco-Customer-Churn.csv
```

`Test-Path` should return `True`. The CSV is excluded by the root `.gitignore`; it stays on your computer and is not included by `git add .`. This README remains tracked so a fresh clone explains how to provide the local file.

## Features that require the CSV

- The dashboard overview and `GET /api/dashboard/stats` read the CSV for aggregate customer, churn, contract, tenure, payment, and retained-charge statistics.
- Model training and evaluation (`backend/ml/train.py`) and preprocessing (`backend/ml/preprocessing.py`) need the CSV.
- The exploratory scripts `backend/analyze_data.py` and `backend/explore_data.py` need the CSV.
- Dataset-loading and dashboard-statistics tests need the CSV; the complete backend test suite expects the local copy.

## Features that do not require the CSV

Single-customer and CSV-batch inference use the saved pipeline at `backend/ml/artifacts/best_model.joblib`; they do not load the training CSV. Model metrics use the saved `metrics.json`, and prediction history uses the local database. These features can run when the model artifacts are present even if the dataset CSV is absent. The overview dashboard will show a clear unavailable-data error until the CSV is placed at the expected location.

If the CSV is missing, training, preprocessing, and analysis scripts will report its expected path and point to this README. Do not replace it with fabricated or unrelated data.
