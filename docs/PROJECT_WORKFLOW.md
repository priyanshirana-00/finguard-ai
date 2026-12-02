# FinGuard AI project workflow

## Dataset to evaluation

1. Obtain the CSV from an authorized source and place it at `dataset/WA_Fn-UseC_-Telco-Customer-Churn.csv`. Its source and redistribution license are currently unconfirmed; see `dataset/README.md`.
2. `backend/ml/preprocessing.py` resolves that local CSV relative to the source file and validates required columns.
3. The loader converts `TotalCharges` to numeric, drops the customer identifier, and converts the churn label to 0/1.
4. `backend/ml/train.py` creates one stratified 80/20 split using seed 42.
5. Three model pipelines fit imputers, encoders, scaling (where applicable), and classifiers using training-only data.
6. The random forest is selected through a 3-fold grid search that uses only the training partition.
7. Each model is measured on the same held-out test partition using accuracy, precision, recall, F1-score, ROC-AUC, and a confusion matrix.
8. The model with the highest held-out ROC-AUC is saved as `best_model.joblib`. The evaluation data is serialized to `metrics.json`.

## Application startup

1. Create a Python environment and install `backend/requirements.txt`. Copy `backend/.env.example` to `.env` only if you need to customize the browser origins or database URL; no credentials are required.
2. Place the authorized dataset at the expected local path if dashboard statistics or training are needed.
3. Start Uvicorn from the `backend` directory. FastAPI loads the configuration, initializes the SQLite table, and exposes the API; startup and model inference do not require the dataset CSV.
4. Start Vite from `frontend`; it uses `VITE_API_URL` or the local API default.
5. Open the frontend directly. It calls the API without login or bearer tokens; all API routes are publicly accessible, so keep the backend on localhost or a trusted network.

## Prediction flow

### Single prediction

1. The React form gathers the customer service/billing fields and submits JSON.
2. FastAPI validates categories and numeric bounds with Pydantic.
3. The prediction service excludes optional `customerID`, loads the selected fitted pipeline, and calculates churn probability. It uses saved model artifacts and does not read the training CSV.
4. The API assigns the existing binary prediction threshold (0.50) and Low/Medium/High presentation band, then writes the input and result to SQLite.
5. The browser displays the result; history can retrieve the saved entry.

### CSV batch

1. The user uploads a CSV (maximum 5 MB and 1,000 rows).
2. The API checks headers, decodes UTF-8 input, validates every row, and rejects invalid input before saving any prediction.
3. Validated rows use the same fitted pipeline and are persisted in SQLite with `source=batch`.
4. The API returns each result and the count; the history endpoint provides searchable and risk-filtered results.

## Test and build workflow

From the project root:

```powershell
.\backend\.venv\Scripts\python.exe -m pytest .\backend\tests -q
Set-Location .\frontend
npm run build
```

The backend tests exercise public health and core routes, verify that the removed login route returns 404, and cover dataset statistics, prediction validation/persistence, CSV validation, history, model metrics, and preprocessing. Dataset statistics and preprocessing tests require the local CSV at the documented path. There is no separate frontend test runner configured; the Vite production build is the current frontend check.
