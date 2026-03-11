from __future__ import annotations

import pathlib

import joblib
import numpy as np

from app.features import FEATURE_ORDER, row_to_vector


MODEL_PATH = pathlib.Path(__file__).resolve().parent / "artifacts" / "churn_model.joblib"


def _sigmoid(x: float) -> float:
    return float(1.0 / (1.0 + np.exp(-x)))


def rule_based_risk(row: dict[str, float]) -> tuple[float, list[str]]:
    """
    Fallback scoring (no trained model). Returns (risk, signals).
    """
    signals: list[str] = []
    score = 0.0

    if row["days_since_last_donation"] > 60:
        score += 1.2
        signals.append("No donation in 60+ days")
    if row["days_since_last_donation"] > 120:
        score += 1.0
        signals.append("No donation in 120+ days")
    if row["donations_90d"] == 0:
        score += 1.0
        signals.append("No donations in last 90 days")
    if row["email_open_rate_8w"] < 0.12:
        score += 0.8
        signals.append("Low email open rate (8w)")
    if row["events_last_6m"] == 0:
        score += 0.3
        signals.append("No events attended in 6 months")

    # Convert to 0..1
    risk = _sigmoid(score - 1.2)
    return risk, signals[:3]


def model_based_risk(row: dict[str, float]) -> tuple[float, list[str]]:
    model = joblib.load(MODEL_PATH)
    X = row_to_vector(row)
    prob = float(model.predict_proba(X)[0, 1])

    # Lightweight “signals”: take the top absolute contributions (coef * value)
    signals: list[str] = []
    if hasattr(model, "coef_"):
        contrib = (model.coef_[0] * X[0]).tolist()
        pairs = sorted(zip(FEATURE_ORDER, contrib), key=lambda kv: abs(kv[1]), reverse=True)[:3]
        pretty = {
            "days_since_last_donation": "Time since last donation",
            "donations_90d": "Donation frequency (90d)",
            "lifetime_total_usd": "Lifetime giving",
            "email_open_rate_8w": "Email opens (8w)",
            "email_click_rate_8w": "Email clicks (8w)",
            "events_last_6m": "Event participation (6m)",
        }
        for feat, _ in pairs:
            signals.append(pretty.get(feat, feat))

    return prob, signals


def score(row: dict[str, float]) -> tuple[float, list[str], str, bool]:
    """
    Returns (risk, signals, band, used_model).
    """
    if MODEL_PATH.exists():
        risk, signals = model_based_risk(row)
        used_model = True
    else:
        risk, signals = rule_based_risk(row)
        used_model = False

    if risk >= 0.75:
        band = "high"
    elif risk >= 0.45:
        band = "medium"
    else:
        band = "low"

    return float(risk), signals, band, used_model

