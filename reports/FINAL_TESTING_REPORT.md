# FinGuard AI - Final Testing Report

**Publication-preparation verification:** 2026-12-02

## Summary

| Check | Result | Evidence |
|---|---|---|
| Backend automated tests | PASS | `14 passed`; one upstream Starlette/httpx deprecation warning |
| Python dependency consistency | PASS | `pip check`: `No broken requirements found.` |
| Requirements installation parsing | PASS | `pip install --dry-run --no-index -r .\backend\requirements.txt` parsed all pinned requirements |
| Frontend production build | PASS | `npm run build` completed with Vite 6.4.6 |
| CORS preflight | PASS | API test confirms the local frontend origin and POST method are accepted; Authorization is not allowed |
| Authentication removal | PASS | Core route tests call the API without credentials; the removed `/api/auth/login` route returns HTTP 404 |
| Dataset and artifact paths | PASS | The local CSV exists at the expected path; training, dashboard, and analysis-script paths resolve from project files |
| Live backend startup | PASS | Fresh Uvicorn process returned health status `ok` and `model_ready: true`; local frontend returned HTTP 200 |

## Commands run

From the project root:

```powershell
.\backend\.venv\Scripts\python.exe -m pip check
.\backend\.venv\Scripts\python.exe -m pip install --dry-run --no-index -r .\backend\requirements.txt
.\backend\.venv\Scripts\python.exe -m pytest .\backend\tests -q
Set-Location .\frontend
npm run build
```

The backend tests completed with:

```text
14 passed, 1 warning
```

The warning comes from the installed Starlette test client deprecating its use of `httpx`; it does not fail the test suite. There is no separate frontend test runner configured.

The backend was also started separately on a temporary local port. Its health endpoint returned `{"status":"ok","service":"FinGuard AI","model_ready":true}`. The temporary server was stopped after verification.

The local CSV remains available at the expected path and is ignored by Git. Tests verify that the dashboard returns HTTP 503 with placement guidance when its dataset path is unavailable, that preprocessing raises a helpful error for a missing CSV, and that single-customer inference still succeeds through the saved model when the dashboard dataset path is unavailable.

## Model evaluation results

These are the values in the generated `backend/ml/artifacts/metrics.json`; this publication-preparation task did not retrain the models.

| Model | Accuracy | Precision | Recall | F1-score | ROC-AUC | Confusion matrix |
|---|---:|---:|---:|---:|---:|---|
| Iteration 1 - Baseline logistic regression | 0.804826 | 0.655172 | 0.558824 | 0.603175 | 0.842556 | `[[925, 110], [165, 209]]` |
| Iteration 2 - Improved logistic regression | 0.738112 | 0.504303 | 0.783422 | 0.613613 | 0.841298 | `[[747, 288], [81, 293]]` |
| Iteration 3 - Tuned random forest | 0.757984 | 0.531792 | 0.737968 | 0.618141 | 0.836630 | `[[792, 243], [98, 276]]` |

The split is stratified 80/20 with random seed 42. Iteration 1 is selected by held-out ROC-AUC. These scores are specific to this dataset and split and should not be read as a guarantee of future performance.

## Scope and known limitations

- Automated backend tests and the production frontend build were run for this preparation.
- No new browser-based end-to-end session was run as part of this verification.
- The frontend has no configured automated test suite.
- The application intentionally has no authentication or authorization. All API routes are directly accessible; use only on localhost or a trusted network.
- The test run retains one upstream Starlette/httpx deprecation warning.
