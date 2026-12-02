# FinGuard AI

FinGuard AI is an academic customer-churn analytics and prediction application. It combines a React dashboard with a FastAPI service, a scikit-learn training and prediction pipeline, and SQLite-backed prediction history.

> **Academic/demo use:** FinGuard AI has no authentication, user accounts, sessions, or role-based access control. Its API is directly accessible, so run it only on a local or otherwise trusted network; CORS is not an access-control mechanism. Do not use this application to make consequential decisions about real customers.

## Problem statement

Customer churn makes it difficult for subscription businesses to understand which customers may leave and where retention efforts could be useful. This project explores how historical customer and service data can be summarized and used to estimate churn probability with conventional machine-learning models.

## Objectives

- Explore customer churn patterns in a locally supplied Telco customer dataset.
- Train and compare multiple scikit-learn classification pipelines.
- Provide a dashboard and forms for single-customer and CSV batch predictions.
- Explain model results using common classification metrics.
- Persist prediction results locally so they can be reviewed and filtered.

## Key features

- Dataset-backed dashboard with customer counts, churn rates, contract/tenure charts, and retained-customer charges.
- Single-customer churn prediction with probability and Low/Medium/High risk bands.
- CSV batch predictions for up to 1,000 rows and a 5 MB upload limit, with row validation.
- Searchable, risk-filterable prediction history stored in SQLite.
- Model comparison page with evaluation metrics and confusion matrices.
- Direct access to the dashboard and core API features without a login step.

## Technology stack

| Area | Technologies |
|---|---|
| Frontend | React 18, React Router, Recharts, Lucide React, Vite |
| Backend | Python, FastAPI, Pydantic, SQLAlchemy, Uvicorn |
| Machine learning | scikit-learn, Pandas, NumPy, Joblib |
| Storage | SQLite by default; SQLAlchemy URL can be configured |
| Tests/build | pytest, Vite production build |

## Project architecture

```text
Browser
  React + Vite frontend
       | JSON / CSV over HTTP; no login or token required
       v
  FastAPI API
       |-- Pandas reads the optional local dataset for dashboard statistics
       |-- scikit-learn pipelines loaded from backend/ml/artifacts/
       |-- SQLAlchemy writes prediction history to SQLite
       v
  backend/database/finguard.db (created locally)
```

See [docs/PROJECT_ARCHITECTURE.md](docs/PROJECT_ARCHITECTURE.md) for component responsibilities and [docs/PROJECT_WORKFLOW.md](docs/PROJECT_WORKFLOW.md) for the data, training, prediction, and test workflows.

## Folder structure

```text
FinGuard_AI/
├── backend/
│   ├── database/          SQLAlchemy tables and database setup
│   ├── ml/                preprocessing, training, and saved model artifacts
│   ├── routes/            FastAPI endpoints and request validation
│   ├── services/          dashboard and prediction logic
│   ├── tests/             API and preprocessing tests
│   ├── main.py            FastAPI application
│   ├── requirements.txt   pinned Python dependencies
│   └── .env.example       safe local configuration template
├── dataset/               dataset instructions; CSV is local-only and ignored by Git
├── docs/                  architecture and workflow notes
├── frontend/
│   ├── src/               React application, API client, and styles
│   ├── package.json       frontend scripts and dependencies
│   └── .env.example       frontend API URL template
├── reports/               test report and GitHub readiness report
├── screenshots/           instructions for adding genuine screenshots
├── .gitignore
└── README.md
```

## Dataset information and source

The application expects a 7,043-row, 21-column Telco Customer Churn CSV at `dataset/WA_Fn-UseC_-Telco-Customer-Churn.csv`. The local copy currently used for development contains a customer identifier, service and billing fields, and the `Churn` label. The ID and target are excluded from the 19 model input features. The CSV is excluded from Git because its original source and redistribution license are **UNCONFIRMED**.

The exact original source URL and redistribution license are **UNCONFIRMED**. No download link or license is asserted. Obtain the CSV only from a source you are authorized to use, and confirm the applicable terms before redistributing it. See [dataset/README.md](dataset/README.md) for the expected filename, local placement, and verification steps. The CSV is not deleted from the developer's local computer.

Single and batch predictions use the saved model artifacts and do not require the training CSV. The dashboard overview and training/data-analysis workflows do require it. If it is absent, the dashboard reports that dataset-backed statistics are unavailable, while model inference remains available.

## Data preprocessing

The shared loader in `backend/ml/preprocessing.py`:

