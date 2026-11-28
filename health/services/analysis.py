"""Health analysis, trend detection, and advice generation."""

import pandas as pd

from .constants import FEATURE_COLUMNS, METRICS, RISK_LABELS


def analyze_trend(series: pd.Series) -> str:
    if len(series) < 3:
        return "Insufficient data"

    moving_avg = series.rolling(3).mean().iloc[-1]
    last = series.iloc[-1]
    if last > moving_avg * 1.03:
        return "Worsening"
    if last < moving_avg * 0.97:
        return "Improving"
    return "Stable"


def compute_actionable_trend(df: pd.DataFrame, metric: str) -> tuple[str, float]:
    series = df[metric]
    if len(series) < 3:
        return "Stable", 0

    delta = series.iloc[-1] - series.iloc[-2]
    if delta < 0:
        return "Increase", abs(delta)
    if delta > 0:
        return "Decrease", abs(delta)
    return "Stable", 0


def predict_risk(row, risk_model, return_confidence: bool = False):
    features = row[["Food", "Exercise", "Water", "Sleep", "Weight", "Height"]].values.reshape(
        1, -1
    )
    if risk_model is None:
        return ("Unknown", 0) if return_confidence else "Unknown"

    try:
        pred = risk_model.predict(features)[0]
        label = RISK_LABELS[int(round(pred))]
        confidence = min(abs(pred - int(round(pred))), 1.0)
        return (label, confidence) if return_confidence else label
    except Exception:
        return ("Unknown", 0) if return_confidence else "Unknown"


def build_advice_lines(df: pd.DataFrame, latest, risk_model) -> list[str]:
    advice_lines = []
    bmi = latest["BMI"]

    if bmi < 18.5:
        advice_lines.append(
            f"BMI {bmi:.1f} is low. Increase healthy caloric intake by ~300 kcal/day."
        )
    elif bmi < 25:
        advice_lines.append(
            f"BMI {bmi:.1f} is normal. Maintain balanced diet and activity."
        )
    elif bmi < 30:
        advice_lines.append(
            f"BMI {bmi:.1f} is overweight. Reduce calories by ~250 kcal/day "
            "and increase exercise by 20 min/day."
        )
    else:
        advice_lines.append(
            f"BMI {bmi:.1f} is high. Consider strict diet and +30 min/day exercise; "
            "consult a doctor."
        )

    for metric in ["Food", "Exercise", "Water", "Sleep"]:
        trend, amount = compute_actionable_trend(df, metric)
        if trend == "Increase":
            advice_lines.append(
                f"{metric}: trend decreasing. Aim to increase by {amount:.0f} units per day."
            )
        elif trend == "Decrease":
            advice_lines.append(
                f"{metric}: trend increasing. Aim to decrease by {amount:.0f} units per day."
            )

    risk_label = predict_risk(latest, risk_model)
    if risk_label == "High":
        advice_lines.append(
            "Overall health risk HIGH. Immediate lifestyle adjustments recommended."
        )
    elif risk_label == "Moderate":
        advice_lines.append(
            "Overall health risk moderate. Keep monitoring and improve weak metrics."
        )
    else:
        advice_lines.append("Overall health risk low. Maintain your healthy habits.")

    return advice_lines


def build_analysis_context(df: pd.DataFrame, bmi_model, risk_model) -> dict:
    if df.empty:
        return {
            "has_data": False,
            "latest_date": None,
            "bmi_pred": None,
            "risk_label": None,
            "risk_confidence": None,
            "trends": [],
        }

    latest = df.sort_values("Date").iloc[-1]
    features = latest[FEATURE_COLUMNS].values.reshape(1, -1)

    if bmi_model is not None:
        try:
            bmi_pred = round(float(bmi_model.predict(features)[0]), 2)
        except Exception:
            bmi_pred = latest["BMI"]
    else:
        bmi_pred = latest["BMI"]

    risk_label, confidence = predict_risk(latest, risk_model, return_confidence=True)
    trends = []
    for col in METRICS:
        if col in df.columns:
            trend = analyze_trend(df[col])
            trends.append({"metric": col, "trend": trend})

    latest_values = {
        "food": float(latest["Food"]),
        "exercise": float(latest["Exercise"]),
        "water": float(latest["Water"]),
        "sleep": float(latest["Sleep"]),
        "weight": float(latest["Weight"]),
        "height": float(latest["Height"]),
        "bmi": float(latest["BMI"]),
    }

    return {
        "has_data": True,
        "latest_date": latest["Date"],
        "latest_values": latest_values,
        "bmi_pred": bmi_pred,
        "risk_label": risk_label,
        "risk_confidence": round(confidence * 100),
        "trends": trends,
    }
