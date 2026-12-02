"""Train and evaluate the three documented churn model iterations."""

import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import GridSearchCV, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

if __package__:
    from .preprocessing import DATASET_PATH, load_and_preprocess_data
else:
    from preprocessing import DATASET_PATH, load_and_preprocess_data

BACKEND_DIR = Path(__file__).resolve().parents[1]
ARTIFACT_DIR = BACKEND_DIR / "ml" / "artifacts"
RANDOM_STATE = 42


def load_training_data() -> tuple[pd.DataFrame, pd.Series]:
    """Load the project dataset and prepare TotalCharges without leaking IDs."""
    return load_and_preprocess_data(DATASET_PATH)


def make_preprocessor(
    categorical_columns: list[str], numeric_columns: list[str], *, scale_numeric: bool
) -> ColumnTransformer:
    numeric_steps = [("imputer", SimpleImputer(strategy="median"))]
    if scale_numeric:
        numeric_steps.append(("scaler", StandardScaler()))
    return ColumnTransformer(
        transformers=[
            (
                "numeric",
                Pipeline(steps=numeric_steps),
                numeric_columns,
            ),
            (
                "categorical",
                Pipeline(
                    steps=[
                        ("imputer", SimpleImputer(strategy="most_frequent")),
                        (
                            "encoder",
                            OneHotEncoder(handle_unknown="ignore"),
                        ),
                    ]
                ),
                categorical_columns,
            ),
        ]
    )


def evaluate(model: Pipeline, features: pd.DataFrame, target: pd.Series) -> dict:
    predicted = model.predict(features)
    probabilities = model.predict_proba(features)[:, 1]
    return {
        "accuracy": float(accuracy_score(target, predicted)),
        "precision": float(precision_score(target, predicted, zero_division=0)),
        "recall": float(recall_score(target, predicted, zero_division=0)),
        "f1_score": float(f1_score(target, predicted, zero_division=0)),
        "roc_auc": float(roc_auc_score(target, probabilities)),
        "confusion_matrix": confusion_matrix(target, predicted, labels=[0, 1]).tolist(),
    }


def train_models() -> dict:
    """Fit all three iterations using one stratified, held-out test split."""
    features, target = load_training_data()
    x_train, x_test, y_train, y_test = train_test_split(
        features,
        target,
        test_size=0.2,
        random_state=RANDOM_STATE,
        stratify=target,
    )
    categorical_columns = [
        column for column in x_train if pd.api.types.is_string_dtype(x_train[column])
    ]
    numeric_columns = [column for column in x_train if column not in categorical_columns]
    models: dict[str, Pipeline] = {}
    metrics: dict[str, dict] = {}

    # Iteration 1: baseline uses simple imputation and one-hot encoding.
    baseline = Pipeline(
        steps=[
            (
                "preprocessor",
                ColumnTransformer(
                    transformers=[
                        (
                            "numeric",
                            SimpleImputer(strategy="median"),
                            numeric_columns,
                        ),
                        (
                            "categorical",
                            Pipeline(
                                steps=[
                                    (
                                        "imputer",
                                        SimpleImputer(strategy="most_frequent"),
                                    ),
                                    (
                                        "encoder",
                                        OneHotEncoder(handle_unknown="ignore"),
                                    ),
                                ]
                            ),
                            categorical_columns,
                        ),
                    ]
                ),
            ),
            (
                "classifier",
                LogisticRegression(
                    max_iter=2000, solver="liblinear", random_state=RANDOM_STATE
                ),
            ),
        ]
    )
    baseline.fit(x_train, y_train)
    models["iteration_1"] = baseline
    metrics["iteration_1"] = evaluate(baseline, x_test, y_test)

    # Iteration 2: imputation and scaling are fitted only on the training partition.
    improved = Pipeline(
        steps=[
            (
                "preprocessor",
                make_preprocessor(
                    categorical_columns, numeric_columns, scale_numeric=True
                ),
            ),
            (
                "classifier",
                LogisticRegression(max_iter=1500, class_weight="balanced"),
            ),
        ]
    )
    improved.fit(x_train, y_train)
    models["iteration_2"] = improved
    metrics["iteration_2"] = evaluate(improved, x_test, y_test)

    # Iteration 3: tune a small Random Forest grid using training data only.
    forest_pipeline = Pipeline(
        steps=[
            (
                "preprocessor",
                make_preprocessor(
                    categorical_columns, numeric_columns, scale_numeric=False
                ),
            ),
            (
                "classifier",
                RandomForestClassifier(
                    random_state=RANDOM_STATE,
                    class_weight="balanced",
                    n_jobs=-1,
                ),
            ),
        ]
    )
    search = GridSearchCV(
        forest_pipeline,
        param_grid={
            "classifier__n_estimators": [120, 220],
            "classifier__max_depth": [None, 12],
            "classifier__min_samples_leaf": [2],
        },
        scoring="roc_auc",
        cv=3,
        n_jobs=-1,
        refit=True,
    )
    search.fit(x_train, y_train)
    models["iteration_3"] = search.best_estimator_
    metrics["iteration_3"] = evaluate(search.best_estimator_, x_test, y_test)

    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    for iteration, model in models.items():
        joblib.dump(model, ARTIFACT_DIR / f"{iteration}.joblib")
    selected_iteration = max(metrics, key=lambda name: metrics[name]["roc_auc"])
    joblib.dump(models[selected_iteration], ARTIFACT_DIR / "best_model.joblib")

    results = {
        "dataset": DATASET_PATH.name,
        "dataset_rows": int(len(features)),
        "train_rows": int(len(x_train)),
        "test_rows": int(len(x_test)),
        "random_state": RANDOM_STATE,
        "risk_thresholds": {
            "low": "probability < 0.35",
            "medium": "0.35 <= probability < 0.65",
            "high": "probability >= 0.65",
        },
        "selected_model": selected_iteration,
        "tuned_random_forest_parameters": search.best_params_,
        "models": metrics,
    }
    with (ARTIFACT_DIR / "metrics.json").open("w", encoding="utf-8") as file:
        json.dump(results, file, indent=2)
    return results


if __name__ == "__main__":
    trained_metrics = train_models()
    print(json.dumps(trained_metrics, indent=2))
