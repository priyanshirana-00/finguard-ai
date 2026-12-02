import json
from functools import lru_cache
from pathlib import Path

import joblib
import pandas as pd
from fastapi import HTTPException, status

ARTIFACT_DIR = Path(__file__).resolve().parents[1] / "ml" / "artifacts"
RISK_LOW_MAX = 0.35
RISK_MEDIUM_MAX = 0.65


@lru_cache(maxsize=1)
def get_model():
    model_path = ARTIFACT_DIR / "best_model.joblib"
    if not model_path.exists():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Trained models are missing. Run `python ml/train.py` from the backend folder.",
        )
    return joblib.load(model_path)


@lru_cache(maxsize=1)
def get_metrics() -> dict:
    metrics_path = ARTIFACT_DIR / "metrics.json"
    if not metrics_path.exists():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Model metrics are missing. Run `python ml/train.py` from the backend folder.",
        )
    with metrics_path.open(encoding="utf-8") as file:
        return json.load(file)


def classify_risk(probability: float) -> str:
    if probability < RISK_LOW_MAX:
        return "Low"
    if probability < RISK_MEDIUM_MAX:
        return "Medium"
    return "High"


def predict_customer(customer_data: dict) -> dict:
    features = pd.DataFrame([{key: value for key, value in customer_data.items() if key != "customerID"}])
    try:
        probability = float(get_model().predict_proba(features)[0, 1])
    except HTTPException:
        raise
    except (ValueError, KeyError, TypeError) as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Customer data could not be processed: {error}",
        ) from error
    predicted = probability >= 0.5
    return {
        "predicted_churn": predicted,
        "probability": probability,
        "risk": classify_risk(probability),
        "model": get_metrics()["selected_model"],
    }
