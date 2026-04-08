from __future__ import annotations

import json
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from ml_model.data_pipeline import (
    FEATURE_COLUMNS,
    build_feature_stats,
    build_industry_risk,
    load_and_prepare_dataset,
)

try:
    from xgboost import XGBClassifier
except ImportError:
    XGBClassifier = None


PROJECT_ROOT = Path(__file__).resolve().parent
DATA_PATH = PROJECT_ROOT / "data" / "startup_data.csv"
ARTIFACT_DIR = PROJECT_ROOT / "ml_model" / "artifacts"
METRICS_PATH = ARTIFACT_DIR / "metrics.json"
MODEL_PATH = ARTIFACT_DIR / "model_bundle.joblib"


def build_preprocessor() -> ColumnTransformer:
    numeric_features = [
        "startup_age",
        "employees",
        "funding",
        "revenue",
        "marketing_expense",
        "customer_retention",
        "founder_experience",
    ]
    categorical_features = ["industry", "market_size"]

    numeric_transformer = Pipeline(
        [
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    categorical_transformer = Pipeline(
        [
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore")),
        ]
    )

    return ColumnTransformer(
        transformers=[
            ("num", numeric_transformer, numeric_features),
            ("cat", categorical_transformer, categorical_features),
        ]
    )


def evaluate_model(model, x_test, y_test) -> dict[str, float | list[list[int]]]:
    probabilities = model.predict_proba(x_test)[:, 1]
    predictions = model.predict(x_test)
    return {
        "accuracy": float(accuracy_score(y_test, predictions)),
        "roc_auc": float(roc_auc_score(y_test, probabilities)),
        "confusion_matrix": confusion_matrix(y_test, predictions).tolist(),
    }


def extract_feature_importance(model, preprocessor, top_n: int = 10) -> list[dict[str, float | str]]:
    feature_names = preprocessor.get_feature_names_out()
    estimator = model.named_steps["classifier"]

    if hasattr(estimator, "feature_importances_"):
        importances = estimator.feature_importances_
    else:
        importances = np.abs(estimator.coef_[0])

    order = np.argsort(importances)[::-1][:top_n]
    return [
        {"feature": str(feature_names[idx]), "importance": float(importances[idx])}
        for idx in order
    ]


def try_compute_shap_summary(model, x_train_transformed, feature_names) -> list[dict[str, float | str]]:
    try:
        import shap

        estimator = model.named_steps["classifier"]
        if hasattr(estimator, "feature_importances_"):
            explainer = shap.TreeExplainer(estimator)
            shap_values = explainer.shap_values(x_train_transformed[:300])
            values = shap_values[1] if isinstance(shap_values, list) else shap_values
        else:
            masker = shap.maskers.Independent(x_train_transformed[:100])
            explainer = shap.Explainer(estimator.predict_proba, masker)
            values = explainer(x_train_transformed[:200]).values[:, :, 1]
        mean_abs = np.mean(np.abs(values), axis=0)
        order = np.argsort(mean_abs)[::-1][:10]
        return [{"feature": str(feature_names[idx]), "importance": float(mean_abs[idx])} for idx in order]
    except (ImportError, ValueError, RuntimeError):
        return []


def train() -> None:
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    dataset = load_and_prepare_dataset(DATA_PATH)

    x = dataset[FEATURE_COLUMNS]
    y = dataset["target"]

    x_train, x_test, y_train, y_test = train_test_split(
        x,
        y,
        test_size=0.2,
        random_state=42,
        stratify=y,
    )

    preprocessor = build_preprocessor()
    x_train_transformed = preprocessor.fit_transform(x_train)
    x_test_transformed = preprocessor.transform(x_test)

    candidates = {
        "logistic_regression": LogisticRegression(max_iter=1200, random_state=42),
        "random_forest": RandomForestClassifier(n_estimators=350, random_state=42, min_samples_leaf=2),
    }
    if XGBClassifier is not None:
        candidates["xgboost"] = XGBClassifier(
            n_estimators=300,
            max_depth=5,
            learning_rate=0.05,
            subsample=0.9,
            colsample_bytree=0.9,
            objective="binary:logistic",
            eval_metric="logloss",
            random_state=42,
        )

    evaluations: dict[str, dict[str, float | list[list[int]]]] = {}
    trained_models: dict[str, Pipeline] = {}

    for name, estimator in candidates.items():
        pipeline = Pipeline([("preprocessor", preprocessor), ("classifier", estimator)])
        pipeline.fit(x_train, y_train)
        trained_models[name] = pipeline
        evaluations[name] = evaluate_model(pipeline, x_test, y_test)

    best_model_name = max(evaluations, key=lambda key: evaluations[key]["roc_auc"])
    best_model = trained_models[best_model_name]
    best_preprocessor = best_model.named_steps["preprocessor"]
    feature_names = best_preprocessor.get_feature_names_out()

    feature_importance = extract_feature_importance(best_model, best_preprocessor)
    shap_importance = try_compute_shap_summary(best_model, x_train_transformed, feature_names)
    if shap_importance:
        feature_importance = shap_importance

    bundle = {
        "model_name": best_model_name,
        "model": best_model.named_steps["classifier"],
        "preprocessor": best_preprocessor,
        "feature_columns": FEATURE_COLUMNS,
        "feature_importance": feature_importance,
        "feature_stats": build_feature_stats(dataset),
        "dataset_distribution": [
            {"label": "failure", "count": int((dataset["target"] == 0).sum())},
            {"label": "survival", "count": int((dataset["target"] == 1).sum())},
        ],
        "industry_risk": build_industry_risk(dataset),
    }

    joblib.dump(bundle, MODEL_PATH)
    METRICS_PATH.write_text(
        json.dumps(
            {
                "best_model": best_model_name,
                "evaluations": evaluations,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(f"Saved model bundle to {MODEL_PATH}")
    print(f"Saved metrics to {METRICS_PATH}")


if __name__ == "__main__":
    train()
