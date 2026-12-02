# FinGuard AI project architecture

## System overview

```text
                         +-----------------------------+
                         | Browser                     |
                         | React UI, React Router,     |
                         | Recharts, local token store |
                         +--------------+--------------+
                                        |
                              HTTP JSON / multipart CSV
                              bearer token on protected
                              API calls; CORS allow-list
                                        |
                         +--------------v--------------+
                         | FastAPI application         |
                         | main.py, routes/api.py      |
                         +--+-----------+-----------+--+
                            |           |           |
                +-----------v--+  +-----v-----+  +--v-----------------+
                | services/    |  | database/ |  | ml/artifacts/     |
                | auth, stats, |  | SQLAlchemy|  | joblib pipelines  |
                | prediction   |  | SQLite    |  | and metrics JSON  |
                +------+-------+  +-----------+  +-------------------+
                       |
           +-----------v------------+
           | local dataset CSV      |
           | Pandas dashboard stats |
           | and model training     |
           +------------------------+
```

## Responsibilities

- **`frontend/src/App.jsx`:** application routes and screens for login, overview, single predictions, batch upload, history, and model evaluation.
- **`frontend/src/api.js`:** API URL configuration, request construction, bearer-token attachment, and user-facing API errors.
- **`backend/main.py`:** loads optional backend environment configuration, configures FastAPI/CORS, and initializes SQLAlchemy tables at startup.
- **`backend/routes/api.py`:** endpoint definitions, Pydantic input validation, authentication dependencies, batch CSV checks, and history serialization.
- **`backend/services/auth.py`:** compares configured local demo credentials and manages process-memory bearer-token expiry.
- **`backend/services/dashboard.py`:** computes portfolio statistics and chart series from the local dataset CSV.
- **`backend/services/prediction.py`:** loads cached model/metrics artifacts, predicts probability, and assigns the displayed risk band.
- **`backend/database/`:** SQLAlchemy engine, session dependency, and prediction record schema. SQLite is the local default; runtime database files are not versioned.
- **`backend/ml/`:** dataset preprocessing and repeatable training/evaluation code. Fitted preprocessing remains inside each model pipeline.
- **`backend/tests/`:** API-level tests and dataset preprocessing checks.

## Runtime configuration

`backend/.env` can define `FIN_GUARD_USERNAME`, `FIN_GUARD_PASSWORD`, `FRONTEND_ORIGINS`, and optionally `DATABASE_URL`. See `backend/.env.example`. `frontend/.env` can define `VITE_API_URL`; see `frontend/.env.example`. The examples contain placeholders/local URLs only. Secret-bearing `.env` files and the local database are ignored by Git.

The API allows only the configured browser origins, GET/POST methods, and Authorization/Content-Type headers. Cookie credentials are not enabled because the application uses bearer authorization headers. The default origins are the two local Vite URLs.

## Data and artifacts

The CSV `dataset/WA_Fn-UseC_-Telco-Customer-Churn.csv` is required locally for dashboard statistics, model training, preprocessing, data analysis, and dataset-dependent tests. It is intentionally excluded from Git because its exact source and redistribution license are **UNCONFIRMED**. See `dataset/README.md` for placement instructions; do not use an unverified download URL.

Single/batch inference uses the saved scikit-learn pipeline, and model metrics use `metrics.json`; neither requires the training CSV. Model artifacts and metrics remain committed for an immediate inference demo. The largest saved artifact is about 18.7 MB. The generated SQLite database and frontend production build are local output and are ignored.

## Security boundary

The login flow is for local demonstration only: credentials are configured by the operator, tokens live in process memory, and the frontend stores the token in local storage. Use a managed identity system, secure cookie/token handling, HTTPS, deployment-specific CORS, and persistent session management before exposing the service to users.
