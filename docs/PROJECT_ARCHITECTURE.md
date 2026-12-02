# FinGuard AI project architecture

## System overview

```text
                         +-----------------------------+
                         | Browser                     |
                         | React UI, React Router,     |
                         | Recharts                     |
                         +--------------+--------------+
                                        |
                              HTTP JSON / multipart CSV
                              no login or token; CORS
                              allow-list for browsers
                                        |
                         +--------------v--------------+
                         | FastAPI application         |
                         | main.py, routes/api.py      |
                         +--+-----------+-----------+--+
                            |           |           |
                +-----------v--+  +-----v-----+  +--v-----------------+
                | services/    |  | database/ |  | ml/artifacts/     |
                | stats,       |  | SQLAlchemy|  | joblib pipelines  |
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

- **`frontend/src/App.jsx`:** direct navigation to the overview, single predictions, batch upload, history, and model evaluation.
- **`frontend/src/api.js`:** API URL configuration, request construction, and user-facing API errors; no token storage or attachment.
- **`backend/main.py`:** loads optional backend environment configuration, configures FastAPI/CORS, and initializes SQLAlchemy tables at startup.
- **`backend/routes/api.py`:** public endpoint definitions, Pydantic input validation, batch CSV checks, and history serialization.
- **`backend/services/dashboard.py`:** computes portfolio statistics and chart series from the local dataset CSV.
- **`backend/services/prediction.py`:** loads cached model/metrics artifacts, predicts probability, and assigns the displayed risk band.
- **`backend/database/`:** SQLAlchemy engine, session dependency, and prediction record schema. SQLite is the local default; runtime database files are not versioned.
- **`backend/ml/`:** dataset preprocessing and repeatable training/evaluation code. Fitted preprocessing remains inside each model pipeline.
- **`backend/tests/`:** API-level tests and dataset preprocessing checks.

## Runtime configuration

`backend/.env` can define `FRONTEND_ORIGINS` and optionally `DATABASE_URL`. See `backend/.env.example`. `frontend/.env` can define `VITE_API_URL`; see `frontend/.env.example`. No authentication credentials are configured or required. Secret-bearing `.env` files and the local database are ignored by Git.

The API allows only the configured browser origins, GET/POST methods, and Content-Type headers. Browser CORS restrictions do not authenticate clients or prevent direct API access. The default origins are the two local Vite URLs.

## Data and artifacts

The CSV `dataset/WA_Fn-UseC_-Telco-Customer-Churn.csv` is required locally for dashboard statistics, model training, preprocessing, data analysis, and dataset-dependent tests. It is intentionally excluded from Git because its exact source and redistribution license are **UNCONFIRMED**. See `dataset/README.md` for placement instructions; do not use an unverified download URL.

Single/batch inference uses the saved scikit-learn pipeline, and model metrics use `metrics.json`; neither requires the training CSV. Model artifacts and metrics remain committed for an immediate inference demo. The largest saved artifact is about 18.7 MB. The generated SQLite database and frontend production build are local output and are ignored.

## Security boundary

The application has no authentication or authorization: there are no login or registration routes, users, roles, tokens, or user sessions. All API endpoints are directly accessible. Run the backend only on localhost or a trusted network, and add suitable access controls before deploying it for untrusted users.
