"""Health analysis: trends, risk prediction, summary cards and advice."""

import logging

import pandas as pd

from .constants import FEATURE_COLUMNS, HEALTHY_RANGE, METRIC_UNITS, METRICS, RISK_LABELS, TARGETS, TREND_DIRECTION

WINDOW = 7          # days in each comparison window
THRESHOLD = 0.03    # 3% change counts as a real change
logger = logging.getLogger(__name__)


def _distance_from_range(value, low, high):
    if value < low:
        return low - value
    if value > high:
        return value - high
    return 0.0


def analyze_trend(series: pd.Series, metric: str | None = None) -> str:
    """
    Compare the average of the last 7 days with the 7 days before.
    The result depends on the metric: more exercise is "Improving", more calories is not.
    """
    series = pd.Series(series).dropna().reset_index(drop=True)
    if len(series) < 3:
        return "Insufficient data"
    window = min(WINDOW, len(series) // 2) or 1
    recent = series.iloc[-window:].mean()
    before = series.iloc[-2 * window:-window].mean()
    if before == 0:
        return "Stable"
    change = (recent - before) / abs(before)
    if abs(change) < THRESHOLD:
        return "Stable"

    direction = TREND_DIRECTION.get(metric, -1) if metric else -1
    if direction == 1:
        return "Improving" if change > 0 else "Worsening"
    if direction == -1:
        return "Improving" if change < 0 else "Worsening"
    low, high = HEALTHY_RANGE[metric]
    closer = _distance_from_range(recent, low, high) < _distance_from_range(before, low, high)
    further = _distance_from_range(recent, low, high) > _distance_from_range(before, low, high)
    if closer:
        return "Improving"
    if further:
        return "Worsening"
    return "Stable"


def predict_risk(row, risk_model, return_confidence: bool = False):
    if risk_model is None:
        return ("Unknown", 0.0) if return_confidence else "Unknown"
    features = pd.DataFrame([row[FEATURE_COLUMNS].astype(float).values], columns=FEATURE_COLUMNS).values
    try:
        label_index = int(risk_model.predict(features)[0])
        probabilities = risk_model.predict_proba(features)[0]
        classes = list(risk_model.classes_)
        confidence = float(probabilities[classes.index(label_index)])
        label = RISK_LABELS[label_index]
    except Exception:
        logger.warning("Risk prediction failed", exc_info=True)
        return ("Unknown", 0.0) if return_confidence else "Unknown"
    return (label, confidence) if return_confidence else label


def weekly_averages(df: pd.DataFrame) -> dict:
    recent = df.sort_values("Date").tail(WINDOW)
    return {m: float(recent[m].mean()) for m in METRICS if m in recent}


def summary_cards(df: pd.DataFrame) -> list[dict]:
    """Seven-day averages against the daily targets, for the dashboard cards."""
    averages = weekly_averages(df)
    cards = []
    for metric in ["Food", "Exercise", "Water", "Sleep"]:
        value = averages.get(metric)
        if value is None or pd.isna(value):
            continue
        target = TARGETS[metric]
        if "max" in target and value > target["max"]:
            status, progress = "over", 100
        elif value >= target["min"]:
            status, progress = "good", 100
        else:
            status, progress = "under", round(100 * value / target["min"])
        goal = f"{target['min']:g}–{target['max']:g}" if "max" in target else f"{target['min']:g}+"
        cards.append({
            "metric": metric, "value": round(value, 1), "unit": METRIC_UNITS[metric],
            "goal": goal, "status": status, "progress": max(0, min(progress, 100)),
            "trend": analyze_trend(df[metric], metric),
        })
    return cards


def build_advice_lines(df: pd.DataFrame, latest, risk_model) -> list[dict]:
    """Simple, rule-based advice from the 7-day averages. Each item has a level for its icon."""
    advice = []
    bmi = float(latest["BMI"])
    if bmi < 18.5:
        advice.append({"level": "warn", "text": f"Your BMI is {bmi:.1f}, below the healthy range (18.5–24.9). "
                                                 "Add nutritious meals and talk to a doctor if you are losing weight."})
    elif bmi < 25:
        advice.append({"level": "good", "text": f"Your BMI is {bmi:.1f}, in the healthy range. Keep it up."})
    elif bmi < 30:
        advice.append({"level": "warn", "text": f"Your BMI is {bmi:.1f}, above the healthy range. "
                                                 "Smaller portions and more daily activity help."})
    else:
        advice.append({"level": "bad", "text": f"Your BMI is {bmi:.1f}, in the obese range. "
                                                "Please speak to a doctor about a safe plan."})

    averages = weekly_averages(df)
    food, exercise, water, sleep = (averages.get(k, 0) for k in ("Food", "Exercise", "Water", "Sleep"))
    if food > TARGETS["Food"]["max"]:
        advice.append({"level": "warn", "text": f"You averaged {food:.0f} kcal a day this week, above "
                                                 f"{TARGETS['Food']['max']} kcal. Try cutting sugary drinks and snacks."})
    elif food < TARGETS["Food"]["min"]:
        advice.append({"level": "warn", "text": f"You averaged {food:.0f} kcal a day, which is low. "
                                                 "Make sure you are eating enough."})
    else:
        advice.append({"level": "good", "text": f"Calories look balanced at about {food:.0f} kcal a day."})

    if exercise < TARGETS["Exercise"]["min"]:
        advice.append({"level": "warn", "text": f"You exercised {exercise:.0f} min a day on average. "
                                                 f"Aim for at least {TARGETS['Exercise']['min']} minutes; a brisk walk counts."})
    else:
        advice.append({"level": "good", "text": f"Great job: {exercise:.0f} min of exercise a day."})

    if water < TARGETS["Water"]["min"]:
        advice.append({"level": "warn", "text": f"You drank {water:.0f} ml a day. Aim for about "
                                                 f"{TARGETS['Water']['min']} ml; keep a bottle nearby."})
    else:
        advice.append({"level": "good", "text": f"Water intake is good at {water:.0f} ml a day."})

    if sleep < TARGETS["Sleep"]["min"]:
        advice.append({"level": "warn", "text": f"You slept {sleep:.1f} h a night. Aim for 7–9 hours."})
    elif sleep > TARGETS["Sleep"]["max"]:
        advice.append({"level": "warn", "text": f"You slept {sleep:.1f} h a night, more than 9 hours. "
                                                 "Oversleeping often can be a sign to check in with a doctor."})
    else:
        advice.append({"level": "good", "text": f"Sleep is in the healthy range at {sleep:.1f} h a night."})

    risk = predict_risk(latest, risk_model)
    level = {"High": "bad", "Moderate": "warn", "Low": "good"}.get(risk, "info")
    text = {"High": "Overall risk is HIGH. Focus on the warnings above first.",
            "Moderate": "Overall risk is moderate. Improving one or two habits will make a difference.",
            "Low": "Overall risk is low. Keep your healthy routine going."}.get(risk, "Add more days of data for a risk estimate.")
    advice.append({"level": level, "text": text})
    return advice


def build_analysis_context(df: pd.DataFrame, bmi_model, risk_model) -> dict:
    if df.empty:
        return {"has_data": False, "latest_date": None, "bmi_pred": None, "risk_label": None,
                "risk_confidence": None, "trends": []}

    latest = df.sort_values("Date").iloc[-1]
    features = latest[FEATURE_COLUMNS].astype(float).values.reshape(1, -1)
    bmi_pred = float(latest["BMI"])
    if bmi_model is not None:
        try:
            bmi_pred = round(float(bmi_model.predict(features)[0]), 2)
        except Exception:  # a broken model must never break the page
            logger.warning("BMI prediction failed; showing the measured BMI instead", exc_info=True)

    risk_label, confidence = predict_risk(latest, risk_model, return_confidence=True)
    trends = [{"metric": m, "trend": analyze_trend(df[m], m)} for m in METRICS if m in df.columns]
    latest_values = {k.lower(): round(float(latest[k]), 2) for k in ["Food", "Exercise", "Water", "Sleep", "Weight", "Height", "BMI"]}
    return {
        "has_data": True,
        "latest_date": latest["Date"],
        "latest_values": latest_values,
        "bmi_pred": bmi_pred,
        "risk_label": risk_label,
        "risk_confidence": round(confidence * 100),
        "trends": trends,
        "days": len(df),
    }
