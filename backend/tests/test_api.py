import csv
import io

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from database.db import Base, get_db
from database import models  # noqa: F401
from main import app
from services import dashboard


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("FIN_GUARD_USERNAME", "test-user@example.invalid")
    monkeypatch.setenv("FIN_GUARD_PASSWORD", "test-password")
    test_engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=test_engine)
    test_sessions = sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)

    def override_get_db():
        db = test_sessions()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    test_engine.dispose()


@pytest.fixture
def auth_headers(client):
    response = client.post(
        "/api/auth/login",
        json={"email": "test-user@example.invalid", "password": "test-password"},
    )
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def customer_payload():
    return {
        "customerID": "TEST-1001",
        "gender": "Female",
        "SeniorCitizen": 0,
        "Partner": "Yes",
        "Dependents": "No",
        "tenure": 12,
        "PhoneService": "Yes",
        "MultipleLines": "No",
        "InternetService": "Fiber optic",
        "OnlineSecurity": "No",
        "OnlineBackup": "No",
        "DeviceProtection": "No",
        "TechSupport": "No",
        "StreamingTV": "No",
        "StreamingMovies": "No",
        "Contract": "Month-to-month",
        "PaperlessBilling": "Yes",
        "PaymentMethod": "Electronic check",
        "MonthlyCharges": 70.0,
        "TotalCharges": 840.0,
    }


def test_health_is_public(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert isinstance(response.json()["model_ready"], bool)


def test_cors_preflight_allows_local_frontend_and_post(client):
    response = client.options(
        "/api/auth/login",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert "POST" in response.headers["access-control-allow-methods"]
    assert response.headers.get("access-control-allow-credentials") != "true"


def test_login_rejects_invalid_password(client):
    response = client.post(
        "/api/auth/login",
        json={"email": "test-user@example.invalid", "password": "wrong"},
    )
    assert response.status_code == 401


def test_login_requires_credentials_to_be_configured(client, monkeypatch):
    monkeypatch.delenv("FIN_GUARD_USERNAME")
    monkeypatch.delenv("FIN_GUARD_PASSWORD")

    response = client.post(
        "/api/auth/login",
        json={"email": "admin@example.com", "password": "not-configured"},
    )

    assert response.status_code == 503
    assert "Login is not configured" in response.json()["detail"]


def test_protected_dashboard_requires_login(client):
    response = client.get("/api/dashboard/stats")
    assert response.status_code == 401


def test_dashboard_returns_dataset_statistics(client, auth_headers):
    response = client.get("/api/dashboard/stats", headers=auth_headers)
    assert response.status_code == 200
    body = response.json()
    assert body["total_customers"] == 7043
    assert body["churned_customers"] == 1869
    assert 0 < body["churn_rate"] < 1
    assert body["charts"]["contracts"]
    assert body["insights"]["highest_churn_contract"]["rate"] > 0


def test_dashboard_returns_helpful_error_when_dataset_is_missing(
    client, auth_headers, monkeypatch, tmp_path
):
    monkeypatch.setattr(dashboard, "DATASET_PATH", tmp_path / "missing.csv")
    dashboard.get_dashboard_statistics.cache_clear()
    try:
        response = client.get("/api/dashboard/stats", headers=auth_headers)
    finally:
        dashboard.get_dashboard_statistics.cache_clear()

    assert response.status_code == 503
    assert "dataset/README.md" in response.json()["detail"]


def test_single_prediction_is_scored_and_saved(client, auth_headers):
    response = client.post(
        "/api/predictions/single",
        headers=auth_headers,
        json=customer_payload(),
    )
    assert response.status_code == 201
    body = response.json()
    assert body["prediction_id"] > 0
    assert 0 <= body["probability"] <= 1
    assert body["risk"] in {"Low", "Medium", "High"}
    assert isinstance(body["predicted_churn"], bool)


def test_saved_model_prediction_does_not_require_dataset(
    client, auth_headers, monkeypatch, tmp_path
):
    monkeypatch.setattr(dashboard, "DATASET_PATH", tmp_path / "missing.csv")

    response = client.post(
        "/api/predictions/single",
        headers=auth_headers,
        json=customer_payload(),
    )

    assert response.status_code == 201
    assert 0 <= response.json()["probability"] <= 1


def test_single_prediction_rejects_unknown_categories(client, auth_headers):
    invalid_category = customer_payload()
    invalid_category["InternetService"] = "Satellite"
    category_response = client.post(
        "/api/predictions/single",
        headers=auth_headers,
        json=invalid_category,
    )
    assert category_response.status_code == 422

    history = client.get("/api/predictions/history", headers=auth_headers)
    assert history.json()["total"] == 0


def test_batch_prediction_validates_scores_and_persists_rows(
    client, auth_headers, monkeypatch, tmp_path
):
    monkeypatch.setattr(dashboard, "DATASET_PATH", tmp_path / "missing.csv")
    customer = customer_payload()
    columns = list(customer)
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=columns)
    writer.writeheader()
    writer.writerow(customer)
    writer.writerow({**customer, "customerID": "TEST-1002", "tenure": 48})
    response = client.post(
        "/api/predictions/batch",
        headers=auth_headers,
        files={"file": ("customers.csv", output.getvalue(), "text/csv")},
    )
    assert response.status_code == 201
    assert response.json()["count"] == 2
    assert all(0 <= row["probability"] <= 1 for row in response.json()["predictions"])


def test_batch_prediction_reports_invalid_row(client, auth_headers):
    customer = customer_payload()
    customer["tenure"] = -1
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=list(customer))
    writer.writeheader()
    writer.writerow(customer)
    response = client.post(
        "/api/predictions/batch",
        headers=auth_headers,
        files={"file": ("customers.csv", output.getvalue(), "text/csv")},
    )
    assert response.status_code == 422
    assert response.json()["detail"]["errors"][0]["row"] == 2


def test_history_and_model_metrics_are_available(client, auth_headers):
    prediction = client.post(
        "/api/predictions/single",
        headers=auth_headers,
        json=customer_payload(),
    )
    assert prediction.status_code == 201
    history = client.get("/api/predictions/history", headers=auth_headers)
    metrics = client.get("/api/models/metrics", headers=auth_headers)
    assert history.status_code == 200
    assert history.json()["total"] == 1
    assert metrics.status_code == 200
    assert set(metrics.json()["models"]) == {"iteration_1", "iteration_2", "iteration_3"}
    assert all("confusion_matrix" in item for item in metrics.json()["models"].values())
