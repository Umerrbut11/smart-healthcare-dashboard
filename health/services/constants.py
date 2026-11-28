"""Application-wide constants."""

METRIC_COLORS = {
    "Food": "#1f77b4",
    "Exercise": "#ff7f0e",
    "Water": "#2ca02c",
    "Sleep": "#d62728",
    "BMI": "#9467bd",
    "Risk": "#8c564b",
}

METRICS = ["Food", "Exercise", "Water", "Sleep", "BMI"]

REQUIRED_IMPORT_COLUMNS = [
    "Date",
    "Food",
    "Exercise",
    "Water",
    "Sleep",
    "Weight",
    "Height",
]

FEATURE_COLUMNS = ["Food", "Exercise", "Water", "Sleep", "Weight", "Height"]

RISK_LABELS = ["Low", "Moderate", "High"]
