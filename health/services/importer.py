"""Safe import of CSV / Excel files into one user's records."""

import io
import zipfile

import pandas as pd
from django.conf import settings
from django.db import transaction

from .constants import REQUIRED_IMPORT_COLUMNS, VALUE_RANGES
from .utils import calculate_bmi

ALLOWED_EXTENSIONS = (".csv", ".xlsx")


class ImportProblem(Exception):
    """A problem the user can fix; the message is safe to show."""


def read_table(uploaded) -> pd.DataFrame:
    name = (uploaded.name or "").lower()
    if not name.endswith(ALLOWED_EXTENSIONS):
        raise ImportProblem("Only .csv and .xlsx files are allowed.")
    if uploaded.size > settings.IMPORT_MAX_BYTES:
        raise ImportProblem(f"The file is too large (limit {settings.IMPORT_MAX_BYTES // (1024 * 1024)} MB).")
    data = uploaded.read()
    try:
        if name.endswith(".csv"):
            df = pd.read_csv(io.BytesIO(data), nrows=settings.IMPORT_MAX_ROWS + 1)
        else:
            if not zipfile.is_zipfile(io.BytesIO(data)):
                raise ImportProblem("This is not a valid Excel (.xlsx) file.")
            df = pd.read_excel(io.BytesIO(data), engine="openpyxl", nrows=settings.IMPORT_MAX_ROWS + 1)
    except ImportProblem:
        raise
    except Exception as exc:
        raise ImportProblem("The file could not be read. Check that it is a valid CSV or Excel file.") from exc
    if len(df) > settings.IMPORT_MAX_ROWS:
        raise ImportProblem(f"Too many rows (limit {settings.IMPORT_MAX_ROWS}).")
    missing = [c for c in REQUIRED_IMPORT_COLUMNS if c not in df.columns]
    if missing:
        raise ImportProblem("Missing columns: " + ", ".join(missing) + ".")
    if df.empty:
        raise ImportProblem("The file has no data rows.")
    return df


def clean_rows(df: pd.DataFrame) -> list[dict]:
    rows = []
    for index, row in df.iterrows():
        line = index + 2  # +1 for the header, +1 because people count from 1
        try:
            date = pd.to_datetime(row["Date"], errors="raise").date()
        except Exception as exc:
            raise ImportProblem(f"Row {line}: the date is not valid.") from exc
        values = {}
        for column in REQUIRED_IMPORT_COLUMNS[1:]:
            key = column.lower()
            try:
                number = float(row[column])
            except (TypeError, ValueError) as exc:
                raise ImportProblem(f"Row {line}: {column} must be a number.") from exc
            low, high = VALUE_RANGES[key]
            if pd.isna(number) or not low <= number <= high:
                raise ImportProblem(f"Row {line}: {column} must be between {low} and {high}.")
            values[key] = number
        values["bmi"] = calculate_bmi(values["weight"], values["height"])
        rows.append({"date": date, **values})
    return rows


def import_file(user, uploaded) -> int:
    """Validate the whole file first, then save it in one transaction (all rows or none)."""
    from health.models import HealthRecord

    rows = clean_rows(read_table(uploaded))
    with transaction.atomic():
        for row in rows:
            date = row.pop("date")
            HealthRecord.objects.update_or_create(user=user, date=date, defaults=row)
    return len(rows)