1. Loads the expected local CSV using a path resolved from the Python source file, not the current working directory.
2. Checks required dataset columns.
3. Converts `TotalCharges` to numeric; the current local source copy has 11 blank entries, which become missing values.
4. Removes `customerID` and `Churn` from the features and maps `Churn` (`No`/`Yes`) to numeric labels (`0`/`1`).
5. Leaves imputation and encoding to each scikit-learn pipeline, fitted only on its training data.

## Machine-learning workflow

Training uses one stratified 80/20 train/test split with `random_state=42` (5,634 training rows and 1,409 test rows). All model pipelines are fitted on the training partition. The random-forest grid search uses 3-fold cross-validation on training data; the held-out test partition is used for final comparison.

### Models implemented

1. **Baseline logistic regression:** median numeric imputation, most-frequent categorical imputation, one-hot encoding, no scaling or class weighting.
2. **Improved logistic regression:** the same categorical handling, numeric standardization, and balanced class weights.
3. **Tuned random forest:** training-fold preprocessing and a grid over 120/220 trees and unlimited/12 maximum depth, with minimum leaf size 2.

The model with the highest held-out ROC-AUC is saved as `best_model.joblib`. Risk labels are Low below 0.35 probability, Medium from 0.35 to below 0.65, and High at or above 0.65. The binary churn prediction uses a 0.50 probability threshold. These bands describe model output, not certainty about an individual customer.

### Evaluation metrics

The following values are from the repository's generated `backend/ml/artifacts/metrics.json` (seed 42, stratified split). The confusion-matrix order is `[[true negative, false positive], [false negative, true positive]]`; churn is the positive class.

| Model | Accuracy | Precision | Recall | F1-score | ROC-AUC | Confusion matrix |
|---|---:|---:|---:|---:|---:|---|
| Iteration 1 - Baseline logistic regression | 0.805 | 0.655 | 0.559 | 0.603 | **0.843** | `[[925, 110], [165, 209]]` |
| Iteration 2 - Improved logistic regression | 0.738 | 0.504 | **0.783** | 0.614 | 0.841 | `[[747, 288], [81, 293]]` |
| Iteration 3 - Tuned random forest | 0.758 | 0.532 | 0.738 | **0.618** | 0.837 | `[[792, 243], [98, 276]]` |

Iteration 1 is selected by held-out ROC-AUC. Metrics describe this specific split and are not guarantees of future performance.

## Backend architecture

`backend/main.py` configures the FastAPI app, loads the optional `backend/.env`, creates database tables at startup, and applies the configured CORS policy. `backend/routes/api.py` defines request schemas, CSV validation, and endpoints. The `backend/services/` modules implement dashboard calculations and model inference. SQLAlchemy creates the local database on startup.

All API routes, including dashboard, prediction, history, metrics, and health routes, are accessible without authentication. The application does not implement login, registration, logout, user sessions, or role-based authorization. Keep the backend bound to localhost or a trusted network; do not expose it directly to the public internet.

## Frontend architecture

`frontend/src/App.jsx` contains direct navigation to the dashboard, single prediction form, batch uploader, prediction history, and model comparison. `frontend/src/api.js` sends API requests without storing or attaching authentication tokens. Vite reads `VITE_API_URL` at build time; its local default is `http://127.0.0.1:8000`.

## API documentation and endpoints

When the backend is running, interactive OpenAPI documentation is available at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs). Every endpoint below is directly accessible without a login or bearer token. Do not expose the API to untrusted networks.

| Method | Endpoint | Purpose |
|---|---|---|
| `GET` | `/api/health` | Service and model-artifact health |
| `GET` | `/api/dashboard/stats` | Dataset totals, churn ratio, retained charges, and chart series (requires the local CSV) |
| `POST` | `/api/predictions/single` | Validate, score, and save one customer |
| `POST` | `/api/predictions/batch` | Validate, score, and save up to 1,000 CSV rows (5 MB maximum) |
| `GET` | `/api/predictions/history` | Paginated history; optional `search`, `risk`, `limit`, and `offset` |
| `GET` | `/api/models/metrics` | Test metrics, confusion matrices, thresholds, and model comparison |

Prediction input fields are based on the Telco dataset: `gender`, `SeniorCitizen`, `Partner`, `Dependents`, `tenure`, `PhoneService`, `MultipleLines`, `InternetService`, `OnlineSecurity`, `OnlineBackup`, `DeviceProtection`, `TechSupport`, `StreamingTV`, `StreamingMovies`, `Contract`, `PaperlessBilling`, `PaymentMethod`, `MonthlyCharges`, and `TotalCharges`. `customerID` is optional and is excluded from model features. The API validates category values and numeric ranges; CSV validation occurs before any rows are saved.

