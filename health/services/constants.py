"""Application-wide constants."""

METRIC_COLORS = {
    "Food": "#f97316",
    "Exercise": "#22c55e",
    "Water": "#0ea5e9",
    "Sleep": "#8b5cf6",
    "BMI": "#ef4444",
}

METRIC_UNITS = {"Food": "kcal", "Exercise": "min", "Water": "ml", "Sleep": "h", "BMI": ""}

METRICS = ["Food", "Exercise", "Water", "Sleep", "BMI"]

REQUIRED_IMPORT_COLUMNS = ["Date", "Food", "Exercise", "Water", "Sleep", "Weight", "Height"]

FEATURE_COLUMNS = ["Food", "Exercise", "Water", "Sleep", "Weight", "Height"]

RISK_LABELS = ["Low", "Moderate", "High"]

# Allowed ranges for every input (manual entry and file import use the same rules).
VALUE_RANGES = {
    "food": (0, 10000),      # kcal per day
    "exercise": (0, 1440),   # minutes per day
    "water": (0, 15000),     # ml per day
    "sleep": (0, 24),        # hours per day
    "weight": (2, 500),      # kg
    "height": (30, 272),     # cm
}

# Daily targets used for advice and progress bars (general guidance, not medical advice).
TARGETS = {
    "Food": {"min": 1600, "max": 2500},
    "Exercise": {"min": 30},
    "Water": {"min": 2000},
    "Sleep": {"min": 7, "max": 9},
}

# Which direction is "better" for each metric when spotting trends.
#  +1 = higher is better, -1 = lower is better, 0 = it depends on the healthy range.
TREND_DIRECTION = {"Food": 0, "Exercise": 1, "Water": 1, "Sleep": 0, "BMI": 0}
HEALTHY_RANGE = {"Food": (1600, 2500), "Sleep": (7, 9), "BMI": (18.5, 24.9)}
