import csv
import io
import json
from datetime import timezone
from typing import Literal

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from pydantic import BaseModel, Field, ValidationError
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from database.db import get_db
from database.models import PredictionRecord
from services.auth import authenticate, require_auth
from services.dashboard import get_dashboard_statistics
from services.prediction import ARTIFACT_DIR, get_metrics, predict_customer

router = APIRouter(prefix="/api")
protected = [Depends(require_auth)]


class LoginRequest(BaseModel):
    email: str = Field(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=254)
    password: str = Field(min_length=1, max_length=128)


class CustomerInput(BaseModel):
    customerID: str | None = Field(default=None, max_length=100)
    gender: Literal["Female", "Male"]
    SeniorCitizen: int = Field(ge=0, le=1)
    Partner: Literal["Yes", "No"]
    Dependents: Literal["Yes", "No"]
    tenure: int = Field(ge=0, le=72)
    PhoneService: Literal["Yes", "No"]
    MultipleLines: Literal["Yes", "No", "No phone service"]
    InternetService: Literal["DSL", "Fiber optic", "No"]
    OnlineSecurity: Literal["Yes", "No", "No internet service"]
    OnlineBackup: Literal["Yes", "No", "No internet service"]
    DeviceProtection: Literal["Yes", "No", "No internet service"]
    TechSupport: Literal["Yes", "No", "No internet service"]
    StreamingTV: Literal["Yes", "No", "No internet service"]
    StreamingMovies: Literal["Yes", "No", "No internet service"]
    Contract: Literal["Month-to-month", "One year", "Two year"]
    PaperlessBilling: Literal["Yes", "No"]
    PaymentMethod: Literal[
        "Electronic check",
        "Mailed check",
        "Bank transfer (automatic)",
        "Credit card (automatic)",
    ]
    MonthlyCharges: float = Field(ge=0, allow_inf_nan=False)
    TotalCharges: float = Field(ge=0, allow_inf_nan=False)


def store_prediction(
    db: Session, customer: dict, result: dict, source: str
) -> PredictionRecord:
    record = PredictionRecord(
        customer_id=customer.get("customerID") or "New customer",
        predicted_churn=result["predicted_churn"],
        probability=result["probability"],
        risk=result["risk"],
        source=source,
        customer_data=json.dumps(customer),
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def serialize_record(record: PredictionRecord) -> dict:
    created_at = record.created_at
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    return {
        "id": record.id,
        "customer_id": record.customer_id,
        "predicted_churn": record.predicted_churn,
        "probability": record.probability,
        "risk": record.risk,
        "source": record.source,
        "customer_data": json.loads(record.customer_data),
        "created_at": created_at.isoformat(),
    }


@router.get("/health")
def health_check() -> dict:
    model_ready = (ARTIFACT_DIR / "best_model.joblib").is_file() and (
        ARTIFACT_DIR / "metrics.json"
    ).is_file()
    return {
        "status": "ok",
        "service": "FinGuard AI",
        "model_ready": model_ready,
    }


@router.post("/auth/login")
def login(request: LoginRequest) -> dict:
    return {
        "access_token": authenticate(request.email, request.password),
        "token_type": "bearer",
    }


@router.get("/dashboard/stats", dependencies=protected)
def dashboard_stats() -> dict:
    try:
        return get_dashboard_statistics()
    except FileNotFoundError as error:
        raise HTTPException(status_code=503, detail=str(error)) from error


@router.post("/predictions/single", status_code=status.HTTP_201_CREATED, dependencies=protected)
def single_prediction(
    customer: CustomerInput, db: Session = Depends(get_db)
) -> dict:
    customer_data = customer.model_dump()
    result = predict_customer(customer_data)
    record = store_prediction(db, customer_data, result, "single")
    return {**result, "prediction_id": record.id}


@router.post("/predictions/batch", status_code=status.HTTP_201_CREATED, dependencies=protected)
async def batch_prediction(
    file: UploadFile = File(...), db: Session = Depends(get_db)
) -> dict:
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Upload a .csv file.")
    if file.size is not None and file.size > 5 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="CSV files must be 5 MB or smaller.")
    raw_content = await file.read(5 * 1024 * 1024 + 1)
    if len(raw_content) > 5 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="CSV files must be 5 MB or smaller.")
    try:
        text = raw_content.decode("utf-8-sig")
        reader = csv.DictReader(io.StringIO(text))
        if not reader.fieldnames:
            raise ValueError("CSV has no header row.")
        expected_fields = set(CustomerInput.model_fields) - {"customerID"}
        missing_fields = sorted(expected_fields - set(reader.fieldnames))
        if missing_fields:
            raise ValueError(f"Missing required columns: {', '.join(missing_fields)}")
        rows = list(reader)
        if not rows:
            raise ValueError("CSV must contain at least one customer row.")
        if len(rows) > 1000:
            raise HTTPException(status_code=413, detail="A batch can contain at most 1,000 rows.")
        validated = []
        validation_errors = []
        for row_number, row in enumerate(rows, start=2):
            try:
                validated.append(CustomerInput.model_validate(row))
            except ValidationError as error:
                validation_errors.extend(
                    {
                        "row": row_number,
                        "field": ".".join(str(part) for part in item["loc"]),
                        "message": item["msg"],
                    }
                    for item in error.errors()
                )
        if validation_errors:
            raise HTTPException(
                status_code=422,
                detail={
                    "message": "One or more CSV rows are invalid.",
                    "errors": validation_errors,
                },
            )
    except HTTPException:
        raise
    except (UnicodeDecodeError, csv.Error) as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

    results = []
    for customer_model in validated:
        customer_data = customer_model.model_dump()
        prediction = predict_customer(customer_data)
        record = store_prediction(db, customer_data, prediction, "batch")
        results.append(
            {
                "prediction_id": record.id,
                "customer_id": record.customer_id,
                **prediction,
            }
        )
    return {"count": len(results), "predictions": results}


@router.get("/predictions/history", dependencies=protected)
def prediction_history(
    search: str = Query(default="", max_length=100),
    risk: str | None = Query(default=None, pattern="^(Low|Medium|High)$"),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> dict:
    statement = select(PredictionRecord)
    count_statement = select(func.count()).select_from(PredictionRecord)
    if search:
        filter_clause = PredictionRecord.customer_id.ilike(f"%{search}%")
        statement = statement.where(filter_clause)
        count_statement = count_statement.where(filter_clause)
    if risk:
        statement = statement.where(PredictionRecord.risk == risk)
        count_statement = count_statement.where(PredictionRecord.risk == risk)
    records = db.scalars(
        statement.order_by(desc(PredictionRecord.created_at)).offset(offset).limit(limit)
    ).all()
    return {
        "items": [serialize_record(record) for record in records],
        "total": db.scalar(count_statement) or 0,
        "limit": limit,
        "offset": offset,
    }


@router.get("/models/metrics", dependencies=protected)
def model_metrics() -> dict:
    return get_metrics()