## Database and prediction history

SQLAlchemy stores prediction results and customer input JSON in the `predictions` table. By default, the SQLite file is created at `backend/database/finguard.db`. It is local runtime data, excluded by `.gitignore`, and not needed to clone the project. Set `DATABASE_URL` if you want to use another SQLAlchemy-supported database. No migration framework is configured; tables are initialized with `create_all` at application startup.

## Installation requirements

- Windows 10/11 with PowerShell.
- Python 3.11 or newer and `pip`.
- Node.js 18 or newer and npm.
- Git to clone the repository.

The included Python dependencies are pinned in `backend/requirements.txt`; the frontend lockfile is `frontend/package-lock.json`. The repository does not require the original development virtual environment or `node_modules`.

## Setup on Windows

From PowerShell, clone the repository and enter its folder:

```powershell
git clone YOUR_REPOSITORY_URL
Set-Location .\FinGuard_AI
```

Create a fresh backend environment and install the pinned packages:

```powershell
Set-Location .\backend
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r .\requirements.txt
Copy-Item .\.env.example .\.env
notepad .\.env
```

No credentials are required. The copied `backend/.env` is optional and contains only non-secret settings such as the allowed browser origins and optional database URL. Do not commit `.env`; it is ignored by Git. To use a non-local frontend origin, add it to the comma-separated `FRONTEND_ORIGINS` value. CORS controls browser origins only; it does not prevent other clients from calling the API.

Install the frontend dependencies in another terminal:

```powershell
Set-Location .\FinGuard_AI\frontend
npm ci
Copy-Item .\.env.example .\.env
```

The saved model artifacts and metrics are ready for local inference. Set up the CSV as described in [dataset/README.md](dataset/README.md) to enable the overview dashboard and dataset-dependent workflows. To retrain the models, the local CSV must be present.

## How to run the backend

From the project root:

```powershell
Set-Location .\backend
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
```

Check `http://127.0.0.1:8000/api/health`; a ready model reports `"model_ready": true`. API documentation is at `http://127.0.0.1:8000/docs`.

## How to run the frontend

In another PowerShell terminal:

```powershell
Set-Location .\FinGuard_AI\frontend
npm run dev
```

Open `http://localhost:5173`. To run both local development servers with the convenience launcher, double-click `START_FINGUARD.bat` from the project root after completing setup.

## How to train the ML models

From the backend directory:

```powershell
Set-Location .\backend
.\.venv\Scripts\python.exe .\ml\train.py
```

Training rewrites the three iteration pipelines, the selected `best_model.joblib`, and `metrics.json` under `backend/ml/artifacts/`. It reads the local CSV and does not download data. Model files are included so cloning and running inference does not require an initial training run.

The local CSV must first be obtained from an authorized source and placed at `dataset/WA_Fn-UseC_-Telco-Customer-Churn.csv`. If the file is absent, preprocessing and training stop with an error that points to `dataset/README.md`. No dummy dataset is substituted.

## How to run tests

From the project root after installing backend requirements:

```powershell
.\backend\.venv\Scripts\python.exe -m pytest .\backend\tests -q
```

Build the frontend from its directory:

```powershell
Set-Location .\frontend
npm run build
```

There is currently no frontend automated test runner configured; `npm run build` checks the production bundle.

The backend tests that exercise preprocessing and dashboard statistics require the local CSV. See [dataset/README.md](dataset/README.md) for placement instructions.

## Screenshots

No application screenshots are included yet. See [screenshots/README.md](screenshots/README.md) for genuine screenshots to capture and privacy checks to perform before adding them.

## Limitations and future improvements

- The application has no authentication or authorization. All API routes are open; keep the backend on localhost or a trusted network. Add an appropriate access-control layer before any deployment that needs to serve untrusted users.
- The project has no database migration workflow and no frontend automated test suite.
- Dataset-specific test metrics do not establish production performance, fairness, or causation; evaluate on representative, appropriately governed data before any real use.
- Future work could add model calibration and monitoring, a reviewed explanation workflow, database migrations, frontend tests, and deployment configuration with HTTPS and suitable access controls where required.
- A project license has not been added. The dataset source and redistribution license are **UNCONFIRMED**; confirm both before redistributing the CSV or selecting a license for a public release.

## Author and academic project information

- **Project:** FinGuard AI
- **Context:** BCA academic project
- **Author, institution, mentor, and academic session:** Add the confirmed details before publication; they were not supplied in the project files.

This repository is intended as a learning and demonstration project. Model predictions are estimates and should not be treated as financial, contractual, or other high-impact decisions.
