from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd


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


def load_and_prepare_dataset(csv_path: Path) -> pd.DataFrame:
    raw = pd.read_csv(csv_path)

    prepared = pd.DataFrame(
        {
            "industry": raw["sector"].astype(str).str.strip(),
            "startup_age": (raw["funding_rounds"] * 0.9 + raw["founder_experience_years"] * 0.4).clip(lower=0.5),
            "employees": raw["team_size"].astype(float),
            "funding": (raw["funding_rounds"] * 850_000).astype(float),
            "revenue": raw["revenue_million"].astype(float),
            "marketing_expense": raw["burn_rate_million"].astype(float),
            "founder_experience": raw["founder_experience_years"].astype(float),
        }
    )

    market_bins = pd.qcut(raw["market_size_billion"], q=3, labels=["small", "medium", "large"])
    prepared["market_size"] = market_bins.astype(str)

    retention_score = (
        (raw["product_traction_users"] / (raw["team_size"].clip(lower=1) * 3500)) * 0.6
        + (raw["revenue_million"] / (raw["burn_rate_million"] + 1)) * 0.4
    )
    prepared["customer_retention"] = retention_score.clip(lower=0.05, upper=0.99)

    prepared["target"] = raw["outcome"].map({"Failure": 0, "Acquisition": 1, "IPO": 1}).astype(int)
    return prepared


def build_feature_stats(dataset: pd.DataFrame) -> dict[str, float]:
    return {
        "revenue_q25": float(dataset["revenue"].quantile(0.25)),
        "marketing_expense_q75": float(dataset["marketing_expense"].quantile(0.75)),
        "customer_retention_q25": float(dataset["customer_retention"].quantile(0.25)),
        "founder_experience_q25": float(dataset["founder_experience"].quantile(0.25)),
        "funding_q25": float(dataset["funding"].quantile(0.25)),
        "employees_q25": float(dataset["employees"].quantile(0.25)),
    }


def build_industry_risk(dataset: pd.DataFrame) -> list[dict[str, float | str]]:
    grouped = dataset.groupby("industry", as_index=False)["target"].mean()
    grouped = grouped.rename(columns={"target": "survival_rate"})
    grouped["risk_score"] = 1.0 - grouped["survival_rate"]
    grouped = grouped.sort_values("risk_score", ascending=False).head(10)
    return grouped.to_dict(orient="records")
