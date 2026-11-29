"""Data access helpers bridging Django ORM and pandas. Every query is scoped to one user."""

import pandas as pd

COLUMNS = ["id", "Date", "Food", "Exercise", "Water", "Sleep", "Weight", "Height", "BMI"]


def records_queryset(user):
    from health.models import HealthRecord

    return HealthRecord.objects.filter(user=user)


def dataframe_from_records(user) -> pd.DataFrame:
    rows = records_queryset(user).values("id", "date", "food", "exercise", "water", "sleep", "weight", "height", "bmi")
    if not rows:
        return pd.DataFrame(columns=COLUMNS)
    df = pd.DataFrame(list(rows)).rename(columns={
        "date": "Date", "food": "Food", "exercise": "Exercise", "water": "Water",
        "sleep": "Sleep", "weight": "Weight", "height": "Height", "bmi": "BMI",
    })
    df["Date"] = pd.to_datetime(df["Date"])
    return df.sort_values("Date").reset_index(drop=True)


def data_fingerprint(user) -> str:
    """Changes whenever the user's records change, so models are retrained only when needed."""
    from django.db.models import Count, Max

    stats = records_queryset(user).aggregate(n=Count("id"), last=Max("updated_at"))
    return f"{user.pk}:{stats['n']}:{stats['last'].timestamp() if stats['last'] else 0}"
