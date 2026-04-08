from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from django.conf import settings


FEATURE_COLUMNS = [
    "industry",
    "startup_age",
    "employees",
    "funding",
    "revenue",
    "marketing_expense",
    "market_size",
    "customer_retention",
    "founder_experience",
]


def _normalize_inference_payload(payload: dict[str, Any]) -> dict[str, Any]:
    normalized = dict(payload)
    marketing = float(normalized.get("marketing_expense", 0.0))
    # UI submits marketing in raw currency units (e.g., 20000), while the trained
    # model learned this feature on a much smaller burn-rate scale.
    if marketing > 1000:
        normalized["marketing_expense"] = marketing / 10000.0
    return normalized


def _risk_label(probability: float) -> str:
    if probability < 0.40:
        return "High"
    if probability < 0.70:
        return "Medium"
    return "Low"


def _health_category(score: int) -> str:
    if score >= 80:
        return "Excellent"
    if score >= 60:
        return "Healthy"
    if score >= 40:
        return "Moderate Risk"
    return "High Risk"


def _factor_recommendations() -> dict[str, str]:
    return {
        "low revenue": "Increase recurring revenue through higher-retention offers or better pricing tiers.",
        "high burn rate": "Reduce marketing burn and optimize CAC-heavy channels.",
        "small market size": "Expand TAM by targeting adjacent customer segments.",
        "low customer retention": "Invest in onboarding and lifecycle engagement to improve retention.",
        "limited founder experience": "Add experienced operators or advisors in key business functions.",
        "low funding runway": "Improve runway through staged fundraising or cost discipline.",
        "small team capacity": "Increase critical hiring in product and go-to-market roles.",
    }


@lru_cache(maxsize=1)
def load_bundle() -> dict[str, Any]:
    artifact = Path(settings.ML_ARTIFACT_PATH)
    if not artifact.exists():
        raise FileNotFoundError(
            f"Missing model artifact: {artifact}. Run train_model.py before serving predictions."
        )
    return joblib.load(artifact)


@lru_cache(maxsize=1)
def load_training_data() -> pd.DataFrame:
    dataset_path = settings.BASE_DIR.parent / "data" / "startup_data.csv"
    raw = pd.read_csv(dataset_path)
    market_bins = pd.qcut(raw["market_size_billion"], q=3, labels=["small", "medium", "large"])
    transformed = pd.DataFrame(
        {
            "industry": raw["sector"].astype(str).str.strip(),
            "employees": raw["team_size"].astype(float),
            "funding": (raw["funding_rounds"] * 850_000).astype(float),
            "revenue": raw["revenue_million"].astype(float),
            "marketing_expense": raw["burn_rate_million"].astype(float),
            "founder_experience": raw["founder_experience_years"].astype(float),
            "market_size": market_bins.astype(str),
            "customer_retention": (
                (raw["product_traction_users"] / (raw["team_size"].clip(lower=1) * 3500)) * 0.6
                + (raw["revenue_million"] / (raw["burn_rate_million"] + 1)) * 0.4
            ).clip(lower=0.05, upper=0.99),
            "target": raw["outcome"].map({"Failure": 0, "Acquisition": 1, "IPO": 1}).astype(int),
        }
    )
    return transformed


def _derive_risk_factors(payload: dict[str, Any], stats: dict[str, float]) -> list[str]:
    factors: list[str] = []
    if payload["revenue"] < stats["revenue_q25"]:
        factors.append("low revenue")
    if payload["marketing_expense"] > stats["marketing_expense_q75"]:
        factors.append("high burn rate")
    if payload["market_size"] == "small":
        factors.append("small market size")
    if payload["customer_retention"] < stats["customer_retention_q25"]:
        factors.append("low customer retention")
    if payload["founder_experience"] < stats["founder_experience_q25"]:
        factors.append("limited founder experience")
    if payload["funding"] < stats["funding_q25"]:
        factors.append("low funding runway")
    if payload["employees"] < stats["employees_q25"]:
        factors.append("small team capacity")
    return factors[:3]


