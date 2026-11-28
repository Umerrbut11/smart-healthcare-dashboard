"""Machine learning model training and persistence."""

import logging
import os

import joblib
import pandas as pd
from django.conf import settings
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import cross_val_score

from .constants import FEATURE_COLUMNS

logger = logging.getLogger(__name__)


def _model_path(filename: str) -> str:
    return str(settings.ML_MODELS_DIR / filename)


def train_bmi_model(df: pd.DataFrame):
    if len(df) < 5:
        return None

    x = df[FEATURE_COLUMNS].values
    y = df["BMI"].values
    model = RandomForestRegressor(n_estimators=100, random_state=42)
    model.fit(x, y)
    scores = cross_val_score(model, x, y, cv=min(5, len(df)))
    logger.info("BMI model trained with CV mean score: %.2f", scores.mean())
    joblib.dump(model, _model_path(settings.BMI_MODEL_FILE))
    return model


def _compute_risk_label(row) -> int:
    score = 0
    if row["Food"] > 2500:
        score += 2
    if row["Exercise"] < 30:
        score += 2
    if row["Water"] < 2000:
        score += 1
    if row["Sleep"] < 6 or row["Sleep"] > 9:
        score += 1
    if row["BMI"] >= 30:
        score += 3
    if score <= 2:
        return 0
    if score <= 5:
        return 1
    return 2


def train_risk_model(df: pd.DataFrame):
    if len(df) < 5:
        return None

    working = df.copy()
    working["RiskLabel"] = working.apply(_compute_risk_label, axis=1)
    x = working[FEATURE_COLUMNS].values
    y = working["RiskLabel"].values
    model = RandomForestRegressor(n_estimators=100, random_state=42)
    model.fit(x, y)
    joblib.dump(model, _model_path(settings.RISK_MODEL_FILE))
    return model


def load_or_train_models(df: pd.DataFrame):
    bmi_model = None
    risk_model = None
    bmi_path = _model_path(settings.BMI_MODEL_FILE)
    risk_path = _model_path(settings.RISK_MODEL_FILE)

    if os.path.exists(bmi_path):
        try:
            bmi_model = joblib.load(bmi_path)
        except Exception as exc:
            logger.warning("BMI model load failed: %s", exc)

    if os.path.exists(risk_path):
        try:
            risk_model = joblib.load(risk_path)
        except Exception as exc:
            logger.warning("Risk model load failed: %s", exc)

    if bmi_model is None:
        bmi_model = train_bmi_model(df)
    if risk_model is None:
        risk_model = train_risk_model(df)

    return bmi_model, risk_model
