"""Shared view helpers."""

from health.services.analysis import build_analysis_context
from health.services.data import dataframe_from_records
from health.services.ml import load_or_train_models


def get_health_context():
    df = dataframe_from_records()
    bmi_model, risk_model = load_or_train_models(df)
    analysis = build_analysis_context(df, bmi_model, risk_model)
    return {
        "df": df,
        "bmi_model": bmi_model,
        "risk_model": risk_model,
        "analysis": analysis,
        "record_count": len(df),
    }