def _normalize(value: float, low: float, high: float) -> float:
    if high <= low:
        return 0.5
    return float(np.clip((value - low) / (high - low), 0.0, 1.0))


def calculate_health_score(payload: dict[str, Any], survival_probability: float | None = None) -> dict[str, Any]:
    if survival_probability is None:
        survival_probability = float(predict_survival(payload)["survival_probability"])
    score = int(round(float(np.clip(survival_probability, 0.0, 1.0)) * 100))
    return {"health_score": score, "category": _health_category(score)}


def predict_survival(payload: dict[str, Any]) -> dict[str, Any]:
    payload = _normalize_inference_payload(payload)
    bundle = load_bundle()
    model = bundle["model"]
    preprocessor = bundle["preprocessor"]
    stats = bundle["feature_stats"]

    frame = pd.DataFrame([payload], columns=FEATURE_COLUMNS)
    transformed = preprocessor.transform(frame)
    survival_probability = float(model.predict_proba(transformed)[0][1])
    risk_level = _risk_label(survival_probability)

    top_risk_factors = _derive_risk_factors(payload, stats)
    recommendation_lookup = _factor_recommendations()
    recommendations = [
        recommendation_lookup[factor] for factor in top_risk_factors if factor in recommendation_lookup
    ]

    return {
        "survival_probability": round(survival_probability, 4),
        "risk_level": risk_level,
        "top_risk_factors": top_risk_factors,
        "recommendations": recommendations,
    }


def run_scenarios(base_payload: dict[str, Any], scenarios: list[dict[str, Any]]) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for scenario in scenarios:
        merged = {**base_payload, **scenario["overrides"]}
        prediction = predict_survival(merged)
        health = calculate_health_score(merged, prediction["survival_probability"])
        results.append(
            {
                "label": scenario["label"],
                "inputs": scenario["overrides"],
                "survival_probability": prediction["survival_probability"],
                "risk_level": prediction["risk_level"],
                "health_score": health["health_score"],
            }
        )
    return results


def get_industry_analysis() -> dict[str, Any]:
    bundle = load_bundle()
    ranking = []
    for row in bundle.get("industry_risk", []):
        ranking.append(
            {
                "industry": row["industry"],
                "failure_rate": round(float(row["risk_score"]) * 100, 2),
                "average_survival_probability": round(float(row["survival_rate"]), 4),
                "risk_rank": 0,
            }
        )
    ranking.sort(key=lambda item: item["failure_rate"], reverse=True)
    for idx, row in enumerate(ranking, start=1):
        row["risk_rank"] = idx
    return {"industries": ranking}


def get_benchmark(payload: dict[str, Any]) -> dict[str, Any]:
    dataset = load_training_data()
    successful = dataset[dataset["target"] == 1]
    peers = successful[successful["industry"].str.lower() == payload["industry"].lower()]
    if peers.empty:
        peers = successful

    benchmark = {
        "revenue": float(peers["revenue"].median()),
        "employees": float(peers["employees"].median()),
        "funding": float(peers["funding"].median()),
        "marketing_expense": float(peers["marketing_expense"].median()),
        "customer_retention": float(peers["customer_retention"].median()),
        "founder_experience": float(peers["founder_experience"].median()),
        "market_size": str(peers["market_size"].mode().iloc[0]) if not peers["market_size"].mode().empty else "medium",
    }
    deltas = {}
    for key in benchmark:
        if isinstance(benchmark[key], str):
            deltas[key] = "match" if str(payload[key]) == benchmark[key] else "different"
        else:
            deltas[key] = round(float(payload[key]) - float(benchmark[key]), 4)
    return {
        "industry": payload["industry"],
        "your_business": payload,
        "successful_benchmark": benchmark,
        "difference": deltas,
    }


def get_insights() -> dict[str, Any]:
    bundle = load_bundle()
    return {
        "feature_importance": bundle["feature_importance"],
        "dataset_distribution": bundle["dataset_distribution"],
        "industry_risk": bundle["industry_risk"],
    }
