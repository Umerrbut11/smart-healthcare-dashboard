"""Data access helpers bridging Django ORM and pandas."""

import pandas as pd


def records_queryset():
    from health.models import HealthRecord

    return HealthRecord.objects.all()


def dataframe_from_records(queryset=None) -> pd.DataFrame:
    qs = queryset if queryset is not None else records_queryset()
    rows = qs.values(
        "id",
        "date",
        "food",
        "exercise",
        "water",
        "sleep",
        "weight",
        "height",
        "bmi",
    )
    if not rows:
        return pd.DataFrame(
            columns=[
                "id",
                "Date",
                "Food",
                "Exercise",
                "Water",
                "Sleep",
                "Weight",
                "Height",
                "BMI",
            ]
        )

    df = pd.DataFrame(list(rows))
    df = df.rename(
        columns={
            "date": "Date",
            "food": "Food",
            "exercise": "Exercise",
            "water": "Water",
            "sleep": "Sleep",
            "weight": "Weight",
            "height": "Height",
            "bmi": "BMI",
        }
    )
    df["Date"] = pd.to_datetime(df["Date"])
    return df.sort_values("Date").reset_index(drop=True)
