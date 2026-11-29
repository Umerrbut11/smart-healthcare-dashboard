"""
Machine learning models, trained per user on that user's own records.

- BMI model: RandomForestRegressor that estimates BMI from the daily habits plus weight and height.
- Risk model: RandomForestClassifier that learns a Low / Moderate / High risk level and reports a
  real confidence (the class probability).

Models are kept in memory (Django cache) and retrained only when the user's data changes, so no
pickle files are ever loaded from disk.
"""

import logging

import pandas as pd
from django.core.cache import cache
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor

from .constants import FEATURE_COLUMNS
from .data import data_fingerprint

logger = logging.getLogger(__name__)
MIN_RECORDS = 5
CACHE_SECONDS = 60 * 60


def compute_risk_label(row) -> int:
    """Rule used to label the training data: 0 = Low, 1 = Moderate, 2 = High."""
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


# Kept for backwards compatibility with older imports.
_compute_risk_label = compute_risk_label


class ConstantClassifier:
    """Used when every record has the same risk level, so a forest cannot be trained."""

    def __init__(self, label: int):
        self.label = label
        self.classes_ = [label]

    def predict(self, x):
        return [self.label] * len(x)

    def predict_proba(self, x):
        return [[1.0] for _ in range(len(x))]


def train_bmi_model(df: pd.DataFrame):
    if len(df) < MIN_RECORDS:
        return None
    model = RandomForestRegressor(n_estimators=60, random_state=42, n_jobs=1)
    model.fit(df[FEATURE_COLUMNS].values, df["BMI"].values)
    return model


def train_risk_model(df: pd.DataFrame):
    if len(df) < MIN_RECORDS:
        return None
    labels = df.apply(compute_risk_label, axis=1).values
    if len(set(labels)) == 1:
        return ConstantClassifier(int(labels[0]))
    model = RandomForestClassifier(n_estimators=60, random_state=42, n_jobs=1)
    model.fit(df[FEATURE_COLUMNS].values, labels)
    return model


def load_or_train_models(df: pd.DataFrame, user=None):
    """Return (bmi_model, risk_model) for this user's data, using the cache when nothing changed."""
    if user is None:
        return train_bmi_model(df), train_risk_model(df)
    key = "models:" + data_fingerprint(user)
    cached = cache.get(key)
    if cached is not None:
        return cached
    models = (train_bmi_model(df), train_risk_model(df))
    cache.set(key, models, CACHE_SECONDS)
    logger.info("Trained models for user %s on %d records", user.pk, len(df))
    return models
